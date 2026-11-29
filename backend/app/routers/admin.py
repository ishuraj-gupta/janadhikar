"""Role-based Administration, Multi-stage Knowledge Verification & Audit endpoints."""

from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.ai.providers import get_embedding_provider
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    ADMIN_ROLES,
    ALL_ROLES,
    get_client_ip_hash,
    require_roles,
    require_roles_with_recent_auth,
)
from app.models.models import (
    AuditLog,
    Case,
    Category,
    ContentReport,
    Feedback,
    KnowledgeArticle,
    KnowledgeChunk,
    OfficialSource,
    Scheme,
    State,
    User,
    UserSession,
    VerificationRecord,
)
from app.schemas.schemas import (
    ContentReportResolveRequest,
    KnowledgeCreateRequest,
    KnowledgeUpdateRequest,
    ReviewActionRequest,
    RoleUpdateRequest,
)

router = APIRouter(prefix="/admin", tags=["Administration"])


def _log_audit(db: Session, actor: User, action: str, rtype: str, rid: str, details: dict, request: Request):
    db.add(
        AuditLog(
            actor_id=actor.id,
            action=action,
            resource_type=rtype,
            resource_id=rid,
            details_json=details,
            ip_hash=get_client_ip_hash(request),
        )
    )


def _get_article_or_404_scoped(db: Session, article_id: uuid.UUID, actor: User) -> KnowledgeArticle:
    art = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if not art:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge article not found.")
    if actor.role == "state_admin" and actor.assigned_state_code:
        assigned_st = db.query(State).filter(State.code == actor.assigned_state_code.upper()).first()
        if not assigned_st or art.state_id != assigned_st.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="State administrators may only access articles belonging to their assigned state.",
            )
    return art


@router.post("/knowledge", status_code=status.HTTP_201_CREATED)
def create_knowledge(
    payload: KnowledgeCreateRequest,
    request: Request,
    actor: User = Depends(require_roles("researcher", "content_editor", "state_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    if db.query(KnowledgeArticle).filter(KnowledgeArticle.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Slug already exists.")

    cat = db.query(Category).filter(Category.slug == payload.category_slug).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

    src = db.query(OfficialSource).filter(OfficialSource.domain == payload.source_domain).first()
    if not src:
        src = db.query(OfficialSource).first()

    if not payload.evidence_url.strip().lower().startswith("https://"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Evidence URL must use HTTPS.")

    if actor.role == "state_admin" and actor.assigned_state_code:
        if payload.jurisdiction_level != "state" or (payload.state_code or "").upper() != actor.assigned_state_code.upper():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="State administrators may only author knowledge articles for their assigned state.",
            )

    st_id = None
    if payload.state_code:
        st = db.query(State).filter(State.code == payload.state_code.upper()).first()
        if st:
            st_id = st.id

    art = KnowledgeArticle(
        slug=payload.slug.strip(),
        title_en=payload.title_en.strip(),
        title_hi=payload.title_hi.strip(),
        body_en=payload.body_en.strip(),
        body_hi=payload.body_hi.strip(),
        jurisdiction_level=payload.jurisdiction_level,
        state_id=st_id,
        category_id=cat.id,
        official_source_id=src.id,
        evidence_url=payload.evidence_url.strip(),
        status="draft",
        version=1,
        author_id=actor.id,
    )
    db.add(art)
    db.flush()
    db.add(
        VerificationRecord(
            entity_type="article",
            entity_id=art.id,
            action="created_draft",
            actor_id=actor.id,
            notes="Draft created",
            evidence_reference=art.evidence_url,
        )
    )
    _log_audit(db, actor, "knowledge_create", "knowledge_article", str(art.id), {"slug": art.slug}, request)
    db.commit()
    return {"id": str(art.id), "slug": art.slug, "status": art.status}


@router.patch("/knowledge/{article_id}")
def update_knowledge(
    article_id: uuid.UUID,
    payload: KnowledgeUpdateRequest,
    request: Request,
    actor: User = Depends(require_roles("researcher", "content_editor", "state_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    art = _get_article_or_404_scoped(db, article_id, actor)

    if payload.title_en is not None:
        art.title_en = payload.title_en.strip()
    if payload.title_hi is not None:
        art.title_hi = payload.title_hi.strip()
    if payload.body_en is not None:
        art.body_en = payload.body_en.strip()
    if payload.body_hi is not None:
        art.body_hi = payload.body_hi.strip()
    if payload.evidence_url is not None:
        if not payload.evidence_url.strip().lower().startswith("https://"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Evidence URL must use HTTPS.")
        art.evidence_url = payload.evidence_url.strip()
    art.version += 1
    art.status = "draft"

    _log_audit(db, actor, "knowledge_update", "knowledge_article", str(art.id), {"version": art.version}, request)
    db.commit()
    return {"id": str(art.id), "status": art.status, "version": art.version}


@router.post("/knowledge/{article_id}/submit-review")
def submit_knowledge_for_review(
    article_id: uuid.UUID,
    payload: ReviewActionRequest,
    request: Request,
    actor: User = Depends(require_roles("researcher", "content_editor", "state_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    art = _get_article_or_404_scoped(db, article_id, actor)
    art.status = "in_review"
    db.add(
        VerificationRecord(
            entity_type="article",
            entity_id=art.id,
            action="submitted",
            actor_id=actor.id,
            notes=payload.notes,
            evidence_reference=art.evidence_url,
        )
    )
    _log_audit(db, actor, "knowledge_submit_review", "knowledge_article", str(art.id), {}, request)
    db.commit()
    return {"id": str(art.id), "status": art.status}


@router.post("/knowledge/{article_id}/approve")
def approve_knowledge(
    article_id: uuid.UUID,
    payload: ReviewActionRequest,
    request: Request,
    actor: User = Depends(require_roles("reviewer", "approver", "super_admin")),
    db: Session = Depends(get_db),
):
    art = _get_article_or_404_scoped(db, article_id, actor)

    # Separation of duties: an author must NOT independently approve their own content
    if art.author_id and art.author_id == actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Separation of duties violation: the author of a knowledge article cannot approve their own content.",
        )

    art.status = "approved"
    art.reviewer_id = actor.id
    art.approver_id = actor.id
    art.verified_at = datetime.now(timezone.utc)
    art.review_due_at = art.verified_at + timedelta(days=90)

    db.add(
        VerificationRecord(
            entity_type="article",
            entity_id=art.id,
            action="approved",
            actor_id=actor.id,
            notes=payload.notes,
            evidence_reference=art.evidence_url,
        )
    )
    _log_audit(db, actor, "knowledge_approve", "knowledge_article", str(art.id), {}, request)
    db.commit()
    return {"id": str(art.id), "status": art.status}


@router.post("/knowledge/{article_id}/publish")
def publish_knowledge(
    article_id: uuid.UUID,
    payload: ReviewActionRequest,
    request: Request,
    actor: User = Depends(require_roles("approver", "super_admin")),
    db: Session = Depends(get_db),
):
    art = _get_article_or_404_scoped(db, article_id, actor)
    if art.author_id and art.author_id == actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Separation of duties violation: the author cannot publish their own content.",
        )
    if art.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Knowledge article must be approved by an independent reviewer/approver before publishing.",
        )

    now = datetime.now(timezone.utc)
    art.status = "published"
    art.verified_at = now

    # Rebuild vector chunk for RAG retrieval
    db.query(KnowledgeChunk).filter(KnowledgeChunk.article_id == art.id).delete()
    embedder = get_embedding_provider()
    emb = embedder.embed(f"{art.title_en} {art.title_hi} {art.body_en} {art.body_hi}")
    db.add(
        KnowledgeChunk(
            article_id=art.id,
            chunk_index=0,
            content_en=art.body_en,
            content_hi=art.body_hi,
            embedding=emb,
            metadata_json={"slug": art.slug, "url": art.evidence_url},
            verified_at=now,
        )
    )

    db.add(
        VerificationRecord(
            entity_type="article",
            entity_id=art.id,
            action="published",
            actor_id=actor.id,
            notes=payload.notes,
            evidence_reference=art.evidence_url,
        )
    )
    _log_audit(db, actor, "knowledge_publish", "knowledge_article", str(art.id), {}, request)
    db.commit()
    return {"id": str(art.id), "status": art.status}


@router.get("/reviews")
def list_reviews(
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    articles = db.query(KnowledgeArticle).order_by(KnowledgeArticle.updated_at.desc()).all()
    return {
        "items": [
            {
                "id": str(a.id),
                "slug": a.slug,
                "title_en": a.title_en,
                "status": a.status,
                "version": a.version,
                "evidence_url": a.evidence_url,
                "author_id": str(a.author_id) if a.author_id else None,
                "verified_at": a.verified_at.isoformat() if a.verified_at else None,
                "updated_at": a.updated_at.isoformat(),
            }
            for a in articles
        ]
    }


@router.get("/audit-logs")
def list_audit_logs(
    actor: User = Depends(require_roles("super_admin", "reviewer", "approver", "support_admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return {
        "items": [
            {
                "id": str(l.id),
                "actor_id": str(l.actor_id) if l.actor_id else None,
                "action": l.action,
                "resource_type": l.resource_type,
                "resource_id": l.resource_id,
                "details": l.details_json,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


@router.get("/reports")
def list_reports(
    actor: User = Depends(require_roles("super_admin", "reviewer", "support_admin", "state_admin")),
    db: Session = Depends(get_db),
):
    reports = db.query(ContentReport).order_by(ContentReport.created_at.desc()).limit(100).all()
    return {
        "items": [
            {
                "id": str(r.id),
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "reason": r.reason,
                "details": r.details,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ]
    }


@router.patch("/reports/{report_id}")
def resolve_report(
    report_id: uuid.UUID,
    payload: ContentReportResolveRequest,
    request: Request,
    actor: User = Depends(require_roles("super_admin", "reviewer", "support_admin")),
    db: Session = Depends(get_db),
):
    rep = db.query(ContentReport).filter(ContentReport.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    rep.status = payload.status
    rep.resolved_by = actor.id
    _log_audit(db, actor, "report_status_change", "content_report", str(rep.id), {"status": payload.status}, request)
    db.commit()
    return {"id": str(rep.id), "status": rep.status}


@router.get("/users")
def list_users(
    actor: User = Depends(require_roles("super_admin", "support_admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).limit(100).all()
    return {
        "items": [
            {
                "id": str(u.id),
                "email": u.email,
                "email_verified": u.email_verified,
                "phone_verified": u.phone_verified,
                "full_name": u.full_name,
                "role": u.role,
                "account_status": u.account_status,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.patch(
    "/users/{user_id}/role",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def update_user_role(
    user_id: uuid.UUID,
    payload: RoleUpdateRequest,
    request: Request,
    actor: User = Depends(require_roles_with_recent_auth("super_admin")),
    db: Session = Depends(get_db),
):
    if payload.role not in ALL_ROLES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role.")
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if u.id == actor.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Super administrators cannot change their own role.",
        )

    now = datetime.now(timezone.utc)
    old_role = u.role
    u.role = payload.role
    u.session_version += 1
    active_sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == u.id, UserSession.revoked_at.is_(None))
        .all()
    )
    for sess in active_sessions:
        sess.revoked_at = now

    _log_audit(
        db,
        actor,
        "user_role_update",
        "user",
        str(u.id),
        {"old_role": old_role, "new_role": payload.role, "sessions_revoked": len(active_sessions)},
        request,
    )
    db.commit()
    return {"id": str(u.id), "role": u.role, "sessions_revoked": len(active_sessions)}


@router.get("/analytics")
def get_admin_analytics(
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    return {
        "users_count": db.query(User).count(),
        "schemes_count": db.query(Scheme).count(),
        "states_count": db.query(State).count(),
        "articles_published": db.query(KnowledgeArticle).filter(KnowledgeArticle.status == "published").count(),
        "articles_pending_review": db.query(KnowledgeArticle).filter(KnowledgeArticle.status.in_(["draft", "in_review", "approved"])).count(),
        "open_reports": db.query(ContentReport).filter(ContentReport.status == "open").count(),
        "cases_count": db.query(Case).count(),
        "feedback_helpful": db.query(Feedback).filter(Feedback.rating == "helpful").count(),
        "feedback_not_helpful": db.query(Feedback).filter(Feedback.rating == "not_helpful").count(),
    }
