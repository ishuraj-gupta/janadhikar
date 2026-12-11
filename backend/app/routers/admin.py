"""Role-based Administration, Multi-stage Knowledge Verification & Audit endpoints."""

from datetime import datetime, timedelta, timezone
import hmac
import re
from urllib.parse import urlparse
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.ai.providers import get_embedding_provider
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import cache_delete_prefix, enforce_rate_limit
from app.core.source_sync import run_official_source_sync
from app.core.security import (
    ADMIN_ROLES,
    ALL_ROLES,
    get_client_ip_hash,
    require_roles,
    require_roles_with_recent_auth,
)
from app.models.models import (
    AdminMfaConfig,
    AuditLog,
    Case,
    Category,
    ContentReport,
    Feedback,
    GovernmentNews,
    KnowledgeArticle,
    KnowledgeChunk,
    OfficialSource,
    Scheme,
    SchemeScope,
    SchemeSyncCandidate,
    SchemeVersion,
    State,
    User,
    UserSession,
    VerificationRecord,
)
from app.schemas.schemas import (
    AdminSchemeCreateRequest,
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


@router.post(
    "/users/{user_id}/mfa/reset",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 30))],
)
def reset_user_mfa(
    user_id: uuid.UUID,
    request: Request,
    actor: User = Depends(require_roles_with_recent_auth("super_admin")),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    cfg = db.query(AdminMfaConfig).filter(AdminMfaConfig.user_id == u.id).first()
    if cfg:
        cfg.encrypted_secret = ""
        cfg.pending_encrypted_secret = None
        cfg.is_enabled = False
        cfg.recovery_code_hashes = []

    now = datetime.now(timezone.utc)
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
        "admin_mfa_reset",
        "user",
        str(u.id),
        {"sessions_revoked": len(active_sessions)},
        request,
    )
    db.commit()
    return {"id": str(u.id), "mfa_reset": True, "sessions_revoked": len(active_sessions)}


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


def _invalidate_scheme_cache() -> None:
    cache_delete_prefix("schemes:")
    cache_delete_prefix("scheme:")


def _slugify_scheme(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower().strip()).strip("-")
    return slug[:110] or f"scheme-{uuid.uuid4().hex[:8]}"


def _get_scheme_or_404_scoped(db: Session, scheme_id: uuid.UUID, actor: User) -> Scheme:
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    if actor.role == "state_admin" and actor.assigned_state_code:
        assigned_st = db.query(State).filter(State.code == actor.assigned_state_code.upper()).first()
        scope_state_ids = [sc.state_id for sc in scheme.scopes if sc.state_id is not None]
        if not assigned_st or assigned_st.id not in scope_state_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="State administrators may only manage schemes belonging to their assigned state.",
            )
    return scheme


@router.get("/schemes")
def list_admin_schemes(
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    schemes = db.query(Scheme).order_by(Scheme.updated_at.desc()).all()
    assigned_state_id = None
    if actor.role == "state_admin" and actor.assigned_state_code:
        st = db.query(State).filter(State.code == actor.assigned_state_code.upper()).first()
        assigned_state_id = st.id if st else None

    items = []
    for sch in schemes:
        state_ids = [sc.state_id for sc in sch.scopes if sc.state_id is not None]
        if actor.role == "state_admin":
            if not assigned_state_id or assigned_state_id not in state_ids:
                continue
        latest_ver = (
            db.query(SchemeVersion)
            .filter(SchemeVersion.scheme_id == sch.id)
            .order_by(SchemeVersion.version_number.desc())
            .first()
        )
        state_codes = [sc.state.code for sc in sch.scopes if sc.state is not None]
        items.append(
            {
                "id": str(sch.id),
                "slug": sch.slug,
                "title_en": latest_ver.title_en if latest_ver else sch.slug,
                "scheme_type": sch.scheme_type,
                "state_codes": state_codes,
                "responsible_department": sch.responsible_department,
                "official_application_url": sch.official_application_url,
                "information_status": sch.information_status,
                "version_status": latest_ver.status if latest_ver else "draft",
                "last_verified_at": sch.last_verified_at.isoformat(),
            }
        )
    return {"items": items}


@router.post(
    "/schemes",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("admin_ops", 40))],
)
def create_admin_scheme(
    payload: AdminSchemeCreateRequest,
    request: Request,
    actor: User = Depends(require_roles("super_admin", "state_admin", "content_editor", "editor", "approver")),
    db: Session = Depends(get_db),
):
    parsed_url = urlparse(payload.official_application_url.strip())
    if parsed_url.scheme != "https" or not parsed_url.netloc or "." not in parsed_url.netloc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Official application URL must be a valid https:// government/official link.",
        )

    category = db.query(Category).filter(Category.slug == payload.category_slug).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category slug.")

    state_obj = None
    if payload.scheme_type == "state":
        if not payload.state_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="State code is required for state-level schemes.",
            )
        state_obj = db.query(State).filter(State.code == payload.state_code.upper().strip()).first()
        if not state_obj:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid state code.")
    elif payload.state_code:
        state_obj = db.query(State).filter(State.code == payload.state_code.upper().strip()).first()

    if actor.role == "state_admin":
        if payload.scheme_type != "state" or not state_obj or state_obj.code != (actor.assigned_state_code or "").upper():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="State administrators may only create schemes for their assigned state.",
            )

    slug = _slugify_scheme(payload.slug or payload.title_en)
    if db.query(Scheme).filter(Scheme.slug == slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A scheme with this slug already exists.")

    domain = parsed_url.netloc.lower()
    base_url = f"https://{domain}"
    source = db.query(OfficialSource).filter(OfficialSource.base_url == base_url).first()
    if not source:
        source = OfficialSource(
            publisher_name=payload.responsible_department.strip()[:200],
            domain=domain[:150],
            base_url=base_url[:500],
            source_type="state_portal" if payload.scheme_type == "state" else "central_ministry",
        )
        db.add(source)
        db.flush()

    now = datetime.now(timezone.utc)
    can_publish = payload.publish_immediately and actor.role in {"super_admin", "approver", "state_admin"}
    ver_status = "published" if can_publish else "draft"

    scheme = Scheme(
        slug=slug,
        category_id=category.id,
        scheme_type=payload.scheme_type,
        responsible_department=payload.responsible_department.strip(),
        official_application_url=payload.official_application_url.strip(),
        official_source_id=source.id,
        information_status="verified" if can_publish else "pending_review",
        target_group=payload.target_group.strip(),
        is_featured=payload.is_featured,
        last_verified_at=now,
    )
    db.add(scheme)
    db.flush()

    version = SchemeVersion(
        scheme_id=scheme.id,
        version_number=1,
        title_en=payload.title_en.strip(),
        title_hi=(payload.title_hi or payload.title_en).strip(),
        summary_en=payload.summary_en.strip(),
        summary_hi=(payload.summary_hi or payload.summary_en).strip(),
        benefits_en=payload.benefits_en.strip(),
        benefits_hi=(payload.benefits_hi or payload.benefits_en).strip(),
        eligibility_summary_en=payload.eligibility_summary_en.strip(),
        eligibility_summary_hi=(payload.eligibility_summary_hi or payload.eligibility_summary_en).strip(),
        application_process_en=payload.application_process_en.strip(),
        application_process_hi=(payload.application_process_hi or payload.application_process_en).strip(),
        status=ver_status,
        author_id=actor.id,
        approver_id=actor.id if can_publish else None,
    )
    db.add(version)

    db.add(
        SchemeScope(
            scheme_id=scheme.id,
            is_national=(payload.scheme_type != "state"),
            state_id=state_obj.id if state_obj else None,
            coverage_notes=(
                f"Applicable in {state_obj.name_en}." if state_obj else "Applicable across India as per central guidelines."
            ),
        )
    )

    _log_audit(
        db,
        actor,
        "scheme_created",
        "scheme",
        str(scheme.id),
        {"slug": scheme.slug, "scheme_type": scheme.scheme_type, "status": ver_status},
        request,
    )
    db.commit()
    _invalidate_scheme_cache()
    return {"id": str(scheme.id), "slug": scheme.slug, "status": ver_status}


@router.post(
    "/schemes/{scheme_id}/archive",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def archive_admin_scheme(
    scheme_id: uuid.UUID,
    request: Request,
    actor: User = Depends(require_roles("super_admin", "state_admin", "approver")),
    db: Session = Depends(get_db),
):
    scheme = _get_scheme_or_404_scoped(db, scheme_id, actor)
    scheme.information_status = "archived"
    versions = db.query(SchemeVersion).filter(SchemeVersion.scheme_id == scheme.id).all()
    for ver in versions:
        ver.status = "archived"
    _log_audit(db, actor, "scheme_archived", "scheme", str(scheme.id), {"slug": scheme.slug}, request)
    db.commit()
    _invalidate_scheme_cache()
    return {"id": str(scheme.id), "slug": scheme.slug, "status": "archived"}


@router.post(
    "/schemes/{scheme_id}/publish",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def publish_admin_scheme(
    scheme_id: uuid.UUID,
    request: Request,
    actor: User = Depends(require_roles("super_admin", "state_admin", "approver")),
    db: Session = Depends(get_db),
):
    scheme = _get_scheme_or_404_scoped(db, scheme_id, actor)
    now = datetime.now(timezone.utc)
    scheme.information_status = "verified"
    scheme.last_verified_at = now
    latest_ver = (
        db.query(SchemeVersion)
        .filter(SchemeVersion.scheme_id == scheme.id)
        .order_by(SchemeVersion.version_number.desc())
        .first()
    )
    if latest_ver:
        latest_ver.status = "published"
        latest_ver.approver_id = actor.id
    _log_audit(db, actor, "scheme_published", "scheme", str(scheme.id), {"slug": scheme.slug}, request)
    db.commit()
    _invalidate_scheme_cache()
    return {"id": str(scheme.id), "slug": scheme.slug, "status": "published"}


@router.delete(
    "/schemes/{scheme_id}",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 40))],
)
def delete_admin_scheme(
    scheme_id: uuid.UUID,
    request: Request,
    actor: User = Depends(require_roles_with_recent_auth("super_admin")),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    slug = scheme.slug
    _log_audit(db, actor, "scheme_deleted", "scheme", str(scheme.id), {"slug": slug}, request)
    db.delete(scheme)
    db.commit()
    _invalidate_scheme_cache()
    return {"deleted": True, "slug": slug}


@router.get("/scheme-sync/queue")
def list_scheme_sync_queue(
    actor: User = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SchemeSyncCandidate)
        .order_by(SchemeSyncCandidate.status.asc(), SchemeSyncCandidate.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "items": [
            {
                "id": str(r.id),
                "candidate_type": r.candidate_type,
                "source_name": r.source_name,
                "title": r.title,
                "summary": r.summary,
                "source_url": r.source_url,
                "scheme_id": str(r.scheme_id) if r.scheme_id else None,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post(
    "/scheme-sync/run",
    dependencies=[Depends(enforce_rate_limit("admin_sync", 10))],
)
def trigger_scheme_sync(
    request: Request,
    actor: User = Depends(require_roles("super_admin", "approver", "reviewer")),
    db: Session = Depends(get_db),
):
    result = run_official_source_sync(db)
    _log_audit(db, actor, "official_source_sync_run", "scheme_sync", "manual", result, request)
    db.commit()
    return result


@router.post(
    "/scheme-sync/{candidate_id}/dismiss",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def dismiss_scheme_sync_candidate(
    candidate_id: uuid.UUID,
    request: Request,
    actor: User = Depends(require_roles("super_admin", "approver", "reviewer", "state_admin")),
    db: Session = Depends(get_db),
):
    cand = db.query(SchemeSyncCandidate).filter(SchemeSyncCandidate.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sync candidate not found.")
    cand.status = "dismissed"
    cand.reviewed_by = actor.id
    _log_audit(db, actor, "scheme_sync_dismissed", "scheme_sync", str(cand.id), {"url": cand.source_url}, request)
    db.commit()
    return {"id": str(cand.id), "status": cand.status}


@router.post(
    "/scheme-sync/{candidate_id}/archive-scheme",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def archive_scheme_from_sync(
    candidate_id: uuid.UUID,
    request: Request,
    actor: User = Depends(require_roles("super_admin", "approver", "state_admin")),
    db: Session = Depends(get_db),
):
    cand = db.query(SchemeSyncCandidate).filter(SchemeSyncCandidate.id == candidate_id).first()
    if not cand or not cand.scheme_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked scheme alert not found.")
    scheme = _get_scheme_or_404_scoped(db, cand.scheme_id, actor)
    scheme.information_status = "archived"
    for ver in db.query(SchemeVersion).filter(SchemeVersion.scheme_id == scheme.id).all():
        ver.status = "archived"
    cand.status = "approved"
    cand.reviewed_by = actor.id
    _log_audit(
        db,
        actor,
        "scheme_archived_via_sync",
        "scheme",
        str(scheme.id),
        {"candidate_id": str(cand.id), "slug": scheme.slug},
        request,
    )
    db.commit()
    _invalidate_scheme_cache()
    return {"id": str(cand.id), "scheme_id": str(scheme.id), "status": "archived"}


@router.post(
    "/scheme-sync/cron",
    dependencies=[Depends(enforce_rate_limit("admin_sync_cron", 6))],
)
def cron_scheme_sync(
    x_sync_token: str | None = Header(default=None, alias="X-Sync-Token"),
    db: Session = Depends(get_db),
):
    expected = get_settings().sync_cron_token.strip()
    if not expected or len(expected) < 16:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Scheduled sync token not configured.")
    if not x_sync_token or not hmac.compare_digest(x_sync_token.strip(), expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid sync token.")
    result = run_official_source_sync(db)
    return {"ok": True, **result}


@router.get(
    "/news",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def list_admin_news_queue(
    status_filter: str = "level_2_pending",
    actor: User = Depends(require_roles("reviewer", "approver", "super_admin", "researcher")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(GovernmentNews)
        .filter(GovernmentNews.verification_status == status_filter)
        .order_by(GovernmentNews.created_at.desc())
        .limit(100)
        .all()
    )
    return {
        "items": [
            {
                "id": str(n.id),
                "headline": n.headline,
                "summary": n.summary,
                "category": n.category,
                "jurisdiction_scope": n.jurisdiction_scope,
                "state_code": n.state_code,
                "department": n.department,
                "source_name": n.source_name,
                "source_url": n.source_url,
                "verification_status": n.verification_status,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ]
    }


@router.post(
    "/news/{news_id}/verify",
    dependencies=[Depends(enforce_rate_limit("admin_ops", 60))],
)
def verify_government_news(
    news_id: uuid.UUID,
    decision: str,
    request: Request,
    actor: User = Depends(require_roles("reviewer", "approver", "super_admin")),
    db: Session = Depends(get_db),
):
    if decision not in ("level_1_verified", "level_3_rejected"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Decision must be 'level_1_verified' or 'level_3_rejected'.",
        )
    item = db.query(GovernmentNews).filter(GovernmentNews.id == news_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="News item not found.")
    old_status = item.verification_status
    item.verification_status = decision
    item.reviewed_by = actor.id
    _log_audit(
        db,
        actor,
        "government_news_verified",
        "government_news",
        str(item.id),
        {"old_status": old_status, "new_status": decision, "source_url": item.source_url},
        request,
    )
    db.commit()
    return {"id": str(item.id), "verification_status": item.verification_status}
