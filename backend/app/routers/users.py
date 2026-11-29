"""User profile, preferences, security controls (change password, verified email/phone change, sessions, DPDP export & deletion)."""

from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.notifications import (
    NotificationBackend,
    get_notification_service,
    is_email_otp_configured,
    is_sms_otp_configured,
    mask_email,
    mask_phone,
)
from app.core.otp_service import issue_otp_challenge, record_security_event, verify_otp_challenge
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    clear_auth_cookies,
    create_flow_token,
    decode_flow_token,
    ensure_utc,
    get_client_ip_hash,
    get_current_user,
    hash_identifier,
    hash_password,
    normalize_phone_e164,
    require_recent_auth,
    validate_password_strength,
    verify_password,
)
from app.models.models import (
    AuditLog,
    Case,
    ConsentRecord,
    ContentReport,
    Conversation,
    GeneratedDocument,
    OTPChallenge,
    SecurityEvent,
    State,
    User,
    UserPreference,
    UserSession,
)
from app.schemas.schemas import (
    ChangeContactVerifyRequest,
    ChangeEmailRequest,
    ChangePasswordRequest,
    ChangePhoneRequest,
    PreferenceUpdateRequest,
)

router = APIRouter(prefix="/users", tags=["Users"])
settings = get_settings()


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    state_code = None
    if pref and pref.state_id:
        st = db.query(State).filter(State.id == pref.state_id).first()
        state_code = st.code if st else None

    conversations = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(20)
        .all()
    )
    documents = (
        db.query(GeneratedDocument)
        .filter(GeneratedDocument.user_id == user.id)
        .order_by(GeneratedDocument.created_at.desc())
        .limit(20)
        .all()
    )
    consents = db.query(ConsentRecord).filter(ConsentRecord.user_id == user.id).all()
    events = (
        db.query(SecurityEvent)
        .filter(SecurityEvent.user_id == user.id)
        .order_by(SecurityEvent.created_at.desc())
        .limit(12)
        .all()
    )

    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "email_verified": user.email_verified,
            "phone_number": mask_phone(user.phone_number) if user.phone_number else None,
            "phone_verified": user.phone_verified,
            "full_name": user.full_name,
            "role": user.role,
            "authentication_provider": user.authentication_provider,
            "has_password": bool(user.password_hash),
            "account_status": user.account_status,
            "assigned_state_code": user.assigned_state_code,
            "last_login": user.last_login.isoformat() if user.last_login else None,
            "created_at": user.created_at.isoformat(),
        },
        "preferences": {
            "preferred_language": pref.preferred_language if pref else "en",
            "state_code": state_code,
            "high_contrast": pref.high_contrast if pref else False,
            "low_bandwidth_mode": pref.low_bandwidth_mode if pref else False,
        },
        "saved_conversations": [
            {
                "id": str(c.id),
                "title": c.title,
                "language": c.language,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in conversations
        ],
        "generated_documents": [
            {
                "id": str(d.id),
                "title": d.rendered_title,
                "language": d.language,
                "created_at": d.created_at.isoformat(),
                "content": d.rendered_content,
            }
            for d in documents
        ],
        "consents": [
            {
                "consent_type": cs.consent_type,
                "granted": cs.granted,
                "policy_version": cs.policy_version,
                "granted_at": cs.granted_at.isoformat(),
            }
            for cs in consents
        ],
        "security_events": [
            {
                "id": str(ev.id),
                "event_type": ev.event_type,
                "channel": ev.channel,
                "outcome": ev.outcome,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in events
        ],
    }


@router.get("/me/sessions")
def list_my_sessions(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    current_sess = getattr(request.state, "auth_session", None)
    sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .order_by(UserSession.last_seen_at.desc())
        .all()
    )
    active = [s for s in sessions if ensure_utc(s.expires_at) > now]
    return {
        "items": [
            {
                "id": str(s.id),
                "auth_method": s.auth_method,
                "remember_me": s.remember_me,
                "is_current": bool(current_sess and current_sess.id == s.id),
                "created_at": s.created_at.isoformat(),
                "last_seen_at": s.last_seen_at.isoformat(),
                "expires_at": s.expires_at.isoformat(),
            }
            for s in active
        ]
    }


@router.delete("/me/sessions/{session_id}")
def revoke_session(
    session_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == user.id).first()
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    sess.revoked_at = datetime.now(timezone.utc)
    record_security_event(
        db,
        user_id=user.id,
        event_type="session_revoked",
        outcome="success",
        details={"session_id": str(session_id)},
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()
    return {"status": "revoked", "session_id": str(session_id)}


@router.post(
    "/me/change-password",
    dependencies=[Depends(enforce_rate_limit("auth_change_pw", settings.rate_limit_auth_per_minute))],
)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    now = datetime.now(timezone.utc)
    ip_hash = get_client_ip_hash(request)
    locked_until = ensure_utc(user.locked_until)
    if locked_until and locked_until > now:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Account temporarily locked due to repeated failed password attempts.",
        )

    if user.password_hash:
        if not payload.current_password or not verify_password(payload.current_password, user.password_hash):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.max_failed_login_attempts:
                user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            record_security_event(
                db,
                user_id=user.id,
                event_type="password_change_failed",
                outcome="failure",
                details={"failed_attempts": user.failed_login_attempts},
                ip_hash=ip_hash,
            )
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect.")

    validate_password_strength(
        payload.new_password,
        confirm_password=payload.confirm_password,
        email=user.email,
        full_name=user.full_name,
        phone_e164=user.phone_number,
    )

    current_sess = getattr(request.state, "auth_session", None)
    user.password_hash = hash_password(payload.new_password)
    user.password_changed_at = now
    user.failed_login_attempts = 0
    user.locked_until = None
    if user.google_sub:
        user.authentication_provider = "hybrid"

    # Revoke all OTHER sessions on password change
    other_sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .all()
    )
    revoked_count = 0
    for s in other_sessions:
        if not current_sess or s.id != current_sess.id:
            s.revoked_at = now
            revoked_count += 1

    record_security_event(
        db,
        user_id=user.id,
        event_type="password_changed",
        outcome="success",
        details={"other_sessions_revoked": revoked_count},
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()

    notifier.send_security_alert_email(
        user.email,
        "Password Changed",
        "Your JanAdhikar account password was updated after re-authentication.",
    )
    if user.phone_number and user.phone_verified:
        notifier.send_security_alert_sms(user.phone_number, "Your JanAdhikar account password was updated.")

    return {"status": "password_updated", "message": "Password changed successfully."}


@router.post(
    "/me/contact/email/request",
    dependencies=[Depends(enforce_rate_limit("auth_contact_change", settings.rate_limit_auth_per_minute))],
)
def request_email_change(
    payload: ChangeEmailRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    if not is_email_otp_configured(notifier):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification codes are not active yet because email delivery is not configured.",
        )
    new_email = payload.new_email.lower().strip()
    if new_email == user.email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New email must differ from current email.")

    existing = db.query(User).filter(User.email == new_email, User.id != user.id).first()
    if existing and (existing.email_verified or existing.account_status != "pending_verification"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email address is already registered.")

    flow_token = create_flow_token("change_email", str(user.id), ttl_minutes=15, extra={"new_email": new_email})
    challenge = issue_otp_challenge(
        db,
        user_id=user.id,
        flow_token=flow_token,
        purpose="change_email",
        channel="email",
        target_value=new_email,
        purpose_label="Email Address Update",
        notifier=notifier,
        request=request,
        metadata={"new_email": new_email},
        enforce_cooldown=False,
    )
    return {
        "status": "email_otp_required",
        "message": "Verification code sent to your new email address. Your existing email stays active until verified.",
        "flow_token": flow_token,
        "challenge_id": str(challenge.id),
        "masked_target": mask_email(new_email),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post("/me/contact/email/verify")
def verify_email_change(
    payload: ChangeContactVerifyRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="change_email")
    if flow.get("sub") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized verification attempt.")

    challenge = verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="change_email",
        otp=payload.otp,
        request=request,
    )
    new_email = challenge.target_value.lower().strip()
    if db.query(User).filter(User.email == new_email, User.id != user.id).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already claimed.")

    old_email = user.email
    user.email = new_email
    user.email_verified = True
    record_security_event(
        db,
        user_id=user.id,
        event_type="email_changed",
        channel="email",
        outcome="success",
        details={"old_masked": mask_email(old_email), "new_masked": mask_email(new_email)},
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()

    # Notify previous verified contact
    notifier.send_security_alert_email(
        old_email,
        "Email Address Updated",
        f"Your JanAdhikar account email was changed to {mask_email(new_email)}. If you did not authorize this, contact support immediately.",
    )
    return {"status": "email_updated", "email": user.email, "email_verified": True}


@router.post(
    "/me/contact/phone/request",
    dependencies=[Depends(enforce_rate_limit("auth_contact_change", settings.rate_limit_auth_per_minute))],
)
def request_phone_change(
    payload: ChangePhoneRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    if not is_sms_otp_configured(notifier):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Mobile SMS verification codes are not active yet because SMS delivery is not configured.",
        )
    new_phone = normalize_phone_e164(payload.country_code, payload.phone_number)
    if new_phone == user.phone_number:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New mobile number must differ from current number.")

    existing = db.query(User).filter(User.phone_number == new_phone, User.id != user.id).first()
    if existing and (existing.phone_verified or existing.account_status != "pending_verification"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This mobile number is already registered.")

    flow_token = create_flow_token("change_phone", str(user.id), ttl_minutes=15, extra={"new_phone": new_phone})
    challenge = issue_otp_challenge(
        db,
        user_id=user.id,
        flow_token=flow_token,
        purpose="change_phone",
        channel="sms",
        target_value=new_phone,
        purpose_label="Mobile Number Update",
        notifier=notifier,
        request=request,
        metadata={"new_phone": new_phone},
        enforce_cooldown=False,
    )
    return {
        "status": "phone_otp_required",
        "message": "SMS verification code sent to your new mobile number. Your existing number remains active until verified.",
        "flow_token": flow_token,
        "challenge_id": str(challenge.id),
        "masked_target": mask_phone(new_phone),
        "expires_in": settings.otp_expiry_seconds,
        "resend_cooldown": settings.otp_resend_cooldown_seconds,
    }


@router.post("/me/contact/phone/verify")
def verify_phone_change(
    payload: ChangeContactVerifyRequest,
    request: Request,
    user: User = Depends(require_recent_auth),
    db: Session = Depends(get_db),
    notifier: NotificationBackend = Depends(get_notification_service),
):
    flow = decode_flow_token(payload.flow_token, expected_purpose="change_phone")
    if flow.get("sub") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized verification attempt.")

    challenge = verify_otp_challenge(
        db,
        challenge_id=payload.challenge_id,
        flow_token=payload.flow_token,
        purpose="change_phone",
        otp=payload.otp,
        request=request,
    )
    new_phone = challenge.target_value
    if db.query(User).filter(User.phone_number == new_phone, User.id != user.id).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mobile number is already claimed.")

    old_phone = user.phone_number
    user.phone_number = new_phone
    user.phone_verified = True
    record_security_event(
        db,
        user_id=user.id,
        event_type="phone_changed",
        channel="sms",
        outcome="success",
        details={
            "old_masked": mask_phone(old_phone) if old_phone else None,
            "new_masked": mask_phone(new_phone),
        },
        ip_hash=get_client_ip_hash(request),
    )
    db.commit()

    # Notify previous verified phone & email
    if old_phone:
        notifier.send_security_alert_sms(
            old_phone,
            f"Your JanAdhikar mobile number was updated to {mask_phone(new_phone)}.",
        )
    notifier.send_security_alert_email(
        user.email,
        "Mobile Number Updated",
        f"Your JanAdhikar verified mobile number was changed to {mask_phone(new_phone)}.",
    )
    return {"status": "phone_updated", "phone_number": mask_phone(user.phone_number), "phone_verified": True}


@router.patch("/me/preferences")
def update_preferences(
    payload: PreferenceUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not pref:
        pref = UserPreference(user_id=user.id)
        db.add(pref)

    if payload.preferred_language is not None:
        pref.preferred_language = payload.preferred_language
    if payload.state_code is not None:
        if payload.state_code == "":
            pref.state_id = None
        else:
            st = db.query(State).filter(State.code == payload.state_code.upper()).first()
            if not st:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="State code not found.")
            pref.state_id = st.id
    if payload.high_contrast is not None:
        pref.high_contrast = payload.high_contrast
    if payload.low_bandwidth_mode is not None:
        pref.low_bandwidth_mode = payload.low_bandwidth_mode

    db.commit()
    return {"status": "updated", "preferred_language": pref.preferred_language}


@router.get("/me/export")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP Act 2023 Right to Access / Data Portability export."""
    cases = db.query(Case).filter(Case.user_id == user.id).all()
    docs = db.query(GeneratedDocument).filter(GeneratedDocument.user_id == user.id).all()
    convs = db.query(Conversation).filter(Conversation.user_id == user.id).all()
    return {
        "exported_at": user.updated_at.isoformat(),
        "profile": {
            "id": str(user.id),
            "email": user.email,
            "email_verified": user.email_verified,
            "phone_number": mask_phone(user.phone_number) if user.phone_number else None,
            "phone_verified": user.phone_verified,
            "full_name": user.full_name,
            "role": user.role,
        },
        "cases": [{"id": str(c.id), "title": c.title, "status": c.status, "summary": c.summary} for c in cases],
        "generated_documents": [{"id": str(d.id), "title": d.rendered_title, "content": d.rendered_content} for d in docs],
        "conversations": [
            {
                "id": str(cv.id),
                "title": cv.title,
                "messages": [{"sender": m.sender, "content": m.content, "created_at": m.created_at.isoformat()} for m in cv.messages],
            }
            for cv in convs
        ],
    }


@router.delete("/me")
def delete_my_account(request: Request, response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP Act 2023 Right to Erasure."""
    uid = str(user.id)
    target_hashes = [hash_identifier(f"email:{user.email.lower()}")]
    if user.phone_number:
        target_hashes.append(hash_identifier(f"sms:{user.phone_number.lower()}"))

    # Remove orphaned OTP target PII and reporter email links before erasing user
    db.query(OTPChallenge).filter(OTPChallenge.target_hash.in_(target_hashes)).delete(synchronize_session=False)
    db.query(ContentReport).filter(ContentReport.reporter_email == user.email).update(
        {ContentReport.reporter_email: None}, synchronize_session=False
    )
    db.add(
        AuditLog(
            actor_id=None,
            action="user_deleted_self",
            resource_type="user",
            resource_id=uid,
            details_json={"reason": "user_erasure_request"},
            ip_hash=get_client_ip_hash(request),
        )
    )
    db.delete(user)
    db.commit()
    clear_auth_cookies(response)
    return {"status": "deleted", "message": "Your account and associated personal records have been erased."}
