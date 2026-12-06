"""TOTP-based Administrator Multi-Factor Authentication (RFC 6238)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
import uuid
from urllib.parse import quote

from cryptography.fernet import Fernet

from app.core.config import get_settings
from app.core.rate_limit import cache_set_nx

_RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_TOTP_PERIOD_SECONDS = 30
_TOTP_DIGITS = 6


def _get_fernet() -> Fernet:
    settings = get_settings()
    digest = hashlib.sha256(f"{settings.secret_key}:janadhikar-totp-v1".encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def generate_totp_secret() -> str:
    """Generate a 160-bit Base32-encoded TOTP secret."""
    return base64.b32encode(os.urandom(20)).decode("ascii").rstrip("=")


def encrypt_totp_secret(secret: str) -> str:
    """Encrypt a TOTP secret for server-side storage."""
    return _get_fernet().encrypt(secret.encode("utf-8")).decode("utf-8")


def decrypt_totp_secret(ciphertext: str) -> str:
    """Decrypt a stored TOTP secret."""
    return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")


def build_totp_uri(secret: str, email: str, issuer: str | None = None) -> str:
    """Build an otpauth:// provisioning URI for authenticator QR codes."""
    iss = issuer or get_settings().totp_issuer
    label = f"{quote(iss)}:{quote(email)}"
    return (
        f"otpauth://totp/{label}"
        f"?secret={secret}&issuer={quote(iss)}&algorithm=SHA1&digits={_TOTP_DIGITS}&period={_TOTP_PERIOD_SECONDS}"
    )


def _hotp(secret: str, counter: int, digits: int = _TOTP_DIGITS) -> str:
    padded = secret.upper().strip()
    missing_padding = (-len(padded)) % 8
    if missing_padding:
        padded += "=" * missing_padding
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(binary % (10**digits)).zfill(digits)


def generate_totp_code(secret: str, *, now_ts: int | None = None) -> str:
    """Compute the current 6-digit TOTP code (for verification/testing)."""
    ts = int(time.time()) if now_ts is None else int(now_ts)
    return _hotp(secret, ts // _TOTP_PERIOD_SECONDS)


def verify_totp_code(
    secret: str,
    code: str,
    *,
    window: int = 1,
    now_ts: int | None = None,
) -> int | None:
    """Verify a 6-digit TOTP code within +/- window steps. Returns matched time step or None."""
    cleaned = code.strip().replace(" ", "")
    if len(cleaned) != _TOTP_DIGITS or not cleaned.isdigit():
        return None
    ts = int(time.time()) if now_ts is None else int(now_ts)
    current_step = ts // _TOTP_PERIOD_SECONDS
    for offset in range(-window, window + 1):
        step = current_step + offset
        if step < 0:
            continue
        expected = _hotp(secret, step)
        if hmac.compare_digest(expected, cleaned):
            return step
    return None


def claim_totp_step(user_id: uuid.UUID, step: int) -> bool:
    """Atomically claim a TOTP time step to prevent code replay within its validity window."""
    settings = get_settings()
    key = f"totp_used:{user_id}:{step}"
    return cache_set_nx(
        key,
        "1",
        ttl_seconds=_TOTP_PERIOD_SECONDS * 3,
        fail_closed=bool(settings.redis_url),
    )


def generate_recovery_codes(count: int = 8) -> list[str]:
    """Generate human-readable single-use backup recovery codes (XXXX-XXXX-XXXX)."""
    codes: list[str] = []
    for _ in range(count):
        raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(12))
        codes.append(f"{raw[:4]}-{raw[4:8]}-{raw[8:]}")
    return codes


def hash_recovery_code(code: str) -> str:
    """Compute a keyed SHA-256 hash of a normalized recovery code."""
    settings = get_settings()
    normalized = code.upper().replace("-", "").replace(" ", "").strip()
    return hmac.new(
        settings.secret_key.encode("utf-8"),
        f"recovery:{normalized}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def consume_recovery_code(stored_hashes: list[str], provided_code: str) -> tuple[bool, list[str]]:
    """Verify and remove a single-use recovery code hash using constant-time comparison."""
    candidate = hash_recovery_code(provided_code)
    matched_idx = -1
    for idx, stored in enumerate(stored_hashes):
        if hmac.compare_digest(str(stored), candidate):
            matched_idx = idx
    if matched_idx < 0:
        return False, list(stored_hashes)
    remaining = [h for i, h in enumerate(stored_hashes) if i != matched_idx]
    return True, remaining
