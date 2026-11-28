"""Authentication endpoints: register, login, logout, refresh."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_client_ip_hash,
    get_current_user_optional,
    hash_password,
    verify_password,
)
from app.models.models import AuditLog, ConsentRecord, State, User, UserPreference
from app.schemas.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _serialize_user(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "assigned_state_code": user.assigned_state_code,
        "created_at": user.created_at.isoformat(),
    }


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("auth_register", settings.rate_limit_auth_per_minute))],
)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not payload.dpdp_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit DPDP privacy consent is required to create an optional account.",
        )
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    state_id = None
    if payload.state_code:
        st = db.query(State).filter(State.code == payload.state_code.upper()).first()
        if st:
            state_id = st.id

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="citizen",
        is_active=True,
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
    ip_hash = get_client_ip_hash(request)
    db.add(ConsentRecord(user_id=user.id, consent_type="dpdp_account", granted=True, ip_hash=ip_hash))
    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_registered",
            resource_type="user",
            resource_id=str(user.id),
            details_json={"role": "citizen"},
            ip_hash=ip_hash,
        )
    )
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
        user=_serialize_user(user),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_rate_limit("auth_login", settings.rate_limit_auth_per_minute))],
)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_active == True).first()  # noqa: E712
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_login",
            resource_type="user",
            resource_id=str(user.id),
            details_json={"role": user.role},
            ip_hash=get_client_ip_hash(request),
        )
    )
    db.commit()

    return TokenResponse(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
        user=_serialize_user(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    try:
        uid = uuid.UUID(decoded["sub"])
    except (KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    user = db.query(User).filter(User.id == uid, User.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive or deleted.")

    return TokenResponse(
        access_token=create_access_token(user.id, user.role),
        refresh_token=create_refresh_token(user.id, user.role),
        user=_serialize_user(user),
    )


@router.post("/logout")
def logout(request: Request, user: User | None = Depends(get_current_user_optional), db: Session = Depends(get_db)):
    if user:
        db.add(
            AuditLog(
                actor_id=user.id,
                action="user_logout",
                resource_type="user",
                resource_id=str(user.id),
                details_json={},
                ip_hash=get_client_ip_hash(request),
            )
        )
        db.commit()
    return {"status": "logged_out"}
