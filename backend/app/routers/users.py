"""User profile, preferences, saved items, DPDP export & deletion."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_client_ip_hash, get_current_user
from app.models.models import (
    AuditLog,
    Case,
    ConsentRecord,
    Conversation,
    GeneratedDocument,
    State,
    User,
    UserPreference,
)
from app.schemas.schemas import PreferenceUpdateRequest

router = APIRouter(prefix="/users", tags=["Users"])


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

    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "assigned_state_code": user.assigned_state_code,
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
    }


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
        "profile": {"id": str(user.id), "email": user.email, "full_name": user.full_name, "role": user.role},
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
def delete_my_account(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP Act 2023 Right to Erasure."""
    uid = str(user.id)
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
    return {"status": "deleted", "message": "Your account and associated personal records have been erased."}
