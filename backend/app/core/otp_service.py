"""Cryptographically secure 6-digit OTP challenge lifecycle, cooldowns, rate limiting & anti-replay."""

from datetime import datetime, timedelta, timezone
import hmac
import hashlib
import secrets
from typing import Any, Optional
import uuid

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.notifications import NotificationBackend, NotificationError, mask_email, mask_phone
from app.core.security import ensure_utc, get_client_ip_hash, hash_identifier
from app.models.models import OTPChallenge, SecurityEvent

settings = get_settings()


def generate_otp_code(length: int = 6) -> str:
    """Generate a cryptographically random zero-padded 6-digit OTP."""
    return f"{secrets.randbelow(10 ** length):0{length}d}"


def _hash_otp(challenge_id: uuid.UUID, salt: str, otp: str) -> str:
    msg = f"{challenge_id}:{salt}:{otp}".encode("utf-8")
    return hmac.new(settings.secret_key.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def record_security_event(
    db: Session,
    *,
    user_id: uuid.UUID | None,
    event_type: str,
    channel: str | None = None,
    outcome: str = "success",
    details: dict[str, Any] | None = None,
    ip_hash: str = "",
) -> None:
    db.add(
        SecurityEvent(
            user_id=user_id,
            event_type=event_type,
            channel=channel,
            outcome=outcome,
            details_json=details or {},
            ip_hash=ip_hash,
        )
    )


def enforce_otp_generation_quota(
    db: Session,
    *,
    target_hash: str,
    ip_hash: str,
    window_minutes: int = 15,
    max_per_target: int = 5,
    max_per_ip: int = 40,
) -> None:
    """Prevent SMS/Email OTP bombing & abuse per target and per IP."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
    target_count = (
        db.query(OTPChallenge)
        .filter(OTPChallenge.target_hash == target_hash, OTPChallenge.created_at >= cutoff)
        .count()
    )
    if target_count >= max_per_target:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification codes requested for this contact. Please try again in 15 minutes.",
        )
    ip_count = (
        db.query(OTPChallenge)
        .filter(OTPChallenge.ip_hash == ip_hash, OTPChallenge.created_at >= cutoff)
        .count()
    )
    if ip_count >= max_per_ip:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification requests from your network. Please wait before trying again.",
        )


def issue_otp_challenge(
    db: Session,
    *,
    user_id: uuid.UUID | None,
    flow_token: str,
    purpose: str,
    channel: str,
    target_value: str,
    purpose_label: str,
    notifier: NotificationBackend,
    request: Request,
    metadata: dict[str, Any] | None = None,
    enforce_cooldown: bool = True,
) -> OTPChallenge:
    """Create, store (HMAC-hashed), and dispatch a 6-digit single-use 5-minute OTP challenge."""
    now = datetime.now(timezone.utc)
    flow_hash = hash_identifier(flow_token)
    target_hash = hash_identifier(f"{channel}:{target_value.lower()}")
    ip_hash = get_client_ip_hash(request)

    if enforce_cooldown:
        latest_active = (
            db.query(OTPChallenge)
            .filter(
                OTPChallenge.flow_token_hash == flow_hash,
                OTPChallenge.purpose == purpose,
                OTPChallenge.consumed_at.is_(None),
                OTPChallenge.invalidated_at.is_(None),
            )
            .order_by(OTPChallenge.created_at.desc())
            .first()
        )
        if latest_active:
            resend_at = ensure_utc(latest_active.resend_available_at)
            if resend_at and resend_at > now:
                wait_sec = max(1, int((resend_at - now).total_seconds()))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Please wait {wait_sec} seconds before requesting another OTP.",
                    headers={"Retry-After": str(wait_sec)},
                )

    enforce_otp_generation_quota(db, target_hash=target_hash, ip_hash=ip_hash)

    # Invalidate prior unconsumed challenges for the same flow & purpose
    prior_active = (
        db.query(OTPChallenge)
        .filter(
            OTPChallenge.flow_token_hash == flow_hash,
            OTPChallenge.purpose == purpose,
            OTPChallenge.consumed_at.is_(None),
            OTPChallenge.invalidated_at.is_(None),
        )
        .all()
    )
    for old in prior_active:
        old.invalidated_at = now

    challenge_id = uuid.uuid4()
    otp = generate_otp_code(6)
    salt = secrets.token_hex(16)
    otp_hash = _hash_otp(challenge_id, salt, otp)

    challenge = OTPChallenge(
        id=challenge_id,
        user_id=user_id,
        flow_token_hash=flow_hash,
        purpose=purpose,
        channel=channel,
        target_value=target_value,
        target_hash=target_hash,
        otp_hash=otp_hash,
        otp_salt=salt,
        attempts=0,
        max_attempts=settings.otp_max_attempts,
        resend_available_at=now + timedelta(seconds=settings.otp_resend_cooldown_seconds),
        expires_at=now + timedelta(seconds=settings.otp_expiry_seconds),
        metadata_json=metadata or {},
        ip_hash=ip_hash,
    )
    db.add(challenge)
    db.flush()

    expires_min = max(1, settings.otp_expiry_seconds // 60)
    try:
        if channel == "email":
            notifier.send_email_otp(target_value, otp, purpose_label, expires_min)
        elif channel == "sms":
            notifier.send_sms_otp(target_value, otp, purpose_label, expires_min)
        else:
            raise NotificationError("Unsupported OTP channel.", status_code=400)
    except NotificationError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    record_security_event(
        db,
        user_id=user_id,
        event_type=f"otp_sent_{purpose}",
        channel=channel,
        outcome="success",
        details={
            "masked_target": mask_email(target_value) if channel == "email" else mask_phone(target_value),
        },
        ip_hash=ip_hash,
    )
    db.commit()
    db.refresh(challenge)
    return challenge


def create_dummy_otp_challenge(
    db: Session,
    *,
    flow_token: str,
    purpose: str,
    channel: str,
    target_value: str,
    request: Request,
) -> OTPChallenge:
    """Create a non-verifiable placeholder challenge for enumeration-safe recovery responses."""
    now = datetime.now(timezone.utc)
    challenge_id = uuid.uuid4()
    challenge = OTPChallenge(
        id=challenge_id,
        user_id=None,
        flow_token_hash=hash_identifier(flow_token),
        purpose=purpose,
        channel=channel,
        target_value=target_value,
        target_hash=hash_identifier(f"dummy:{target_value.lower()}"),
        otp_hash=secrets.token_hex(32),
        otp_salt=secrets.token_hex(16),
        attempts=0,
        max_attempts=settings.otp_max_attempts,
        resend_available_at=now + timedelta(seconds=settings.otp_resend_cooldown_seconds),
        expires_at=now + timedelta(seconds=settings.otp_expiry_seconds),
        metadata_json={"dummy": True},
        ip_hash=get_client_ip_hash(request),
    )
    db.add(challenge)
    db.commit()
    db.refresh(challenge)
    return challenge


def verify_otp_challenge(
    db: Session,
    *,
    challenge_id: uuid.UUID,
    flow_token: str,
    purpose: str,
    otp: str,
    request: Request,
) -> OTPChallenge:
    """Verify a 6-digit OTP enforcing expiration, single-use, attempt limit, and flow binding."""
    now = datetime.now(timezone.utc)
    ip_hash = get_client_ip_hash(request)
    flow_hash = hash_identifier(flow_token)

    challenge = (
        db.query(OTPChallenge)
        .filter(
            OTPChallenge.id == challenge_id,
            OTPChallenge.flow_token_hash == flow_hash,
            OTPChallenge.purpose == purpose,
        )
        .first()
    )
    if not challenge:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired verification challenge.")

    if challenge.consumed_at is not None:
        record_security_event(
            db,
            user_id=challenge.user_id,
            event_type=f"otp_replay_blocked_{purpose}",
            channel=challenge.channel,
            outcome="blocked",
            details={"challenge_id": str(challenge.id)},
            ip_hash=ip_hash,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This verification code has already been used.")

    if challenge.invalidated_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification code is no longer valid. Please request a new code.",
        )

    expires_at = ensure_utc(challenge.expires_at)
    if expires_at and expires_at <= now:
        challenge.invalidated_at = now
        db.commit()
        expires_min = max(1, settings.otp_expiry_seconds // 60)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Verification code expired ({expires_min}-minute limit). Please request a new code.",
        )

    if challenge.attempts >= challenge.max_attempts:
        challenge.invalidated_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Maximum verification attempts exceeded. Please request a new OTP.",
        )

    cleaned_otp = otp.strip()
    if challenge.metadata_json.get("dummy"):
        challenge.attempts += 1
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code.")

    expected_hash = _hash_otp(challenge.id, challenge.otp_salt, cleaned_otp)
    if not hmac.compare_digest(expected_hash, challenge.otp_hash):
        challenge.attempts += 1
        remaining = max(0, challenge.max_attempts - challenge.attempts)
        if remaining == 0:
            challenge.invalidated_at = now
        record_security_event(
            db,
            user_id=challenge.user_id,
            event_type=f"otp_failed_{purpose}",
            channel=challenge.channel,
            outcome="failure",
            details={"remaining_attempts": remaining},
            ip_hash=ip_hash,
        )
        db.commit()
        msg = (
            "Invalid verification code. Maximum attempts reached; please request a new OTP."
            if remaining == 0
            else f"Invalid verification code. {remaining} attempt(s) remaining."
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    challenge.consumed_at = now
    record_security_event(
        db,
        user_id=challenge.user_id,
        event_type=f"otp_verified_{purpose}",
        channel=challenge.channel,
        outcome="success",
        details={},
        ip_hash=ip_hash,
    )
    db.flush()
    return challenge
