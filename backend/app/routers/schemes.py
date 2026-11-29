"""Government Schemes discovery, filtering, eligibility, documents & sources API."""

import json
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import cache_get, cache_set
from app.models.models import (
    Category,
    EligibilityRule,
    OfficialSource,
    RequiredDocument,
    Scheme,
    SchemeScope,
    SchemeVersion,
    State,
)

router = APIRouter(prefix="/schemes", tags=["Schemes"])


def _find_scheme(db: Session, id_or_slug: str) -> Scheme:
    try:
        uid = uuid.UUID(id_or_slug)
        scheme = db.query(Scheme).filter(Scheme.id == uid).first()
    except ValueError:
        scheme = db.query(Scheme).filter(Scheme.slug == id_or_slug).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    return scheme


def _serialize_scheme_summary(scheme: Scheme, version: SchemeVersion, state_codes: list[str]) -> dict:
    return {
        "id": str(scheme.id),
        "slug": scheme.slug,
        "scheme_type": scheme.scheme_type,
        "category": {
            "slug": scheme.category.slug,
            "name_en": scheme.category.name_en,
            "name_hi": scheme.category.name_hi,
        },
        "target_group": scheme.target_group,
        "is_featured": scheme.is_featured,
        "responsible_department": scheme.responsible_department,
        "official_application_url": scheme.official_application_url,
        "official_source": {
            "publisher_name": scheme.official_source.publisher_name,
            "domain": scheme.official_source.domain,
            "base_url": scheme.official_source.base_url,
        },
        "information_status": scheme.information_status,
        "last_verified_at": scheme.last_verified_at.isoformat(),
        "title_en": version.title_en,
        "title_hi": version.title_hi,
        "summary_en": version.summary_en,
        "summary_hi": version.summary_hi,
        "benefits_en": version.benefits_en,
        "benefits_hi": version.benefits_hi,
        "applicability": "All India (National)" if not state_codes else f"State: {', '.join(state_codes)}",
        "state_codes": state_codes,
    }


@router.get("")
def list_schemes(
    q: Optional[str] = Query(default=None, max_length=120),
    state: Optional[str] = Query(default=None, max_length=10),
    category: Optional[str] = Query(default=None, max_length=64),
    scheme_type: Optional[str] = Query(default=None, max_length=24),
    target_group: Optional[str] = Query(default=None, max_length=64),
    featured: Optional[bool] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    cache_key = f"schemes:{q}:{state}:{category}:{scheme_type}:{target_group}:{featured}:{page}:{limit}"
    cached = cache_get(cache_key)
    if cached:
        return json.loads(cached)

    query = (
        db.query(Scheme, SchemeVersion)
        .join(SchemeVersion, SchemeVersion.scheme_id == Scheme.id)
        .filter(SchemeVersion.status == "published")
    )
    if category:
        query = query.join(Category, Scheme.category_id == Category.id).filter(Category.slug == category)
    if scheme_type:
        query = query.filter(Scheme.scheme_type == scheme_type)
    if target_group:
        query = query.filter(Scheme.target_group == target_group)
    if featured is not None:
        query = query.filter(Scheme.is_featured == featured)
    if q:
        like_q = f"%{q.strip()}%"
        query = query.filter(
            or_(
                SchemeVersion.title_en.ilike(like_q),
                SchemeVersion.title_hi.ilike(like_q),
                SchemeVersion.summary_en.ilike(like_q),
                SchemeVersion.summary_hi.ilike(like_q),
                Scheme.responsible_department.ilike(like_q),
            )
        )
    if state:
        st = db.query(State).filter(State.code == state.upper()).first()
        if st:
            matching_ids = [
                sc.scheme_id
                for sc in db.query(SchemeScope).filter(
                    or_(SchemeScope.is_national == True, SchemeScope.state_id == st.id)  # noqa: E712
                ).all()
            ]
            query = query.filter(Scheme.id.in_(matching_ids))

    total = query.count()
    rows = query.order_by(Scheme.is_featured.desc(), SchemeVersion.title_en.asc()).offset((page - 1) * limit).limit(limit).all()

    items = []
    for scheme, version in rows:
        state_codes = [s.state.code for s in scheme.scopes if not s.is_national and s.state]
        items.append(_serialize_scheme_summary(scheme, version, state_codes))

    result = {"total": total, "page": page, "limit": limit, "items": items}
    cache_set(cache_key, json.dumps(result), ttl_seconds=60)
    return result


@router.get("/{id_or_slug}")
def get_scheme_detail(id_or_slug: str, db: Session = Depends(get_db)):
    cache_key = f"scheme_detail:{id_or_slug}"
    cached = cache_get(cache_key)
    if cached:
        return json.loads(cached)
    scheme = _find_scheme(db, id_or_slug)
    version = (
        db.query(SchemeVersion)
        .filter(SchemeVersion.scheme_id == scheme.id, SchemeVersion.status == "published")
        .order_by(SchemeVersion.version_number.desc())
        .first()
    )
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No published version for this scheme.")
    state_codes = [s.state.code for s in scheme.scopes if not s.is_national and s.state]
    base = _serialize_scheme_summary(scheme, version, state_codes)
    base.update(
        {
            "eligibility_summary_en": version.eligibility_summary_en,
            "eligibility_summary_hi": version.eligibility_summary_hi,
            "application_process_en": version.application_process_en,
            "application_process_hi": version.application_process_hi,
            "scopes": [
                {
                    "is_national": sc.is_national,
                    "state_code": sc.state.code if sc.state else None,
                    "state_name": sc.state.name_en if sc.state else "All India",
                    "coverage_notes": sc.coverage_notes,
                }
                for sc in scheme.scopes
            ],
            "eligibility_rules": [
                {
                    "id": str(r.id),
                    "rule_key": r.rule_key,
                    "label_en": r.rule_label_en,
                    "label_hi": r.rule_label_hi,
                    "operator": r.operator,
                    "rule_value": r.rule_value,
                    "is_mandatory": r.is_mandatory,
                }
                for r in scheme.eligibility_rules
            ],
            "required_documents": [
                {
                    "id": str(d.id),
                    "name_en": d.document_name_en,
                    "name_hi": d.document_name_hi,
                    "issuing_authority": d.issuing_authority,
                    "is_mandatory": d.is_mandatory,
                }
                for d in scheme.required_documents
            ],
        }
    )
    cache_set(cache_key, json.dumps(base), ttl_seconds=180)
    return base


@router.get("/{id_or_slug}/eligibility")
def get_scheme_eligibility(id_or_slug: str, db: Session = Depends(get_db)):
    scheme = _find_scheme(db, id_or_slug)
    rules = db.query(EligibilityRule).filter(EligibilityRule.scheme_id == scheme.id).all()
    return {
        "scheme_id": str(scheme.id),
        "slug": scheme.slug,
        "rules": [
            {
                "rule_key": r.rule_key,
                "label_en": r.rule_label_en,
                "label_hi": r.rule_label_hi,
                "operator": r.operator,
                "rule_value": r.rule_value,
                "is_mandatory": r.is_mandatory,
            }
            for r in rules
        ],
    }


@router.get("/{id_or_slug}/documents")
def get_scheme_documents(id_or_slug: str, db: Session = Depends(get_db)):
    scheme = _find_scheme(db, id_or_slug)
    docs = db.query(RequiredDocument).filter(RequiredDocument.scheme_id == scheme.id).all()
    return {
        "scheme_id": str(scheme.id),
        "slug": scheme.slug,
        "documents": [
            {
                "name_en": d.document_name_en,
                "name_hi": d.document_name_hi,
                "issuing_authority": d.issuing_authority,
                "notes_en": d.notes_en,
                "is_mandatory": d.is_mandatory,
            }
            for d in docs
        ],
    }


@router.get("/{id_or_slug}/sources")
def get_scheme_sources(id_or_slug: str, db: Session = Depends(get_db)):
    scheme = _find_scheme(db, id_or_slug)
    src = db.query(OfficialSource).filter(OfficialSource.id == scheme.official_source_id).first()
    return {
        "scheme_id": str(scheme.id),
        "slug": scheme.slug,
        "official_application_url": scheme.official_application_url,
        "last_verified_at": scheme.last_verified_at.isoformat(),
        "information_status": scheme.information_status,
        "publisher_name": src.publisher_name if src else "",
        "domain": src.domain if src else "",
        "base_url": src.base_url if src else "",
    }
