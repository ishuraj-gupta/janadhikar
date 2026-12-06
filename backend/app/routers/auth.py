"""High-security Authentication endpoints: Registration (Email+SMS OTP), Login (Email/Phone+OTP), Google OAuth2/OIDC, Recovery, Refresh Rotation & Sessions."""

from datetime import datetime, timedelta, timezone
import hmac
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.captcha import generate_captcha_challenge, verify_captcha_challenge
from app.core.database import get_db
from app.core.google_oauth import (
    GoogleIdentity,
    GoogleVerifierBackend,
    ProductionGoogleOAuthService,
    get_google_oauth_service,
)
from app.core.notifications import (
    NotificationBackend,
    get_notification_service,
    is_email_otp_configured,
    is_sms_otp_configured,
    mask_email,
    mask_phone,
)
from app.core.otp_service import (
    create_dummy_otp_challenge,
    issue_otp_challenge,
    record_security_event,
    verify_otp_challenge,
)
from app.core.mfa import (
    build_totp_uri,
    claim_totp_step,
    consume_recovery_code,
    decrypt_totp_secret,
    encrypt_totp_secret,
    generate_recovery_codes,
    generate_totp_secret,
    hash_recovery_code,
    verify_totp_code,
)
from app.core.rate_limit import check_rate_limit_key, enforce_rate_limit
from app.core.security import (
    ADMIN_ROLES,
    clear_auth_cookies,
    create_access_token,
    create_flow_token,
    create_refresh_token,
    decode_flow_token,
    decode_token,
    ensure_utc,
    get_client_ip_hash,
    get_current_user,
    get_current_user_optional,
    get_user_agent_hash,
    hash_identifier,
    hash_password,
    normalize_phone_e164,
    password_needs_rehash,
    require_recent_auth,
    set_auth_cookies,
    validate_password_strength,
    verify_password,
)
from app.models.models import (
    AdminMfaConfig,
    AuditLog,
    ConsentRecord,
    OTPChallenge,
    State,
    User,
    UserPreference,
    UserSession,
)
from app.schemas.schemas import (
    EmailLoginRequest,
    GoogleCallbackRequest,
    GoogleIdTokenRequest,
    GoogleLinkPasswordRequest,
    GooglePhoneSendRequest,
    MfaChallengeVerifyRequest,
    MfaTotpCodeRequest,
    OTPResendRequest,
    OTPVerifyRequest,
    PhoneLoginRequest,
    ReauthenticateRequest,
    RecoveryRequest,
    RecoveryResetPasswordRequest,
    RefreshRequest,
    RegisterStartRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()

# Pre-computed dummy Argon2id hash for timing-safe invalid-user password verification
_DUMMY_ARGON2_HASH = hash_password("JanAdhikar#DummyTimingSafe2026!")


def _serialize_user(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "email_verified": user.email_verified,
        "phone_number": mask_phone(user.phone_number) if user.phone_number else None,
        "phone_verified": user.phone_verified,
        "full_name": user.full_name,
        "role": user.role,
        "authentication_provider": user.authentication_provider,
        "account_status": user.account_status,
        "assigned_state_code": user.assigned_state_code,
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "created_at": user.created_at.isoformat(),
    }


def _create_authenticated_session(
    db: Session,
    *,
    user: User,
    remember_me: bool,
    auth_method: str,
    request: Request,
    response: Response,
    mfa_verified: bool = False,
) -> TokenResponse:
    now = datetime.now(timezone.utc)
    ttl_days = settings.remember_me_refresh_days if remember_me else settings.refresh_token_expire_days
    session_id = uuid.uuid4()

    refresh_token = create_refresh_token(
        user.id,
        user.role,
        session_id=session_id,
        session_version=user.session_version,
        remember_me=remember_me,
        extra={"mfa": mfa_verified},
    )
    access_token = create_access_token(
        user.id,
        user.role,
        session_id=session_id,
        session_version=user.session_version,
        extra={"mfa": mfa_verified},
    )

    sess = UserSession(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=hash_identifier(refresh_token),
        remember_me=remember_me,
        auth_method=auth_method,
        user_agent_hash=get_user_agent_hash(request),
        ip_hash=get_client_ip_hash(request),
        last_auth_at=now,
        expires_at=now + timedelta(days=ttl_days),
        created_at=now,
        last_seen_at=now,
    )
    db.add(sess)
    user.last_login = now
    user.failed_login_attempts = 0
    user.locked_until = None

    ip_hash = get_client_ip_hash(request)
    record_security_event(
        db,
        user_id=user.id,
        event_type="session_created",
        channel=auth_method,
        outcome="success",
        details={"remember_me": remember_me, "session_id": str(session_id)},
        ip_hash=ip_hash,
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_login",
            resource_type="user",
            resource_id=str(user.id),
            details_json={"role": user.role, "auth_method": auth_method},
            ip_hash=ip_hash,
        )
    )
    db.commit()
    db.refresh(user)

    csrf_token = set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=refresh_token,
        remember_me=remember_me,
    )

    return TokenResponse(
        status="authenticated",
        access_token=access_token,
        refresh_token=refresh_token,
        csrf_token=csrf_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=_serialize_user(user),
    )


def _complete_login_or_mfa_challenge(
    db: Session,
    *,
    user: User,
    remember_me: bool,
    auth_method: str,
    request: Request,
    response: Response,
):
    mfa_cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == user.id).first()
    if mfa_cfg and mfa_cfg.is_enabled:
        flow_token = create_flow_token(
            "mfa_login",
            str(user.id),
            ttl_minutes=5,
            extra={"rm": remember_me, "am": auth_method},
        )
        return {
            "status": "mfa_required",
            "methods": ["totp", "recovery_code"],
            "message": "Enter the 6-digit code from your authenticator app (or a single-use recovery code).",
            "flow_token": flow_token,
            "expires_in": 300,
        }
    return _create_authenticated_session(
        db,
        user=user,
        remember_me=remember_me,
        auth_method=auth_method,
        request=request,
        response=response,
        mfa_verified=False,
    )


def _validate_password_credentials(
    db: Session,
    *,
    user: User | None,
    password: str,
    channel: str,
    request: Request,
    require_email_verified: bool = True,
    require_phone_verified: bool = True,
) -> User:
    now = datetime.now(timezone.utc)
    ip_hash = get_client_ip_hash(request)

    if user is None or user.password_hash is None:
        # Constant-time mitigation even for missing or Google-only users
        verify_password(password, _DUMMY_ARGON2_HASH)
        record_security_event(
            db,
            user_id=user.id if user else None,
            event_type="login_failed",
            channel=channel,
            outcome="failure",
            details={"reason": "invalid_credentials"},
            ip_hash=ip_hash,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

    locked_until = ensure_utc(user.locked_until)
    if locked_until and locked_until > now:
        wait_min = max(1, int((locked_until - now).total_seconds() // 60) + 1)
        record_security_event(
            db,
            user_id=user.id,
            event_type="login_blocked_locked",
            channel=channel,
            outcome="blocked",
            details={"wait_minutes": wait_min},
            ip_hash=ip_hash,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Account temporarily locked due to repeated failed attempts. Try again in {wait_min} minute(s) or reset your password.",
        )

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        outcome_type = "login_failed"
        if user.failed_login_attempts >= settings.max_failed_login_attempts:
            user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            outcome_type = "account_locked"
        record_security_event(
            db,
            user_id=user.id,
            event_type=outcome_type,
            channel=channel,
            outcome="failure",
            details={"failed_attempts": user.failed_login_attempts},
            ip_hash=ip_hash,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

    # Reject incomplete/unverified or suspended accounts even with valid password
    if user.account_status == "pending_verification" or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account verification is incomplete. Please complete email and phone verification during sign up.",
        )
    if (require_email_verified and not user.email_verified) or (
        require_phone_verified and user.phone_number is not None and not user.phone_verified
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account verification is incomplete. Please complete email and phone verification during sign up.",
        )
    if user.account_status in {"suspended", "system_disabled"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account has been suspended or disabled.")

    # Transparently upgrade legacy scrypt hashes to Argon2id on verified login
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)

    user.failed_login_attempts = 0
    user.locked_until = None
    db.flush()
    return user


# ==============================================================================
# 1. MULTI-STEP REGISTRATION (Form -> Email OTP -> SMS OTP -> Activated)
# ==============================================================================


@router.get(
    "/captcha",
    dependencies=[Depends(enforce_rate_limit("auth_captcha", 60))],
)
def get_auth_captcha():
    return generate_captcha_challenge()


@router.post(
    "/register/start",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("auth_register", settings.rate_limit_auth_per_minute))],
)
def register_start(
    payload: RegisterStartRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    verify_captcha_challenge(payload.captcha_token, payload.captcha_answer)
    if not payload.dpdp_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit DPDP privacy consent is required to create an optional account.",
        )

    email = payload.email.lower().strip()
    phone_e164 = normalize_phone_e164(payload.country_code, payload.phone_number)
    check_rate_limit_key("auth_register_email", email, 10)
    check_rate_limit_key("auth_register_phone", phone_e164, 10)
    validate_password_strength(
        payload.password,
        confirm_password=payload.confirm_password,
        email=email,
        full_name=payload.full_name,
        phone_e164=phone_e164,
    )

    now = datetime.now(timezone.utc)
    stale_cutoff = now - timedelta(minutes=15)

    existing_matches = (
        db.query(User)
        .filter(or_(User.email == email, User.phone_number == phone_e164))
        .all()
    )
    reusable_user: User | None = None
    for match in existing_matches:
        is_verified_active = match.account_status != "pending_verification" or match.is_active or (
            match.email_verified and match.phone_verified
        )
        if is_verified_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email or phone number already exists.",
            )
        # Allow restarting abandoned incomplete registration safely
        if match.email == email and reusable_user is None:
            reusable_user = match
        else:
            created = ensure_utc(match.created_at)
            if created and created > stale_cutoff:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A registration using this phone number is currently in progress. Please wait or verify OTP.",
                )
            db.delete(match)
            db.flush()

    state_id = None
    if payload.state_code:
        st = db.query(State).filter(State.code == payload.state_code.upper()).first()
        if st:
            state_id = st.id

    ip_hash = get_client_ip_hash(request)
    if reusable_user is not None:
        user = reusable_user
        user.full_name = payload.full_name.strip()
        user.phone_number = phone_e164
        user.password_hash = hash_password(payload.password)
        user.email_verified = False
        user.phone_verified = False
        user.account_status = "pending_verification"
        user.is_active = False
        if user.preferences:
            user.preferences.preferred_language = payload.preferred_language
            user.preferences.state_id = state_id
        db.flush()
    else:
        user = User(
            email=email,
            email_verified=False,
            phone_number=phone_e164,
            phone_verified=False,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(payload.password),
            authentication_provider="password",
            account_status="pending_verification",
            role="citizen",
            is_active=False,
        )
        db.add(user)
        db.flush()
        db.add(
            UserPreference(
                user_id=user.id,
                preferred_language=payload.preferred_language,
                state_id=state_id,
            )
        )
        db.add(ConsentRecord(user_id=user.id, consent_type="dpdp_account", granted=True, ip_hash=ip_hash))

    flow_token = create_flow_token("register", str(user.id), ttl_minutes=25)
    challenge = issue_otp_challenge(
        db,
        user_id=user.id,
        flow_token=flow_token,
        purpose="register_email",
        channel="email",
        target_value=user.email,
        purpose_label="Account Registration (Email Verification)",
        notifier=notifier,
        request=request,
        enforce_cooldown=False,
    )

    return {
        "status": "email_otp_required",
        "message": "Verification code sent to your email address.",
        "flow_token": flow_token,
        "challenge_id": str(challenge.id),
        "masked_email": mask_email(user.email),
        "masked_phone": mask_phone(phone_e164),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/register/verify-email",
    dependencies=[Depends(enforce_rate_limit("auth_otp_verify", settings.rate_limit_auth_per_minute))],
)
def register_verify_email(
    payload: OTPVerifyRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="register")
    user_id = uuid.UUID(flow["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.account_status != "pending_verification":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Registration session is invalid or already active.")

    verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="register_email",
        otp=payload.otp,
        request=request,
    )

    user.email_verified = True

    if not is_sms_otp_configured(notifier):
        now = datetime.now(timezone.utc)
        ip_hash = get_client_ip_hash(request)
        user.account_status = "active"
        user.is_active = True
        user.password_changed_at = now
        record_security_event(
            db,
            user_id=user.id,
            event_type="account_activated",
            channel="email",
            outcome="success",
            details={"email_verified": True, "phone_verified": False},
            ip_hash=ip_hash,
        )
        db.add(
            AuditLog(
                actor_id=user.id,
                action="user_registered",
                resource_type="user",
                resource_id=str(user.id),
                details_json={"role": user.role, "email_verified": True, "phone_verified": False},
                ip_hash=ip_hash,
            )
        )
        db.commit()
        tok = _create_authenticated_session(
            db,
            user=user,
            remember_me=payload.remember_me,
            auth_method="email_otp",
            request=request,
            response=response,
        )
        return {
            "status": "account_activated",
            "email_verified": True,
            "phone_verified": False,
            "message": "Email verified! Your account is now active.",
            "access_token": tok.access_token,
            "refresh_token": tok.refresh_token,
            "csrf_token": tok.csrf_token,
            "user": tok.user,
        }

    # Keep account inactive until Phone OTP is ALSO verified!
    user.account_status = "pending_verification"
    user.is_active = False
    db.flush()

    if not user.phone_number:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone number missing from registration.")

    sms_challenge = issue_otp_challenge(
        db,
        user_id=user.id,
        flow_token=payload.flow_token,
        purpose="register_phone",
        channel="sms",
        target_value=user.phone_number,
        purpose_label="Account Registration (Mobile Verification)",
        notifier=notifier,
        request=request,
        enforce_cooldown=False,
    )

    return {
        "status": "phone_otp_required",
        "email_verified": True,
        "phone_verified": False,
        "message": "Email verified! A 6-digit SMS verification code has been sent to your mobile number.",
        "flow_token": payload.flow_token,
        "challenge_id": str(sms_challenge.id),
        "masked_phone": mask_phone(user.phone_number),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/register/verify-phone",
    dependencies=[Depends(enforce_rate_limit("auth_otp_verify", settings.rate_limit_auth_per_minute))],
)
def register_verify_phone(
    payload: OTPVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="register")
    user_id = uuid.UUID(flow["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Registration session invalid.")
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email verification must be completed before verifying phone number.",
        )

    verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="register_phone",
        otp=payload.otp,
        request=request,
    )

    now = datetime.now(timezone.utc)
    ip_hash = get_client_ip_hash(request)
    user.phone_verified = True
    user.account_status = "active"
    user.is_active = True
    user.password_changed_at = now

    record_security_event(
        db,
        user_id=user.id,
        event_type="account_activated",
        channel="sms",
        outcome="success",
        details={"email_verified": True, "phone_verified": True},
        ip_hash=ip_hash,
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_registered",
            resource_type="user",
            resource_id=str(user.id),
            details_json={"role": user.role, "email_verified": True, "phone_verified": True},
            ip_hash=ip_hash,
        )
    )
    db.commit()

    return {
        "status": "account_activated",
        "email_verified": True,
        "phone_verified": True,
        "message": "Your email and mobile number are verified. Your account is now active — please sign in.",
    }


# ==============================================================================
# 2. LOGIN FLOWS (Option A: Email+Password+EmailOTP | Option B: Phone+Password+SMSOTP)
# ==============================================================================


@router.post(
    "/login/email",
    dependencies=[Depends(enforce_rate_limit("auth_login", settings.rate_limit_auth_per_minute))],
)
def login_email_start(
    payload: EmailLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    verify_captcha_challenge(payload.captcha_token, payload.captcha_answer)
    email = payload.email.lower().strip()
    check_rate_limit_key("auth_login_account", email, 10)
    user = db.query(User).filter(User.email == email).first()
    email_otp_enabled = is_email_otp_configured(notifier)
    verified_user = _validate_password_credentials(
        db,
        user=user,
        password=payload.password,
        channel="email",
        request=request,
        require_email_verified=email_otp_enabled,
        require_phone_verified=is_sms_otp_configured(notifier),
    )

    if not email_otp_enabled:
        return _complete_login_or_mfa_challenge(
            db,
            user=verified_user,
            remember_me=payload.remember_me,
            auth_method="password",
            request=request,
            response=response,
        )

    flow_token = create_flow_token(
        "login",
        str(verified_user.id),
        ttl_minutes=10,
        extra={"ch": "email", "rm": payload.remember_me},
    )
    challenge = issue_otp_challenge(
        db,
        user_id=verified_user.id,
        flow_token=flow_token,
        purpose="login_email",
        channel="email",
        target_value=verified_user.email,
        purpose_label="Sign-In Verification",
        notifier=notifier,
        request=request,
        metadata={"remember_me": payload.remember_me},
        enforce_cooldown=False,
    )

    return {
        "status": "login_otp_required",
        "channel": "email",
        "message": "A 6-digit login verification code has been sent to your registered email.",
        "flow_token": flow_token,
        "challenge_id": str(challenge.id),
        "masked_target": mask_email(verified_user.email),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/login/phone",
    dependencies=[Depends(enforce_rate_limit("auth_login", settings.rate_limit_auth_per_minute))],
)
def login_phone_start(
    payload: PhoneLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    verify_captcha_challenge(payload.captcha_token, payload.captcha_answer)
    phone_e164 = normalize_phone_e164(payload.country_code, payload.phone_number)
    check_rate_limit_key("auth_login_account", phone_e164, 10)
    user = db.query(User).filter(User.phone_number == phone_e164).first()
    sms_otp_enabled = is_sms_otp_configured(notifier)
    email_otp_enabled = is_email_otp_configured(notifier)
    verified_user = _validate_password_credentials(
        db,
        user=user,
        password=payload.password,
        channel="sms",
        request=request,
        require_email_verified=email_otp_enabled,
        require_phone_verified=sms_otp_enabled,
    )
    if sms_otp_enabled:
        if not verified_user.phone_verified or not verified_user.phone_number:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Phone number is not verified on this account.",
            )
    elif email_otp_enabled and verified_user.email_verified:
        flow_token = create_flow_token(
            "login",
            str(verified_user.id),
            ttl_minutes=10,
            extra={"ch": "email", "rm": payload.remember_me},
        )
        challenge = issue_otp_challenge(
            db,
            user_id=verified_user.id,
            flow_token=flow_token,
            purpose="login_email",
            channel="email",
            target_value=verified_user.email,
            purpose_label="Sign-In Verification",
            notifier=notifier,
            request=request,
            metadata={"remember_me": payload.remember_me},
            enforce_cooldown=False,
        )
        return {
            "status": "login_otp_required",
            "channel": "email",
            "message": "A 6-digit login verification code has been sent to your registered email.",
            "flow_token": flow_token,
            "challenge_id": str(challenge.id),
            "masked_target": mask_email(verified_user.email),
            "expires_in": settings.otp_expiry_seconds,
            "resend_cooldown": settings.otp_resend_cooldown_seconds,
        }
    else:
        return _complete_login_or_mfa_challenge(
            db,
            user=verified_user,
            remember_me=payload.remember_me,
            auth_method="phone_password",
            request=request,
            response=response,
        )

    flow_token = create_flow_token(
        "login",
        str(verified_user.id),
        ttl_minutes=10,
        extra={"ch": "sms", "rm": payload.remember_me},
    )
    challenge = issue_otp_challenge(
        db,
        user_id=verified_user.id,
        flow_token=flow_token,
        purpose="login_phone",
        channel="sms",
        target_value=verified_user.phone_number,
        purpose_label="Mobile Sign-In Verification",
        notifier=notifier,
        request=request,
        metadata={"remember_me": payload.remember_me},
        enforce_cooldown=False,
    )

    return {
        "status": "login_otp_required",
        "channel": "sms",
        "message": "A 6-digit SMS verification code has been sent to your registered mobile number.",
        "flow_token": flow_token,
        "challenge_id": str(challenge.id),
        "masked_target": mask_phone(verified_user.phone_number),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/login/verify-otp",
    dependencies=[Depends(enforce_rate_limit("auth_otp_verify", settings.rate_limit_auth_per_minute))],
)
def login_verify_otp(
    payload: OTPVerifyRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="login")
    user_id = uuid.UUID(flow["sub"])
    channel = flow.get("ch", "email")
    purpose = "login_phone" if channel == "sms" else "login_email"

    user = (
        db.query(User)
        .filter(User.id == user_id, User.is_active == True, User.account_status == "active")  # noqa: E712
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive or not found.")

    challenge = verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose=purpose,
        otp=payload.otp,
        request=request,
    )
    remember_me = bool(payload.remember_me or flow.get("rm") or challenge.metadata_json.get("remember_me"))
    auth_method = "phone_otp" if channel == "sms" else "email_otp"

    return _complete_login_or_mfa_challenge(
        db,
        user=user,
        remember_me=remember_me,
        auth_method=auth_method,
        request=request,
        response=response,
    )


# ==============================================================================
# 3. UNIVERSAL OTP RESEND (60-second cooldown + previous challenge invalidation)
# ==============================================================================


@router.post(
    "/otp/resend",
    dependencies=[Depends(enforce_rate_limit("auth_otp_resend", settings.rate_limit_auth_per_minute))],
)
def resend_otp(
    payload: OTPResendRequest,
    request: Request,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.flow_token)
    flow_hash = hash_identifier(payload.flow_token)
    check_rate_limit_key("auth_otp_resend_flow", flow_hash, 10)
    latest = (
        db.query(OTPChallenge)
        .filter(OTPChallenge.flow_token_hash == flow_hash, OTPChallenge.purpose == payload.purpose)
        .order_by(OTPChallenge.created_at.desc())
        .first()
    )
    if not latest:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active verification challenge found.")

    now = datetime.now(timezone.utc)
    if latest.metadata_json.get("dummy"):
        resend_at = ensure_utc(latest.resend_available_at)
        if resend_at and resend_at > now:
            wait_sec = max(1, int((resend_at - now).total_seconds()))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {wait_sec} seconds before requesting another OTP.",
                headers={"Retry-After": str(wait_sec)},
            )
        dummy = create_dummy_otp_challenge(
            db,
            flow_token=payload.flow_token,
            purpose=payload.purpose,
            channel=latest.channel,
            target_value=latest.target_value,
            request=request,
        )
        return {
            "status": "otp_resent",
            "challenge_id": str(dummy.id),
            "expires_in": settings.otp_expiry_seconds,
            "resend_cooldown": settings.otp_resend_cooldown_seconds,
        }

    purpose_labels = {
        "register_email": "Account Registration (Email Verification)",
        "register_phone": "Account Registration (Mobile Verification)",
        "login_email": "Sign-In Verification",
        "login_phone": "Mobile Sign-In Verification",
        "google_phone": "Google Account Mobile Verification",
        "recovery_otp": "Password Recovery",
        "link_google": "Google Account Linking",
        "change_email": "Email Change Verification",
        "change_phone": "Mobile Number Change Verification",
    }
    challenge = issue_otp_challenge(
        db,
        user_id=latest.user_id,
        flow_token=payload.flow_token,
        purpose=payload.purpose,
        channel=latest.channel,
        target_value=latest.target_value,
        purpose_label=purpose_labels.get(payload.purpose, "Security Verification"),
        notifier=notifier,
        request=request,
        metadata=latest.metadata_json,
        enforce_cooldown=True,
    )
    return {
        "status": "otp_resent",
        "challenge_id": str(challenge.id),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


# ==============================================================================
# 4. GOOGLE OAUTH 2.0 / OIDC + ACCOUNT LINKING + PHONE VERIFICATION
# ==============================================================================


@router.get("/google/config")
def google_config(notifier: NotificationBackend = Depends(get_notification_service)):
    return {
        "enabled": bool(settings.google_client_id),
        "client_id": settings.google_client_id or None,
        "redirect_uri": settings.google_redirect_uri,
        "email_otp_enabled": is_email_otp_configured(notifier),
        "sms_otp_enabled": is_sms_otp_configured(notifier),
    }


@router.post(
    "/google/url",
    dependencies=[Depends(enforce_rate_limit("auth_google", settings.rate_limit_auth_per_minute))],
)
def google_auth_url(
    redirect_uri: str | None = None,
    google: GoogleVerifierBackend = Depends(get_google_oauth_service),
):
    state_token = google.create_oauth_state(redirect_uri=redirect_uri)
    auth_url = google.build_authorization_url(state_token, redirect_uri=redirect_uri)
    return {"auth_url": auth_url, "state": state_token}


def _handle_google_identity(
    db: Session,
    *,
    identity: GoogleIdentity,
    remember_me: bool,
    request: Request,
    response: Response,
    sms_available: bool = True,
):
    ip_hash = get_client_ip_hash(request)

    # 1. Exact Google subject match
    user = db.query(User).filter(User.google_sub == identity.sub).first()
    if user:
        if user.account_status in {"locked", "suspended", "system_disabled"}:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is locked or suspended.")
        if (not user.phone_verified or not user.phone_number) and sms_available:
            flow_token = create_flow_token(
                "google_phone",
                str(user.id),
                ttl_minutes=15,
                extra={"rm": remember_me},
            )
            return {
                "status": "phone_verification_required",
                "message": "Please enter and verify your mobile number via SMS OTP to activate Google Sign-In.",
                "flow_token": flow_token,
                "masked_email": mask_email(user.email),
                "full_name": user.full_name,
            }
        user.account_status = "active"
        user.is_active = True
        user.email_verified = True
        return _create_authenticated_session(
            db,
            user=user,
            remember_me=remember_me,
            auth_method="google_oauth",
            request=request,
            response=response,
        )

    # 2. Email collision protection: NEVER auto-link password/existing accounts solely on matching email!
    existing_by_email = db.query(User).filter(User.email == identity.email).first()
    if existing_by_email:
        record_security_event(
            db,
            user_id=existing_by_email.id,
            event_type="google_link_required",
            channel="google",
            outcome="blocked",
            details={"reason": "existing_account_requires_proof_of_control"},
            ip_hash=ip_hash,
        )
        db.commit()
        if existing_by_email.account_status == "pending_verification" and not existing_by_email.email_verified:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An unverified registration exists for this email. Complete registration or contact support.",
            )
        link_token = create_flow_token(
            "google_link",
            str(existing_by_email.id),
            ttl_minutes=15,
            extra={"gsub": identity.sub, "rm": remember_me},
        )
        return {
            "status": "account_link_required",
            "message": "An account with this email already exists. Verify your existing password and OTP to securely link Google Sign-In.",
            "flow_token": link_token,
            "masked_email": mask_email(existing_by_email.email),
        }

    # 3. Brand new Google user -> passwordless, email_verified=True.
    # Require SMS OTP when SMS delivery is configured; otherwise activate directly via Google's verified email.
    user = User(
        email=identity.email,
        email_verified=True,
        phone_number=None,
        phone_verified=False,
        full_name=identity.full_name,
        password_hash=None,  # Google-only users do not require a separate password
        authentication_provider="google",
        google_sub=identity.sub,
        account_status="pending_verification" if sms_available else "active",
        role="citizen",
        is_active=not sms_available,
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id, preferred_language="en"))
    db.add(ConsentRecord(user_id=user.id, consent_type="dpdp_account_google", granted=True, ip_hash=ip_hash))

    if not sms_available:
        record_security_event(
            db,
            user_id=user.id,
            event_type="google_user_created_active",
            channel="google",
            outcome="success",
            details={"phone_verified": False},
            ip_hash=ip_hash,
        )
        return _create_authenticated_session(
            db,
            user=user,
            remember_me=remember_me,
            auth_method="google_oauth",
            request=request,
            response=response,
        )

    record_security_event(
        db,
        user_id=user.id,
        event_type="google_user_created_pending_phone",
        channel="google",
        outcome="success",
        details={},
        ip_hash=ip_hash,
    )
    db.commit()

    flow_token = create_flow_token(
        "google_phone",
        str(user.id),
        ttl_minutes=15,
        extra={"rm": remember_me},
    )
    return {
        "status": "phone_verification_required",
        "message": "Google email verified. Enter your mobile number to receive an SMS OTP and complete setup.",
        "flow_token": flow_token,
        "masked_email": mask_email(user.email),
        "full_name": user.full_name,
    }


@router.post(
    "/google/id-token",
    dependencies=[Depends(enforce_rate_limit("auth_google", settings.rate_limit_auth_per_minute))],
)
def google_id_token_signin(
    payload: GoogleIdTokenRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    google: GoogleVerifierBackend = Depends(get_google_oauth_service),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    identity = google.verify_id_token(payload.id_token)
    return _handle_google_identity(
        db,
        identity=identity,
        remember_me=payload.remember_me,
        request=request,
        response=response,
        sms_available=is_sms_otp_configured(notifier),
    )


@router.post(
    "/google/callback",
    dependencies=[Depends(enforce_rate_limit("auth_google", settings.rate_limit_auth_per_minute))],
)
def google_oauth_callback(
    payload: GoogleCallbackRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    google: GoogleVerifierBackend = Depends(get_google_oauth_service),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    state_payload = google.verify_oauth_state(payload.state)
    state_cb = state_payload.get("redirect_uri")
    if payload.redirect_uri and state_cb and payload.redirect_uri.strip() != state_cb:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OAuth redirect URI mismatch.")
    cb_uri = state_cb or payload.redirect_uri
    if isinstance(google, ProductionGoogleOAuthService):
        identity = google.exchange_code_for_identity(payload.code, redirect_uri=cb_uri, state_payload=state_payload)
    else:
        identity = google.exchange_code_for_identity(payload.code, redirect_uri=cb_uri)
    return _handle_google_identity(
        db,
        identity=identity,
        remember_me=payload.remember_me,
        request=request,
        response=response,
        sms_available=is_sms_otp_configured(notifier),
    )


@router.post(
    "/google/phone/send",
    dependencies=[Depends(enforce_rate_limit("auth_otp_resend", settings.rate_limit_auth_per_minute))],
)
def google_phone_send(
    payload: GooglePhoneSendRequest,
    request: Request,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="google_phone")
    user_id = uuid.UUID(flow["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.account_status in {"locked", "suspended", "system_disabled"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google onboarding session invalid.")
    if user.phone_verified and user.phone_number:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A verified mobile number is already linked to this account. Use dashboard security settings to change it.",
        )

    phone_e164 = normalize_phone_e164(payload.country_code, payload.phone_number)
    check_rate_limit_key("auth_google_phone", phone_e164, 10)
    other = db.query(User).filter(User.phone_number == phone_e164, User.id != user.id).first()
    if other and (other.phone_verified or other.account_status != "pending_verification"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This mobile number is already registered with another account.",
        )

    challenge = issue_otp_challenge(
        db,
        user_id=user.id,
        flow_token=payload.flow_token,
        purpose="google_phone",
        channel="sms",
        target_value=phone_e164,
        purpose_label="Google Account Mobile Verification",
        notifier=notifier,
        request=request,
        metadata={"phone_e164": phone_e164, "rm": bool(flow.get("rm"))},
        enforce_cooldown=False,
    )
    return {
        "status": "phone_otp_required",
        "message": "A 6-digit SMS verification code has been sent to your mobile number.",
        "flow_token": payload.flow_token,
        "challenge_id": str(challenge.id),
        "masked_phone": mask_phone(phone_e164),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/google/phone/verify",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_rate_limit("auth_otp_verify", settings.rate_limit_auth_per_minute))],
)
def google_phone_verify(
    payload: OTPVerifyRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="google_phone")
    user_id = uuid.UUID(flow["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.account_status in {"locked", "suspended", "system_disabled"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google onboarding session invalid.")
    if user.phone_verified and user.phone_number:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Mobile number is already verified on this account.",
        )

    challenge = verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="google_phone",
        otp=payload.otp,
        request=request,
    )
    phone_e164 = challenge.target_value
    other = db.query(User).filter(User.phone_number == phone_e164, User.id != user.id).first()
    if other:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mobile number is already claimed.")

    user.phone_number = phone_e164
    user.phone_verified = True
    user.email_verified = True
    user.account_status = "active"
    user.is_active = True

    remember_me = bool(payload.remember_me or flow.get("rm") or challenge.metadata_json.get("rm"))
    return _create_authenticated_session(
        db,
        user=user,
        remember_me=remember_me,
        auth_method="google_oauth",
        request=request,
        response=response,
    )


@router.post(
    "/google/link/start",
    dependencies=[Depends(enforce_rate_limit("auth_google", settings.rate_limit_auth_per_minute))],
)
def google_link_start(
    payload: GoogleLinkPasswordRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    """Require proof of control (existing password, plus Email OTP when configured) before linking Google."""
    flow = decode_flow_token(payload.flow_token, expected_purpose="google_link")
    user_id = uuid.UUID(flow["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    email_otp_enabled = is_email_otp_configured(notifier)
    verified_user = _validate_password_credentials(
        db,
        user=user,
        password=payload.password,
        channel="email",
        request=request,
        require_email_verified=email_otp_enabled,
        require_phone_verified=is_sms_otp_configured(notifier),
    )

    if not email_otp_enabled:
        gsub = flow.get("gsub")
        if not gsub:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Google linking session.")
        if db.query(User).filter(User.google_sub == gsub, User.id != verified_user.id).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Google account is already linked elsewhere.")
        verified_user.google_sub = gsub
        verified_user.email_verified = True  # Verified cryptographically by Google OIDC
        verified_user.authentication_provider = "hybrid" if verified_user.password_hash else "google"
        record_security_event(
            db,
            user_id=verified_user.id,
            event_type="google_linked",
            channel="google",
            outcome="success",
            details={"email_otp_skipped": True},
            ip_hash=get_client_ip_hash(request),
        )
        return _create_authenticated_session(
            db,
            user=verified_user,
            remember_me=bool(flow.get("rm")),
            auth_method="google_oauth",
            request=request,
            response=response,
        )

    challenge = issue_otp_challenge(
        db,
        user_id=verified_user.id,
        flow_token=payload.flow_token,
        purpose="link_google",
        channel="email",
        target_value=verified_user.email,
        purpose_label="Link Google Sign-In",
        notifier=notifier,
        request=request,
        metadata={"gsub": flow.get("gsub"), "rm": bool(flow.get("rm"))},
        enforce_cooldown=False,
    )
    return {
        "status": "link_otp_required",
        "message": "Enter the 6-digit code sent to your email to finish linking Google Sign-In.",
        "flow_token": payload.flow_token,
        "challenge_id": str(challenge.id),
        "masked_email": mask_email(verified_user.email),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/google/link/verify",
    dependencies=[Depends(enforce_rate_limit("auth_otp_verify", settings.rate_limit_auth_per_minute))],
)
def google_link_verify(
    payload: OTPVerifyRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="google_link")
    user_id = uuid.UUID(flow["sub"])
    gsub = flow.get("gsub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not gsub:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Google linking session.")

    verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="link_google",
        otp=payload.otp,
        request=request,
    )
    if db.query(User).filter(User.google_sub == gsub, User.id != user.id).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Google account is already linked elsewhere.")

    user.google_sub = gsub
    user.authentication_provider = "hybrid" if user.password_hash else "google"
    record_security_event(
        db,
        user_id=user.id,
        event_type="google_linked",
        channel="google",
        outcome="success",
        details={},
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()

    if (not user.phone_verified or not user.phone_number) and is_sms_otp_configured(notifier):
        phone_flow = create_flow_token(
            "google_phone",
            str(user.id),
            ttl_minutes=15,
            extra={"rm": bool(flow.get("rm"))},
        )
        return {
            "status": "phone_verification_required",
            "message": "Google linked! Please verify your mobile number to continue.",
            "flow_token": phone_flow,
        }

    return _create_authenticated_session(
        db,
        user=user,
        remember_me=bool(payload.remember_me or flow.get("rm")),
        auth_method="google_oauth",
        request=request,
        response=response,
    )


# ==============================================================================
# 5. FORGOT PASSWORD & ENUMERATION-SAFE ACCOUNT RECOVERY
# ==============================================================================


@router.post(
    "/recovery/request",
    dependencies=[Depends(enforce_rate_limit("auth_recovery", settings.rate_limit_auth_per_minute))],
)
def recovery_request(
    payload: RecoveryRequest,
    request: Request,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    ip_hash = get_client_ip_hash(request)
    generic_msg = "If a verified account matches the details provided, a 6-digit recovery code has been sent."

    if payload.channel == "email":
        if not is_email_otp_configured(notifier):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Email recovery is not active yet because email delivery is not configured. Sign in with Google if your account is linked, or contact the site administrator.",
            )
        if not payload.email:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email address is required.")
        target = payload.email.lower().strip()
        check_rate_limit_key("auth_recovery_target", f"email:{target}", 10)
        masked = mask_email(target)
        user = (
            db.query(User)
            .filter(User.email == target, User.is_active == True, User.email_verified == True)  # noqa: E712
            .first()
        )
    else:
        if not is_sms_otp_configured(notifier):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="SMS recovery is not active yet because mobile SMS delivery is not configured. Sign in with Google if your account is linked, or contact the site administrator.",
            )
        if not payload.phone_number:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone number is required.")
        target = normalize_phone_e164(payload.country_code, payload.phone_number)
        check_rate_limit_key("auth_recovery_target", f"sms:{target}", 10)
        masked = mask_phone(target)
        user = (
            db.query(User)
            .filter(User.phone_number == target, User.is_active == True, User.phone_verified == True)  # noqa: E712
            .first()
        )

    flow_token = create_flow_token(
        "recovery",
        str(user.id) if user else f"anon-{secrets.token_hex(8)}",
        ttl_minutes=15,
        extra={"ch": payload.channel},
    )

    if user is None:
        dummy = create_dummy_otp_challenge(
            db,
            flow_token=flow_token,
            purpose="recovery_otp",
            channel=payload.channel,
            target_value=target,
            request=request,
        )
        record_security_event(
            db,
            user_id=None,
            event_type="recovery_requested_unmatched",
            channel=payload.channel,
            outcome="success",
            details={"masked_target": masked},
            ip_hash=ip_hash,
        )
        db.commit()
        return {
            "status": "recovery_otp_required",
            "channel": payload.channel,
            "message": generic_msg,
            "flow_token": flow_token,
            "challenge_id": str(dummy.id),
            "masked_target": masked,
            "expires_in": settings.otp_expiry_seconds,
            "resend_cooldown": settings.otp_resend_cooldown_seconds,
        }

    challenge = issue_otp_challenge(
        db,
        user_id=user.id,
        flow_token=flow_token,
        purpose="recovery_otp",
        channel=payload.channel,
        target_value=target,
        purpose_label="Password Recovery",
        notifier=notifier,
        request=request,
        enforce_cooldown=False,
    )
    return {
        "status": "recovery_otp_required",
        "channel": payload.channel,
        "message": generic_msg,
        "flow_token": flow_token,
        "challenge_id": str(challenge.id),
        "masked_target": masked,
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post(
    "/recovery/verify-otp",
    dependencies=[Depends(enforce_rate_limit("auth_otp_verify", settings.rate_limit_auth_per_minute))],
)
def recovery_verify_otp(
    payload: OTPVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="recovery")
    try:
        user_id = uuid.UUID(flow["sub"])
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code.")

    user = db.query(User).filter(User.id == user_id, User.is_active == True, User.account_status == "active").first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code.")

    challenge = verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="recovery_otp",
        otp=payload.otp,
        request=request,
    )
    db.commit()

    reset_token = create_flow_token(
        "recovery_reset",
        str(user.id),
        ttl_minutes=10,
        extra={"cid": str(challenge.id)},
    )
    return {
        "status": "otp_verified",
        "message": "Verification successful. You can now set a new strong password.",
        "reset_token": reset_token,
    }


@router.post(
    "/recovery/reset-password",
    dependencies=[Depends(enforce_rate_limit("auth_recovery", settings.rate_limit_auth_per_minute))],
)
def recovery_reset_password(
    payload: RecoveryResetPasswordRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.reset_token, expected_purpose="recovery_reset")
    user_id = uuid.UUID(flow["sub"])
    cid_str = flow.get("cid")
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()  # noqa: E712
    if not user or not cid_str:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired password reset token.")

    challenge = db.query(OTPChallenge).filter(OTPChallenge.id == uuid.UUID(cid_str), OTPChallenge.user_id == user.id).first()
    if not challenge or challenge.consumed_at is None or challenge.invalidated_at is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password reset token has already been used.")

    validate_password_strength(
        payload.new_password,
        confirm_password=payload.confirm_password,
        email=user.email,
        full_name=user.full_name,
        phone_e164=user.phone_number,
    )

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)
    user.password_changed_at = now
    user.failed_login_attempts = 0
    user.locked_until = None
    if user.google_sub:
        user.authentication_provider = "hybrid"
    user.session_version += 1

    # Single-use reset challenge invalidation + revoke ALL existing sessions
    challenge.invalidated_at = now
    active_sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .all()
    )
    for sess in active_sessions:
        sess.revoked_at = now

    record_security_event(
        db,
        user_id=user.id,
        event_type="password_reset",
        outcome="success",
        details={"sessions_revoked": len(active_sessions)},
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()
    clear_auth_cookies(response)

    notifier.send_security_alert_email(
        user.email,
        "Password Reset Completed",
        "Your JanAdhikar password was reset and all existing sessions were signed out. If this was not you, contact support immediately.",
    )
    if user.phone_number and user.phone_verified:
        notifier.send_security_alert_sms(
            user.phone_number,
            "Your JanAdhikar password was just reset and active sessions were logged out.",
        )

    return {"status": "password_reset_complete", "message": "Password updated successfully. Please sign in with your new password."}


# ==============================================================================
# 6. REFRESH ROTATION, RE-AUTH, LOGOUT & SESSION REVOCATION
# ==============================================================================


@router.post(
    "/refresh",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_rate_limit("auth_refresh", settings.rate_limit_auth_per_minute))],
)
def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
):
    body_token = payload.refresh_token if payload else None
    cookie_token = request.cookies.get("ja_refresh_token")

    if body_token:
        raw_refresh = body_token
    elif cookie_token:
        csrf_cookie = request.cookies.get("ja_csrf_token")
        csrf_header = request.headers.get("x-csrf-token")
        if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF security token.")
        raw_refresh = cookie_token
    else:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing.")

    decoded = decode_token(raw_refresh, expected_type="refresh")
    try:
        uid = uuid.UUID(decoded["sub"])
        sid = uuid.UUID(decoded["sid"])
    except (KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    user = (
        db.query(User)
        .filter(User.id == uid, User.is_active == True, User.account_status == "active")  # noqa: E712
        .first()
    )
    if not user or decoded.get("sv") != user.session_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalidated.")

    sess = db.query(UserSession).filter(UserSession.id == sid, UserSession.user_id == user.id).first()
    now = datetime.now(timezone.utc)
    if not sess or sess.revoked_at is not None or (ensure_utc(sess.expires_at) <= now):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or revoked.")

    incoming_hash = hash_identifier(raw_refresh)
    if incoming_hash != sess.refresh_token_hash:
        # Refresh token reuse detected -> revoke session immediately
        sess.revoked_at = now
        record_security_event(
            db,
            user_id=user.id,
            event_type="refresh_reuse_detected",
            outcome="blocked",
            details={"session_id": str(sess.id)},
            ip_hash=get_client_ip_hash(request),
        )
        db.commit()
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token reuse detected; session revoked.")

    mfa_verified = bool(decoded.get("mfa", False))
    new_refresh = create_refresh_token(
        user.id,
        user.role,
        session_id=sess.id,
        session_version=user.session_version,
        remember_me=sess.remember_me,
        extra={"mfa": mfa_verified},
    )
    new_access = create_access_token(
        user.id,
        user.role,
        session_id=sess.id,
        session_version=user.session_version,
        extra={"mfa": mfa_verified},
    )
    sess.refresh_token_hash = hash_identifier(new_refresh)
    sess.last_seen_at = now
    db.commit()

    csrf_token = set_auth_cookies(
        response,
        access_token=new_access,
        refresh_token=new_refresh,
        remember_me=sess.remember_me,
    )

    return TokenResponse(
        status="authenticated",
        access_token=new_access,
        refresh_token=new_refresh,
        csrf_token=csrf_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=_serialize_user(user),
    )


@router.post(
    "/reauthenticate",
    dependencies=[Depends(enforce_rate_limit("auth_reauth", settings.rate_limit_auth_per_minute))],
)
def reauthenticate(
    payload: ReauthenticateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    google: GoogleVerifierBackend = Depends(get_google_oauth_service),
):
    sess = getattr(request.state, "auth_session", None)
    if not sess:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Active session required.")

    now = datetime.now(timezone.utc)
    ip_hash = get_client_ip_hash(request)
    locked_until = ensure_utc(user.locked_until)
    if locked_until and locked_until > now:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Account temporarily locked due to repeated failed password attempts.",
        )

    if user.password_hash:
        if not payload.password or not verify_password(payload.password, user.password_hash):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.max_failed_login_attempts:
                user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
                sess.revoked_at = now
            record_security_event(
                db,
                user_id=user.id,
                event_type="reauth_failed",
                outcome="failure",
                details={"failed_attempts": user.failed_login_attempts},
                ip_hash=ip_hash,
            )
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password verification failed.")
        user.failed_login_attempts = 0
        user.locked_until = None
    elif payload.google_id_token:
        identity = google.verify_id_token(payload.google_id_token)
        if identity.sub != user.google_sub:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Google identity mismatch.")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide your current password (or Google verification token) to re-authenticate.",
        )

    mfa_cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == user.id).first()
    if mfa_cfg and mfa_cfg.is_enabled:
        _verify_user_mfa_factor(
            db,
            user=user,
            mfa_cfg=mfa_cfg,
            totp_code=payload.totp_code,
            recovery_code=payload.recovery_code,
            ip_hash=ip_hash,
        )

    sess.last_auth_at = now
    record_security_event(
        db,
        user_id=user.id,
        event_type="reauthenticated",
        outcome="success",
        details={"session_id": str(sess.id)},
        ip_hash=ip_hash,
    )
    db.commit()
    return {"status": "reauthenticated", "valid_for_minutes": settings.recent_auth_window_minutes}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    auth_hdr = request.headers.get("authorization", "")
    bearer_tok = auth_hdr[7:].strip() if auth_hdr.lower().startswith("bearer ") else None
    cookie_access = request.cookies.get("ja_access_token")
    cookie_refresh = request.cookies.get("ja_refresh_token")

    # Enforce CSRF double-submit when logout relies on cookies instead of Bearer header
    if not bearer_tok and (cookie_access or cookie_refresh):
        csrf_cookie = request.cookies.get("ja_csrf_token")
        csrf_header = request.headers.get("x-csrf-token")
        if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Missing or invalid CSRF security token.")

    sess: UserSession | None = None
    actor_uid: uuid.UUID | None = None

    token_candidates = []
    if bearer_tok:
        token_candidates.append((bearer_tok, "access"))
    if cookie_access:
        token_candidates.append((cookie_access, "access"))
    if cookie_refresh:
        token_candidates.append((cookie_refresh, "refresh"))

    for tok, expected_type in token_candidates:
        try:
            payload = decode_token(tok, expected_type=expected_type, verify_exp=False)
            actor_uid = uuid.UUID(payload["sub"])
            sid = uuid.UUID(payload["sid"]) if payload.get("sid") else None
            if sid:
                sess = db.query(UserSession).filter(UserSession.id == sid, UserSession.user_id == actor_uid).first()
                if sess:
                    break
        except Exception:
            continue

    if sess and sess.revoked_at is None:
        sess.revoked_at = now

    if actor_uid:
        ip_hash = get_client_ip_hash(request)
        record_security_event(
            db,
            user_id=actor_uid,
            event_type="session_revoked",
            outcome="success",
            details={"session_id": str(sess.id) if sess else None},
            ip_hash=ip_hash,
        )
        db.add(
            AuditLog(
                actor_id=actor_uid,
                action="user_logout",
                resource_type="user",
                resource_id=str(actor_uid),
                details_json={},
                ip_hash=ip_hash,
            )
        )
        db.commit()
    clear_auth_cookies(response)
    return {"status": "logged_out"}


@router.post("/logout-all")
def logout_all_sessions(
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .all()
    )
    for s in sessions:
        s.revoked_at = now
    user.session_version += 1
    record_security_event(
        db,
        user_id=user.id,
        event_type="all_sessions_revoked",
        outcome="success",
        details={"revoked_count": len(sessions)},
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()
    clear_auth_cookies(response)
    return {"status": "all_sessions_logged_out", "revoked_count": len(sessions)}


def _verify_user_mfa_factor(
    db: Session,
    *,
    user: User,
    mfa_cfg: AdminMfaConfig,
    totp_code: str | None,
    recovery_code: str | None,
    ip_hash: str,
) -> str:
    check_rate_limit_key("auth_mfa_user", str(user.id), 10)
    now = datetime.now(timezone.utc)
    if totp_code:
        secret = decrypt_totp_secret(mfa_cfg.encrypted_secret)
        step = verify_totp_code(secret, totp_code)
        if step is None:
            record_security_event(
                db,
                user_id=user.id,
                event_type="mfa_totp_failed",
                outcome="failure",
                details={},
                ip_hash=ip_hash,
            )
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authenticator code.")
        if not claim_totp_step(user.id, step):
            record_security_event(
                db,
                user_id=user.id,
                event_type="mfa_totp_replay_blocked",
                outcome="blocked",
                details={"step": step},
                ip_hash=ip_hash,
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="This authenticator code was already used. Wait for the next 30-second code.",
            )
        mfa_cfg.last_verified_at = now
        return "totp"

    if recovery_code:
        ok, remaining = consume_recovery_code(mfa_cfg.recovery_code_hashes or [], recovery_code)
        if not ok:
            record_security_event(
                db,
                user_id=user.id,
                event_type="mfa_recovery_failed",
                outcome="failure",
                details={},
                ip_hash=ip_hash,
            )
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or already used recovery code.")
        mfa_cfg.recovery_code_hashes = remaining
        mfa_cfg.last_verified_at = now
        record_security_event(
            db,
            user_id=user.id,
            event_type="mfa_recovery_used",
            outcome="success",
            details={"remaining_codes": len(remaining)},
            ip_hash=ip_hash,
        )
        return "recovery_code"

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Provide either a 6-digit totp_code or a single-use recovery_code.",
    )


@router.post(
    "/mfa/totp/enroll",
    dependencies=[Depends(enforce_rate_limit("auth_mfa", settings.rate_limit_auth_per_minute))],
)
def mfa_totp_enroll(
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
):
    if user.role not in ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TOTP MFA enrollment is restricted to administrative accounts.",
        )

    secret = generate_totp_secret()
    encrypted = encrypt_totp_secret(secret)
    cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == user.id).first()
    if not cfg:
        cfg = AdminMfaConfig(
            user_id=user.id,
            encrypted_secret="",
            pending_encrypted_secret=encrypted,
            is_enabled=False,
            recovery_code_hashes=[],
        )
        db.add(cfg)
    else:
        cfg.pending_encrypted_secret = encrypted

    ip_hash = get_client_ip_hash(request)
    record_security_event(
        db,
        user_id=user.id,
        event_type="mfa_enroll_started",
        outcome="success",
        details={},
        ip_hash=ip_hash,
    )
    db.commit()

    return {
        "status": "mfa_enrollment_pending",
        "otpauth_uri": build_totp_uri(secret, user.email),
        "manual_entry_key": secret,
        "issuer": settings.totp_issuer,
        "period_seconds": 30,
        "digits": 6,
    }


@router.post(
    "/mfa/totp/verify-enroll",
    dependencies=[Depends(enforce_rate_limit("auth_mfa", settings.rate_limit_auth_per_minute))],
)
def mfa_totp_verify_enroll(
    payload: MfaTotpCodeRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
):
    if user.role not in ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="TOTP MFA enrollment is restricted to administrative accounts.",
        )
    check_rate_limit_key("auth_mfa_user", str(user.id), 10)
    cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == user.id).first()
    if not cfg or not cfg.pending_encrypted_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending TOTP enrollment found. Start enrollment first.",
        )

    secret = decrypt_totp_secret(cfg.pending_encrypted_secret)
    step = verify_totp_code(secret, payload.totp_code)
    if step is None or not claim_totp_step(user.id, step):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or already used verification code.",
        )

    recovery_codes = generate_recovery_codes(8)
    now = datetime.now(timezone.utc)
    cfg.encrypted_secret = cfg.pending_encrypted_secret
    cfg.pending_encrypted_secret = None
    cfg.is_enabled = True
    cfg.recovery_code_hashes = [hash_recovery_code(c) for c in recovery_codes]
    cfg.enrolled_at = now
    cfg.last_verified_at = now

    ip_hash = get_client_ip_hash(request)
    record_security_event(
        db,
        user_id=user.id,
        event_type="mfa_enrolled",
        outcome="success",
        details={"recovery_codes_issued": len(recovery_codes)},
        ip_hash=ip_hash,
    )
    db.add(
        AuditLog(
            actor_id=user.id,
            action="admin_mfa_enrolled",
            resource_type="user",
            resource_id=str(user.id),
            details_json={"role": user.role},
            ip_hash=ip_hash,
        )
    )
    db.commit()

    return {
        "status": "mfa_enabled",
        "recovery_codes": recovery_codes,
        "message": "Save these single-use recovery codes securely. They will not be shown again.",
    }


@router.post(
    "/mfa/totp/challenge",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_rate_limit("auth_mfa", settings.rate_limit_auth_per_minute))],
)
def mfa_totp_challenge(
    payload: MfaChallengeVerifyRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="mfa_login")
    user_id = uuid.UUID(flow["sub"])
    user = (
        db.query(User)
        .filter(User.id == user_id, User.is_active == True, User.account_status == "active")  # noqa: E712
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive or not found.")

    cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == user.id).first()
    if not cfg or not cfg.is_enabled or not cfg.encrypted_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA is not enabled on this account.")

    ip_hash = get_client_ip_hash(request)
    factor_used = _verify_user_mfa_factor(
        db,
        user=user,
        mfa_cfg=cfg,
        totp_code=payload.totp_code,
        recovery_code=payload.recovery_code,
        ip_hash=ip_hash,
    )

    remember_me = bool(flow.get("rm", False))
    auth_method = f"{flow.get('am', 'password')}+{factor_used}"
    return _create_authenticated_session(
        db,
        user=user,
        remember_me=remember_me,
        auth_method=auth_method,
        request=request,
        response=response,
        mfa_verified=True,
    )


@router.post(
    "/mfa/totp/recovery-codes/regenerate",
    dependencies=[Depends(enforce_rate_limit("auth_mfa", settings.rate_limit_auth_per_minute))],
)
def mfa_regenerate_recovery_codes(
    payload: MfaTotpCodeRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
):
    if user.role not in ADMIN_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrative account required.")
    cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == user.id).first()
    if not cfg or not cfg.is_enabled or not cfg.encrypted_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA is not enabled.")

    ip_hash = get_client_ip_hash(request)
    _verify_user_mfa_factor(
        db,
        user=user,
        mfa_cfg=cfg,
        totp_code=payload.totp_code,
        recovery_code=None,
        ip_hash=ip_hash,
    )
    recovery_codes = generate_recovery_codes(8)
    cfg.recovery_code_hashes = [hash_recovery_code(c) for c in recovery_codes]
    record_security_event(
        db,
        user_id=user.id,
        event_type="mfa_recovery_regenerated",
        outcome="success",
        details={"count": len(recovery_codes)},
        ip_hash=ip_hash,
    )
    db.commit()
    return {"status": "recovery_codes_regenerated", "recovery_codes": recovery_codes}
