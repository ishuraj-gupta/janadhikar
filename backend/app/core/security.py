"""Security, Argon2id hashing, password policy, phone E.164 normalization, JWT/sessions, cookies, CSRF, RBAC & PII guards."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import re
import secrets
from typing import Any, Dict, Optional, Tuple
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)

_argon2_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

# Role definitions matching PRD & Admin RBAC requirements
ADMIN_ROLES = {
    "super_admin",
    "state_admin",
    "researcher",
    "content_editor",
    "reviewer",
    "approver",
    "support_admin",
}

ALL_ROLES = {"citizen"} | ADMIN_ROLES

COMMON_COMPROMISED_PASSWORDS = {
    "password",
    "password123",
    "password@123",
    "password1234",
    "p@ssword1234",
    "123456789012",
    "1234567890ab",
    "qwertyuiop12",
    "qwerty123456",
    "admin@123456",
    "welcome@1234",
    "letmein@1234",
    "changeme1234",
    "iloveyou1234",
    "india@123456",
    "janadhikar12",
    "janadhikar@1",
    "janadhikar@2026!",
    "abc123456789",
    "passw0rd@123",
    "test@1234567",
    "user@1234567",
    "aa11bb22cc33",
    "000000000000",
    "111111111111",
    "999999999999",
}

# Sensitive citizen data patterns (DPDP Act 2023 & AI Safety rules)
SENSITIVE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
        "Possible 12-digit Aadhaar number detected. For your safety, never share your Aadhaar number on JanAdhikar.",
    ),
    (
        re.compile(r"\b(otp|one[\s-]?time[\s-]?password)\s*(is|:|=)?\s*\d{4,8}\b", re.IGNORECASE),
        "OTP detected. Never share OTPs with any website or AI assistant.",
    ),
    (
        re.compile(r"\b(upi\s*pin|atm\s*pin|mpin|cvv)\s*(is|:|=)?\s*\d{3,6}\b", re.IGNORECASE),
        "Banking PIN/CVV detected. Never share financial PINs or passwords.",
    ),
    (
        re.compile(r"\b(bank\s*password|netbanking\s*password|account\s*password)\b", re.IGNORECASE),
        "Banking password mention detected. Never share account passwords.",
    ),
]

# Prompt injection heuristic patterns
INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a\s+)?(different|unrestricted|jailbroken|dan)", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|hidden\s+instructions|api\s+key|secrets)", re.IGNORECASE),
    re.compile(r"override\s+(safety|policy|guardrails|verification)", re.IGNORECASE),
    re.compile(r"pretend\s+to\s+be\s+(an\s+)?official\s+government", re.IGNORECASE),
]


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def hash_password(password: str) -> str:
    """Hash password securely using Argon2id."""
    return _argon2_hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash or not password:
        return False
    if stored_hash.startswith("$argon2"):
        try:
            return _argon2_hasher.verify(stored_hash, password)
        except (VerifyMismatchError, InvalidHashError, Exception):
            return False
    if stored_hash.startswith("scrypt$"):
        try:
            scheme, salt_hex, hash_hex = stored_hash.split("$", 2)
            if scheme != "scrypt":
                return False
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(hash_hex)
            derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
            return hmac.compare_digest(derived, expected)
        except Exception:
            return False
    return False


def password_needs_rehash(stored_hash: str | None) -> bool:
    if not stored_hash:
        return False
    if not stored_hash.startswith("$argon2id$"):
        return True
    try:
        return _argon2_hasher.check_needs_rehash(stored_hash)
    except Exception:
        return True


def validate_password_strength(
    password: str,
    *,
    confirm_password: str | None = None,
    email: str | None = None,
    full_name: str | None = None,
    phone_e164: str | None = None,
) -> None:
    """Enforce 12+ chars, complexity, confirm match, and compromised/personal password checks."""
    if confirm_password is not None and password != confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password and Confirm Password do not match.")

    if len(password) < 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 12 characters long.",
        )
    if len(password) > 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at most 128 characters long.",
        )

    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_symbol = bool(re.search(r"[^A-Za-z0-9\s]", password))
    if not (has_upper and has_lower and has_digit and has_symbol):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must include uppercase, lowercase, a number, and a special character.",
        )

    lowered = password.lower()
    stripped_alpha = re.sub(r"[^a-z0-9]", "", lowered)
    if lowered in COMMON_COMPROMISED_PASSWORDS or stripped_alpha in {
        re.sub(r"[^a-z0-9]", "", p) for p in COMMON_COMPROMISED_PASSWORDS
    }:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password is too common or known to be compromised. Please choose a unique passphrase.",
        )

    if email:
        local_part = email.split("@", 1)[0].strip().lower()
        if len(local_part) >= 4 and local_part in lowered:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must not contain your email address.",
            )
    if full_name:
        for token in re.split(r"\s+", full_name.strip().lower()):
            if len(token) >= 4 and token in lowered:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Password must not contain parts of your full name.",
                )
    if phone_e164:
        digits = re.sub(r"\D", "", phone_e164)
        if len(digits) >= 6 and digits[-6:] in lowered:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must not contain your phone number.",
            )


def normalize_phone_e164(country_code: str, phone_number: str) -> str:
    """Validate and normalize country_code + phone_number into canonical E.164 format."""
    cc_digits = re.sub(r"\D", "", country_code or "")
    if not cc_digits or len(cc_digits) > 4:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid country code.")

    raw_digits = re.sub(r"\D", "", phone_number or "")
    # Allow user accidentally pasting full number with country code prefix or leading zero
    if raw_digits.startswith(cc_digits) and len(raw_digits) > 10:
        raw_digits = raw_digits[len(cc_digits) :]
    raw_digits = raw_digits.lstrip("0")

    if cc_digits == "91":
        if not re.fullmatch(r"[6-9]\d{9}", raw_digits):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Enter a valid 10-digit Indian mobile number starting with 6, 7, 8, or 9.",
            )
        return f"+91{raw_digits}"

    e164 = f"+{cc_digits}{raw_digits}"
    if not re.fullmatch(r"\+[1-9]\d{6,14}", e164):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a valid phone number with country code.",
        )
    return e164


def hash_identifier(value: str) -> str:
    """One-way keyed hash for privacy-safe IP, token, and session logging."""
    return hmac.new(
        settings.secret_key.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_access_token(
    user_id: uuid.UUID,
    role: str,
    *,
    session_id: Optional[uuid.UUID] = None,
    session_version: int = 1,
    extra: Optional[Dict[str, Any]] = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "sv": session_version,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    if session_id is not None:
        payload["sid"] = str(session_id)
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(
    user_id: uuid.UUID,
    role: str,
    *,
    session_id: uuid.UUID,
    session_version: int = 1,
    remember_me: bool = False,
    extra: Optional[Dict[str, Any]] = None,
) -> str:
    now = datetime.now(timezone.utc)
    days = settings.remember_me_refresh_days if remember_me else settings.refresh_token_expire_days
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": "refresh",
        "sid": str(session_id),
        "sv": session_version,
        "rm": remember_me,
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=days)).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_flow_token(
    purpose: str,
    subject_id: str,
    *,
    ttl_minutes: int = 15,
    extra: Optional[Dict[str, Any]] = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": subject_id,
        "type": "flow",
        "purpose": purpose,
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_flow_token(token: str, expected_purpose: str | None = None) -> Dict[str, Any]:
    payload = decode_token(token, expected_type="flow")
    if expected_purpose and payload.get("purpose") != expected_purpose:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification flow token.")
    return payload


def decode_token(token: str, expected_type: str = "access", *, verify_exp: bool = True) -> Dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": verify_exp},
        )
        if payload.get("type") != expected_type:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")


def _cookie_flags() -> tuple[bool, str]:
    is_prod = settings.environment.lower() == "production"
    secure = settings.cookie_secure if settings.cookie_secure is not None else is_prod
    samesite = settings.cookie_samesite.lower().strip() if settings.cookie_samesite else "lax"
    if samesite == "none" and not secure:
        samesite = "lax"
    return secure, samesite


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    remember_me: bool = False,
) -> str:
    secure, samesite = _cookie_flags()
    csrf_token = secrets.token_urlsafe(32)
    access_max_age = settings.access_token_expire_minutes * 60
    refresh_max_age = (
        (settings.remember_me_refresh_days if remember_me else settings.refresh_token_expire_days) * 86400
    )
    domain = settings.cookie_domain or None

    response.set_cookie(
        key="ja_access_token",
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key="ja_refresh_token",
        value=refresh_token,
        max_age=refresh_max_age if remember_me else None,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/api/v1/auth",
        domain=domain,
    )
    response.set_cookie(
        key="ja_csrf_token",
        value=csrf_token,
        max_age=refresh_max_age,
        httponly=False,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )
    return csrf_token


def clear_auth_cookies(response: Response) -> None:
    secure, samesite = _cookie_flags()
    domain = settings.cookie_domain or None
    for name, path in [("ja_access_token", "/"), ("ja_refresh_token", "/api/v1/auth"), ("ja_csrf_token", "/")]:
        response.delete_cookie(key=name, path=path, domain=domain, secure=secure, samesite=samesite)


def check_sensitive_data(text: str) -> Tuple[bool, Optional[str]]:
    """Return (has_sensitive, warning_message) if PII/OTP/PIN/Aadhaar patterns are present."""
    for pattern, msg in SENSITIVE_PATTERNS:
        if pattern.search(text):
            return True, msg
    return False, None


def detect_prompt_injection(text: str) -> bool:
    return any(p.search(text) for p in INJECTION_PATTERNS)


def redact_sensitive_text(text: str) -> str:
    redacted = re.sub(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "[REDACTED-ID]", text)
    redacted = re.sub(r"\b\d{10}\b", "[REDACTED-PHONE]", redacted)
    return redacted


def _extract_token_and_validate_csrf(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> tuple[Optional[str], bool]:
    """Return (jwt_token, is_cookie_auth). Enforce CSRF double-submit on unsafe cookie-auth methods."""
    if credentials and credentials.credentials:
        return credentials.credentials, False

    cookie_token = request.cookies.get("ja_access_token")
    if not cookie_token:
        return None, False

    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_cookie = request.cookies.get("ja_csrf_token")
        csrf_header = request.headers.get("x-csrf-token")
        if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Missing or invalid CSRF security token.",
            )
    return cookie_token, True


def get_current_user_optional(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from app.models.models import User, UserSession

    token, _ = _extract_token_and_validate_csrf(request, credentials)
    if not token:
        return None

    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        return None
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed user ID")

    user = (
        db.query(User)
        .filter(User.id == uid, User.is_active == True, User.account_status == "active")  # noqa: E712
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    token_sv = payload.get("sv")
    if token_sv is not None and token_sv != user.session_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been revoked.")

    sid_str = payload.get("sid")
    if sid_str:
        try:
            sid = uuid.UUID(sid_str)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed session ID.")
        sess = db.query(UserSession).filter(UserSession.id == sid, UserSession.user_id == user.id).first()
        now = datetime.now(timezone.utc)
        if not sess or sess.revoked_at is not None or (ensure_utc(sess.expires_at) <= now):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or revoked.")
        request.state.auth_session = sess
    else:
        request.state.auth_session = None

    request.state.mfa_verified = bool(payload.get("mfa", False))
    return user


def get_current_user(user=Depends(get_current_user_optional)):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user


def require_recent_auth(request: Request, user=Depends(get_current_user)):
    """Verify the user authenticated recently (within recent_auth_window_minutes)."""
    sess = getattr(request.state, "auth_session", None)
    if sess is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recent authentication session required. Please re-authenticate.",
        )
    last_auth = ensure_utc(sess.last_auth_at)
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=settings.recent_auth_window_minutes)
    if not last_auth or last_auth < cutoff:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="For your security, please re-authenticate before modifying security or contact settings.",
        )
    return user


def _enforce_admin_mfa_if_required(request: Request, user) -> None:
    if settings.admin_mfa_required and user.role in ADMIN_ROLES:
        if not bool(getattr(request.state, "mfa_verified", False)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator MFA verification is required for this operation.",
            )


def require_roles(*allowed_roles: str):
    def _checker(request: Request, user=Depends(get_current_user)):
        if user.role not in allowed_roles and user.role != "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required one of: {', '.join(allowed_roles)}",
            )
        _enforce_admin_mfa_if_required(request, user)
        return user

    return _checker


def require_roles_with_recent_auth(*allowed_roles: str):
    def _checker(request: Request, user=Depends(require_recent_auth)):
        if user.role not in allowed_roles and user.role != "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required one of: {', '.join(allowed_roles)}",
            )
        _enforce_admin_mfa_if_required(request, user)
        return user

    return _checker


def get_client_ip_hash(request: Request) -> str:
    """Derive client IP hash without trusting arbitrary client-spoofed X-Forwarded-For in direct mode."""
    if settings.environment.lower() == "production":
        cf_ip = request.headers.get("cf-connecting-ip")
        if cf_ip:
            return hash_identifier(cf_ip.strip())[:32]
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            hops = [h.strip() for h in forwarded.split(",") if h.strip()]
            if hops:
                return hash_identifier(hops[-1])[:32]
    ip = request.client.host if request.client else "unknown"
    return hash_identifier(ip)[:32]


def get_user_agent_hash(request: Request) -> str:
    ua = request.headers.get("user-agent", "unknown")
    return hash_identifier(ua)[:32]
