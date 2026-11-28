"""Personal Case Tracking endpoints for signed-in citizens."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Case, CaseEvent, ProblemType, Scheme, State, User
from app.schemas.schemas import CaseCreateRequest, CaseEventCreateRequest, CaseUpdateRequest

router = APIRouter(prefix="/cases", tags=["Cases"])


def _serialize_case(c: Case) -> dict:
    return {
        "id": str(c.id),
        "title": c.title,
        "summary": c.summary,
        "status": c.status,
        "priority": c.priority,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
        "events": [
            {
                "id": str(ev.id),
                "event_type": ev.event_type,
                "description": ev.description,
                "event_date": ev.event_date.isoformat(),
            }
            for ev in c.events
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CaseCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pt_id = None
    if payload.problem_slug:
        pt = db.query(ProblemType).filter(ProblemType.slug == payload.problem_slug).first()
        if pt:
            pt_id = pt.id
    sc_id = None
    if payload.scheme_slug:
        sc = db.query(Scheme).filter(Scheme.slug == payload.scheme_slug).first()
        if sc:
            sc_id = sc.id
    st_id = None
    if payload.state_code:
        st = db.query(State).filter(State.code == payload.state_code.upper()).first()
        if st:
            st_id = st.id

    c = Case(
        user_id=user.id,
        problem_type_id=pt_id,
        scheme_id=sc_id,
        state_id=st_id,
        title=payload.title.strip(),
        summary=payload.summary.strip(),
        status="open",
        priority=payload.priority,
    )
    db.add(c)
    db.flush()
    db.add(CaseEvent(case_id=c.id, event_type="created", description="Citizen created personal case record."))
    db.commit()
    db.refresh(c)
    return _serialize_case(c)


@router.get("")
def list_cases(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Case).filter(Case.user_id == user.id).order_by(Case.updated_at.desc()).all()
    return {"items": [_serialize_case(c) for c in rows]}


@router.get("/{case_id}")
def get_case(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Case).filter(Case.id == case_id, Case.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    return _serialize_case(c)


@router.patch("/{case_id}")
def update_case(
    case_id: uuid.UUID,
    payload: CaseUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = db.query(Case).filter(Case.id == case_id, Case.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    if payload.title is not None:
        c.title = payload.title.strip()
    if payload.summary is not None:
        c.summary = payload.summary.strip()
    if payload.status is not None:
        c.status = payload.status
        db.add(CaseEvent(case_id=c.id, event_type="status_change", description=f"Status updated to {payload.status}"))
    if payload.priority is not None:
        c.priority = payload.priority
    db.commit()
    db.refresh(c)
    return _serialize_case(c)


@router.post("/{case_id}/events", status_code=status.HTTP_201_CREATED)
def add_case_event(
    case_id: uuid.UUID,
    payload: CaseEventCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = db.query(Case).filter(Case.id == case_id, Case.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    ev = CaseEvent(case_id=c.id, event_type=payload.event_type, description=payload.description.strip())
    db.add(ev)
    db.commit()
    db.refresh(c)
    return _serialize_case(c)


@router.delete("/{case_id}")
def delete_case(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Case).filter(Case.id == case_id, Case.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    db.delete(c)
    db.commit()
    return {"status": "deleted"}
