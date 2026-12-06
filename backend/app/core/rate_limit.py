"""Rate limiting and caching with Redis support and automatic in-memory fallback."""

from collections import defaultdict
import threading
import time
from typing import Any, Optional

from fastapi import HTTPException, Request, status

from app.core.config import get_settings
from app.core.security import get_client_ip_hash, hash_identifier

settings = get_settings()

_lock = threading.Lock()
_memory_buckets: dict[str, list[float]] = defaultdict(list)
_memory_cache: dict[str, tuple[float, Any]] = {}
_memory_quotas: dict[str, tuple[float, int]] = {}
_redis_client = None


def _get_redis():
    global _redis_client
    if not settings.redis_url:
        return None
    if _redis_client is not None:
        return _redis_client
    try:
        import redis
        client = redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        _redis_client = client
        return _redis_client
    except Exception:
        return None


def check_rate_limit_key(scope: str, identifier: str, limit_per_minute: int) -> None:
    """Enforce sliding-window rate limit for an arbitrary keyed dimension (account, email, phone, IP)."""
    key = f"rl:{scope}:{hash_identifier(identifier)[:32]}"
    now = time.time()
    r = _get_redis()
    if r is not None:
        try:
            pipe = r.pipeline()
            pipe.zremrangebyscore(key, 0, now - 60)
            pipe.zadd(key, {f"{now}": now})
            pipe.zcard(key)
            pipe.expire(key, 65)
            _, _, count, _ = pipe.execute()
            if count > limit_per_minute:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please wait a moment and try again.",
                )
            return
        except HTTPException:
            raise
        except Exception:
            pass

    with _lock:
        if len(_memory_buckets) > 2000:
            cutoff = now - 60
            stale_keys = [k for k, ts in _memory_buckets.items() if not ts or ts[-1] <= cutoff]
            for sk in stale_keys:
                _memory_buckets.pop(sk, None)
        timestamps = [t for t in _memory_buckets[key] if t > now - 60]
        timestamps.append(now)
        _memory_buckets[key] = timestamps
        if len(timestamps) > limit_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment and try again.",
            )


def enforce_rate_limit(scope: str, limit_per_minute: int):
    """FastAPI dependency enforcing sliding-window rate limits per IP hash."""
    def _limiter(request: Request):
        check_rate_limit_key(scope, get_client_ip_hash(request), limit_per_minute)

    return _limiter


def cache_get(key: str) -> Optional[str]:
    r = _get_redis()
    if r is not None:
        try:
            return r.get(key)
        except Exception:
            pass
    with _lock:
        item = _memory_cache.get(key)
        if not item:
            return None
        expires_at, value = item
        if time.time() > expires_at:
            _memory_cache.pop(key, None)
            return None
        return value


def get_quota_count(scope: str, identifier: str) -> int:
    """Return current usage count for a 24h soft-gate quota key."""
    key = f"quota:{scope}:{hash_identifier(identifier)[:32]}"
    r = _get_redis()
    if r is not None:
        try:
            val = r.get(key)
            return int(val) if val else 0
        except Exception:
            pass
    now = time.time()
    with _lock:
        item = _memory_quotas.get(key)
        if not item:
            return 0
        expires_at, count = item
        if now > expires_at:
            _memory_quotas.pop(key, None)
            return 0
        return count


def increment_quota_count(scope: str, identifier: str, ttl_seconds: int = 86400) -> int:
    """Increment and return usage count for a soft-gate quota key."""
    key = f"quota:{scope}:{hash_identifier(identifier)[:32]}"
    r = _get_redis()
    if r is not None:
        try:
            count = int(r.incr(key))
            if count == 1:
                r.expire(key, ttl_seconds)
            return count
        except Exception:
            pass
    now = time.time()
    with _lock:
        if len(_memory_quotas) > 2000:
            stale = [k for k, (exp, _) in _memory_quotas.items() if now > exp]
            for sk in stale:
                _memory_quotas.pop(sk, None)
        item = _memory_quotas.get(key)
        if not item or now > item[0]:
            _memory_quotas[key] = (now + ttl_seconds, 1)
            return 1
        new_count = item[1] + 1
        _memory_quotas[key] = (item[0], new_count)
        return new_count


def cache_set(key: str, value: str, ttl_seconds: int = 120, fail_closed: bool = False) -> None:
    if settings.redis_url:
        r = _get_redis()
        if r is not None:
            try:
                r.setex(key, ttl_seconds, value)
                return
            except Exception:
                if fail_closed:
                    raise HTTPException(
                        status_code=503,
                        detail="Security state store temporarily unavailable. Please try again shortly.",
                    )
        elif fail_closed:
            raise HTTPException(
                status_code=503,
                detail="Security state store temporarily unavailable. Please try again shortly.",
            )
    with _lock:
        now = time.time()
        if len(_memory_cache) > 2000:
            expired_keys = [k for k, (exp, _) in _memory_cache.items() if exp <= now]
            for ek in expired_keys:
                _memory_cache.pop(ek, None)
        _memory_cache[key] = (now + ttl_seconds, value)


def cache_set_nx(key: str, value: str, ttl_seconds: int = 120, fail_closed: bool = False) -> bool:
    """Atomically set key only if it does not exist. Returns True if set, False if already present."""
    if settings.redis_url:
        r = _get_redis()
        if r is not None:
            try:
                return bool(r.set(key, value, ex=ttl_seconds, nx=True))
            except Exception:
                if fail_closed:
                    raise HTTPException(
                        status_code=503,
                        detail="Security state store temporarily unavailable. Please try again shortly.",
                    )
        elif fail_closed:
            raise HTTPException(
                status_code=503,
                detail="Security state store temporarily unavailable. Please try again shortly.",
            )
    with _lock:
        now = time.time()
        if len(_memory_cache) > 2000:
            expired_keys = [k for k, (exp, _) in _memory_cache.items() if exp <= now]
            for ek in expired_keys:
                _memory_cache.pop(ek, None)
        existing = _memory_cache.get(key)
        if existing and existing[0] > now:
            return False
        _memory_cache[key] = (now + ttl_seconds, value)
        return True


def cache_delete_prefix(prefix: str) -> None:
    """Invalidate cached entries matching a prefix (Redis + in-memory fallback)."""
    r = _get_redis()
    if r is not None:
        try:
            keys = list(r.scan_iter(match=f"{prefix}*"))
            if keys:
                r.delete(*keys)
        except Exception:
            pass
    with _lock:
        matching = [k for k in _memory_cache.keys() if k.startswith(prefix)]
        for mk in matching:
            _memory_cache.pop(mk, None)
