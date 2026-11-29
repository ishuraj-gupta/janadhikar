"""Public directory, categories, problem workflows, templates, sources, reports & contact APIs."""

import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import cache_get, cache_set, enforce_rate_limit
from app.models.models import (
    Category,
    ContactInquiry,
    ContentReport,
    KnowledgeArticle,
    OfficialSource,
    ProblemType,
    State,
    Template,
    TemplateVersion,
)
from app.schemas.schemas import ContactRequest, ContentReportCreateRequest

router = APIRouter(tags=["Public"])


@router.get("/states")
def list_states(db: Session = Depends(get_db)):
    cached = cache_get("states:all")
    if cached:
        return json.loads(cached)
    rows = db.query(State).order_by(State.region_type.asc(), State.name_en.asc()).all()
    data = {
        "total": len(rows),
        "items": [
            {
                "id": str(s.id),
                "code": s.code,
                "name_en": s.name_en,
                "name_hi": s.name_hi,
                "region_type": s.region_type,
                "capital": s.capital,
                "official_portal_url": s.official_portal_url,
                "grievance_portal_url": s.grievance_portal_url,
                "verification_status": s.verification_status,
                "coverage_notes": s.coverage_notes,
                "last_verified_at": s.last_verified_at.isoformat(),
                "district_count": len(s.districts),
            }
            for s in rows
        ],
    }
    cache_set("states:all", json.dumps(data), ttl_seconds=300)
    return data


@router.get("/states/{code}")
def get_state_detail(code: str, db: Session = Depends(get_db)):
    norm_code = code.upper()
    cache_key = f"state:{norm_code}"
    cached = cache_get(cache_key)
    if cached:
        return json.loads(cached)
    s = db.query(State).filter(State.code == norm_code).first()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="State or Union Territory not found.")
    data = {
        "id": str(s.id),
        "code": s.code,
        "name_en": s.name_en,
        "name_hi": s.name_hi,
        "region_type": s.region_type,
        "capital": s.capital,
        "official_portal_url": s.official_portal_url,
        "grievance_portal_url": s.grievance_portal_url,
        "verification_status": s.verification_status,
        "coverage_notes": s.coverage_notes,
        "last_verified_at": s.last_verified_at.isoformat(),
        "districts": [
            {
                "id": str(d.id),
                "name_en": d.name_en,
                "name_hi": d.name_hi,
                "helpline_info": d.helpline_info,
            }
            for d in sorted(s.districts, key=lambda x: x.name_en)
        ],
    }
    cache_set(cache_key, json.dumps(data), ttl_seconds=300)
    return data


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cached = cache_get("categories:all")
    if cached:
        return json.loads(cached)
    rows = db.query(Category).order_by(Category.sort_order.asc()).all()
    data = {
        "items": [
            {
                "id": str(c.id),
                "slug": c.slug,
                "name_en": c.name_en,
                "name_hi": c.name_hi,
                "description_en": c.description_en,
                "description_hi": c.description_hi,
                "icon_name": c.icon_name,
            }
            for c in rows
        ]
    }
    cache_set("categories:all", json.dumps(data), ttl_seconds=300)
    return data


@router.get("/sources")
def list_sources(db: Session = Depends(get_db)):
    cached = cache_get("sources:all")
    if cached:
        return json.loads(cached)
    sources = db.query(OfficialSource).order_by(OfficialSource.publisher_name.asc()).all()
    articles = (
        db.query(KnowledgeArticle)
        .filter(KnowledgeArticle.status == "published")
        .order_by(KnowledgeArticle.verified_at.desc())
        .all()
    )
    data = {
        "sources": [
            {
                "id": str(s.id),
                "publisher_name": s.publisher_name,
                "domain": s.domain,
                "base_url": s.base_url,
                "source_type": s.source_type,
                "last_checked_at": s.last_checked_at.isoformat(),
            }
            for s in sources
        ],
        "verified_articles": [
            {
                "id": str(a.id),
                "slug": a.slug,
                "title_en": a.title_en,
                "title_hi": a.title_hi,
                "evidence_url": a.evidence_url,
                "publisher": a.official_source.publisher_name,
                "jurisdiction": a.jurisdiction_level,
                "version": a.version,
                "verified_at": a.verified_at.isoformat() if a.verified_at else None,
            }
            for a in articles
        ],
    }
    cache_set("sources:all", json.dumps(data), ttl_seconds=300)
    return data


@router.get("/problems")
def list_problems(db: Session = Depends(get_db)):
    cached = cache_get("problems:all")
    if cached:
        return json.loads(cached)
    rows = db.query(ProblemType).all()
    data = {
        "items": [
            {
                "id": str(p.id),
                "slug": p.slug,
                "category_slug": p.category.slug,
                "title_en": p.title_en,
                "title_hi": p.title_hi,
                "description_en": p.description_en,
                "description_hi": p.description_hi,
                "severity_default": p.severity_default,
                "step_count": len(p.diagnostic_rules),
            }
            for p in rows
        ]
    }
    cache_set("problems:all", json.dumps(data), ttl_seconds=300)
    return data


@router.get("/problems/{slug}")
def get_problem_detail(slug: str, db: Session = Depends(get_db)):
    cache_key = f"problem:{slug}"
    cached = cache_get(cache_key)
    if cached:
        return json.loads(cached)
    p = db.query(ProblemType).filter(ProblemType.slug == slug).first()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem workflow not found.")
    data = {
        "id": str(p.id),
        "slug": p.slug,
        "category_slug": p.category.slug,
        "title_en": p.title_en,
        "title_hi": p.title_hi,
        "description_en": p.description_en,
        "description_hi": p.description_hi,
        "severity_default": p.severity_default,
        "steps": [
            {
                "step_order": r.step_order,
                "question_key": r.question_key,
                "question_en": r.question_en,
                "question_hi": r.question_hi,
                "options": r.options_json,
            }
            for r in sorted(p.diagnostic_rules, key=lambda x: x.step_order)
        ],
    }
    cache_set(cache_key, json.dumps(data), ttl_seconds=300)
    return data


@router.get("/templates")
def list_templates(db: Session = Depends(get_db)):
    cached = cache_get("templates:all")
    if cached:
        return json.loads(cached)
    rows = db.query(Template).filter(Template.is_active == True).all()  # noqa: E712
    items = []
    for t in rows:
        ver = (
            db.query(TemplateVersion)
            .filter(TemplateVersion.template_id == t.id, TemplateVersion.status == "published")
            .order_by(TemplateVersion.version_number.desc())
            .first()
        )
        if not ver:
            continue
        items.append(
            {
                "id": str(t.id),
                "slug": t.slug,
                "template_type": t.template_type,
                "title_en": ver.title_en,
                "title_hi": ver.title_hi,
                "fields_schema": ver.fields_schema_json,
                "required_documents": ver.required_docs_json,
                "last_verified_at": ver.last_verified_at.isoformat(),
            }
        )
    data = {"items": items}
    cache_set("templates:all", json.dumps(data), ttl_seconds=300)
    return data


@router.post(
    "/reports",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("public_reports", 15))],
)
def report_incorrect_info(payload: ContentReportCreateRequest, db: Session = Depends(get_db)):
    rep = ContentReport(
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        reporter_email=payload.reporter_email,
        reason=payload.reason.strip(),
        details=payload.details.strip(),
        status="open",
    )
    db.add(rep)
    db.commit()
    return {"status": "submitted", "id": str(rep.id)}


@router.post(
    "/contact",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("public_contact", 15))],
)
def submit_contact(payload: ContactRequest, db: Session = Depends(get_db)):
    inquiry = ContactInquiry(
        name=payload.name.strip(),
        email=payload.email.lower(),
        subject=payload.subject.strip(),
        message=payload.message.strip(),
    )
    db.add(inquiry)
    db.commit()
    return {"status": "received", "id": str(inquiry.id)}
