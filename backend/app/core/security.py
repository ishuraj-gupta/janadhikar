"""Security, password hashing, JWT, RBAC, PII/OTP guards, and prompt-injection protection."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import re
import secrets
from typing import Any, Dict, Optional, Tuple
import uuid

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)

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


def hash_password(password: str) -> str:
    """Hash password with per-user salt using scrypt."""
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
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


def hash_identifier(value: str) -> str:
    """One-way keyed hash for privacy-safe IP/session logging."""
    return hmac.new(
        settings.secret_key.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:32]


def create_access_token(user_id: uuid.UUID, role: str, extra: Optional[Dict[str, Any]] = None) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: uuid.UUID, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.refresh_token_expire_days)).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: str = "access") -> Dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != expected_type:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token")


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


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from app.models.models import User

    if not credentials:
        return None
    payload = decode_token(credentials.credentials, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        return None
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed user ID")
    user = db.query(User).filter(User.id == uid, User.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def get_current_user(user=Depends(get_current_user_optional)):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user


def require_roles(*allowed_roles: str):
    def _checker(user=Depends(get_current_user)):
        if user.role not in allowed_roles and user.role != "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required one of: {', '.join(allowed_roles)}",
            )
        return user

    return _checker


def get_client_ip_hash(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
    return hash_identifier(ip)
