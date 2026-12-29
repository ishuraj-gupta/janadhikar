"""AI Citizen Assistant, Diagnosis, Eligibility, Drafting & Feedback endpoints."""

from datetime import datetime, timezone
import re
import threading
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.ai.rag_engine import (
    classify_intent,
    classify_problem,
    detect_jurisdiction,
    detect_language,
    run_rag_pipeline,
)
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit, get_quota_count, increment_quota_count
from app.core.security import (
    check_sensitive_data,
    get_client_ip_hash,
    get_current_user_optional,
    get_user_agent_hash,
    hash_identifier,
)
from app.models.models import (
    Conversation,
    DiagnosticRule,
    Feedback,
    GeneratedDocument,
    Message,
    ProblemType,
    Scheme,
    SchemeVersion,
    State,
    Template,
    TemplateVersion,
    User,
)
from app.schemas.schemas import (
    AIChatRequest,
    AIClassifyRequest,
    AIDiagnoseRequest,
    AIDraftRequest,
    AIEligibilityRequest,
    AIExplainRequest,
    AIFeedbackRequest,
)

router = APIRouter(prefix="/ai", tags=["AI Assistant"])
settings = get_settings()
_AI_CONCURRENCY_GUARD = threading.BoundedSemaphore(32)


@router.post(
    "/chat",
    dependencies=[Depends(enforce_rate_limit("ai_chat", settings.rate_limit_ai_per_minute))],
)
def ai_chat(
    payload: AIChatRequest,
    request: Request,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    ip_hash = get_client_ip_hash(request)
    anon_binding = hash_identifier(f"{ip_hash}:{get_user_agent_hash(request)}")
    conv = None
    if payload.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        if conv.user_id is not None:
            if user is None or conv.user_id != user.id:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        elif conv.session_token_hash != anon_binding:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    if not conv:
        st_id = None
        if payload.state_code:
            st = db.query(State).filter(State.code == payload.state_code.upper()).first()
            if st:
                st_id = st.id
        conv = Conversation(
            user_id=user.id if user else None,
            session_token_hash=anon_binding,
            language=payload.language or detect_language(payload.query),
            state_id=st_id,
            title=payload.query.strip()[:80],
        )
        db.add(conv)
        db.flush()

    anon_used = 0
    if user is None:
        anon_used = (
            db.query(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .filter(
                Conversation.user_id.is_(None),
                Conversation.session_token_hash == anon_binding,
                Message.sender == "citizen",
            )
            .count()
        )
        if anon_used >= settings.anon_ai_free_limit:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=(
                    f"You have used all {settings.anon_ai_free_limit} free preview questions. "
                    "Sign in or create a free JanAdhikar account to continue with unlimited AI Citizen Assistance."
                ),
                headers={"X-Auth-Required": "true"},
            )

    if not _AI_CONCURRENCY_GUARD.acquire(blocking=False):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI Citizen Assistant is experiencing high traffic. Please retry in a few seconds.",
            headers={"Retry-After": "5"},
        )
    try:
        rag = run_rag_pipeline(
            db=db,
            query=payload.query,
            preferred_language=payload.language,
            state_code=payload.state_code,
        )
    finally:
        _AI_CONCURRENCY_GUARD.release()

    if not rag.safety_blocked:
        db.add(
            Message(
                conversation_id=conv.id,
                sender="citizen",
                content=payload.query.strip(),
                detected_intent=rag.intent,
                detected_category=rag.problem_slug,
            )
        )

    assistant_msg = Message(
        conversation_id=conv.id,
        sender="assistant",
        content=rag.answer,
        detected_intent=rag.intent,
        detected_category=rag.problem_slug,
        citations_json=rag.citations,
        confidence_score=rag.confidence_score,
        abstained=rag.abstained,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    free_limit = settings.anon_ai_free_limit if user is None else None
    free_remaining = (
        max(0, settings.anon_ai_free_limit - (anon_used + (0 if rag.safety_blocked else 1)))
        if user is None
        else None
    )

    return {
        "conversation_id": str(conv.id),
        "message_id": str(assistant_msg.id),
        "language": rag.language,
        "intent": rag.intent,
        "problem_slug": rag.problem_slug,
        "jurisdiction": rag.jurisdiction,
        "answer": rag.answer,
        "follow_up_questions": rag.follow_up_questions,
        "possible_causes": rag.possible_causes,
        "next_steps": rag.next_steps,
        "required_documents": rag.required_documents,
        "citations": rag.citations,
        "suggested_template_slug": rag.suggested_template_slug,
        "confidence_score": rag.confidence_score,
        "abstained": rag.abstained,
        "safety_blocked": rag.safety_blocked,
        "disclaimer": rag.disclaimer,
        "free_preview_limit": free_limit,
        "free_preview_remaining": free_remaining,
    }


@router.post("/classify", dependencies=[Depends(enforce_rate_limit("ai_classify", settings.rate_limit_ai_per_minute))])
def ai_classify(payload: AIClassifyRequest, db: Session = Depends(get_db)):
    lang = detect_language(payload.query, payload.language)
    intent = classify_intent(payload.query)
    problem_slug = classify_problem(payload.query)
    jurisdiction, _ = detect_jurisdiction(db, payload.query, payload.state_code)
    return {
        "language": lang,
        "intent": intent,
        "problem_slug": problem_slug,
        "jurisdiction": jurisdiction,
    }


@router.post("/diagnose", dependencies=[Depends(enforce_rate_limit("ai_diagnose", settings.rate_limit_ai_per_minute))])
def ai_diagnose(payload: AIDiagnoseRequest, db: Session = Depends(get_db)):
    pt = db.query(ProblemType).filter(ProblemType.slug == payload.problem_slug).first()
    if not pt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem category not found.")

    rules = (
        db.query(DiagnosticRule)
        .filter(DiagnosticRule.problem_type_id == pt.id)
        .order_by(DiagnosticRule.step_order.asc())
        .all()
    )

    findings = []
    requires_office_visit = False
    primary_classification = "govt_delay"

    for rule in rules:
        chosen = payload.answers.get(rule.question_key)
        if not chosen:
            continue
        for opt in rule.options_json:
            if opt.get("value") == chosen:
                cls = opt.get("classification", "govt_delay")
                if cls != "proceed":
                    primary_classification = cls
                if opt.get("requires_office_visit"):
                    requires_office_visit = True
                findings.append(
                    {
                        "question_key": rule.question_key,
                        "classification": cls,
                        "requires_office_visit": bool(opt.get("requires_office_visit", False)),
                        "guidance": opt.get("guidance_hi" if payload.language == "hi" else "guidance_en", ""),
                    }
                )

    return {
        "problem_slug": pt.slug,
        "title": pt.title_hi if payload.language == "hi" else pt.title_en,
        "primary_classification": primary_classification,
        "requires_office_visit": requires_office_visit,
        "findings": findings,
        "office_visit_advisory": (
            "No physical government office visit is recommended at this stage based on your inputs."
            if not requires_office_visit
            else "Targeted branch or office submission is recommended with the listed documents."
        ),
        "verified_at": "2026-11-28",
    }


@router.post("/eligibility-check", dependencies=[Depends(enforce_rate_limit("ai_eligibility", settings.rate_limit_ai_per_minute))])
def ai_eligibility_check(payload: AIEligibilityRequest, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(payload.scheme_id)
        scheme = db.query(Scheme).filter(Scheme.id == uid).first()
    except ValueError:
        scheme = db.query(Scheme).filter(Scheme.slug == payload.scheme_id).first()

    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    version = (
        db.query(SchemeVersion)
        .filter(SchemeVersion.scheme_id == scheme.id, SchemeVersion.status == "published")
        .first()
    )

    rule_results = []
    eligible_count = 0
    uncertain_count = 0
    ineligible_count = 0

    for rule in scheme.eligibility_rules:
        val = payload.applicant_profile.get(rule.rule_key)
        if val is None or val == "":
            status_str = "uncertain"
            uncertain_count += 1
        elif rule.operator == "bool":
            expected = rule.rule_value.get("expected", True)
            if bool(val) == bool(expected):
                status_str = "met"
                eligible_count += 1
            else:
                status_str = "not_met"
                ineligible_count += 1
        elif rule.operator == "gte":
            min_v = rule.rule_value.get("min", 0)
            try:
                if float(val) >= float(min_v):
                    status_str = "met"
                    eligible_count += 1
                else:
                    status_str = "not_met"
                    ineligible_count += 1
            except (TypeError, ValueError):
                status_str = "uncertain"
                uncertain_count += 1
        elif rule.operator == "lte":
            max_v = rule.rule_value.get("max", 0)
            try:
                if float(val) <= float(max_v):
                    status_str = "met"
                    eligible_count += 1
                else:
                    status_str = "not_met"
                    ineligible_count += 1
            except (TypeError, ValueError):
                status_str = "uncertain"
                uncertain_count += 1
        elif rule.operator == "eq":
            expected = rule.rule_value.get("state") or rule.rule_value.get("expected")
            if str(val).upper() == str(expected).upper():
                status_str = "met"
                eligible_count += 1
            else:
                status_str = "not_met"
                ineligible_count += 1
        else:
            status_str = "uncertain"
            uncertain_count += 1

        rule_results.append(
            {
                "rule_key": rule.rule_key,
                "label": rule.rule_label_hi if payload.language == "hi" else rule.rule_label_en,
                "status": status_str,
                "is_mandatory": rule.is_mandatory,
            }
        )

    if ineligible_count > 0:
        overall = "likely_ineligible"
    elif uncertain_count > 0:
        overall = "needs_verification"
    else:
        overall = "likely_eligible"

    return {
        "scheme_slug": scheme.slug,
        "scheme_title": (version.title_hi if payload.language == "hi" else version.title_en) if version else scheme.slug,
        "overall_assessment": overall,
        "rule_results": rule_results,
        "official_source_url": scheme.official_application_url,
        "last_verified_at": scheme.last_verified_at.isoformat(),
        "disclaimer": "Preliminary guidance only. Final eligibility is determined solely by the official sanctioning department.",
    }


@router.post("/explain", dependencies=[Depends(enforce_rate_limit("ai_explain", settings.rate_limit_ai_per_minute))])
def ai_explain(payload: AIExplainRequest, db: Session = Depends(get_db)):
    rag = run_rag_pipeline(
        db=db,
        query=payload.topic,
        preferred_language=payload.language,
        state_code=payload.state_code,
    )
    return {
        "topic": payload.topic,
        "language": rag.language,
        "explanation": rag.answer,
        "citations": rag.citations,
        "abstained": rag.abstained,
        "disclaimer": rag.disclaimer,
    }


@router.post("/draft", dependencies=[Depends(enforce_rate_limit("ai_draft", settings.rate_limit_ai_per_minute))])
def ai_draft(
    payload: AIDraftRequest,
    request: Request,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    for k, v in payload.fields.items():
        has_sens, msg = check_sensitive_data(str(v))
        if has_sens:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Blocked sensitive field '{k}': {msg}",
            )

    anon_binding = hash_identifier(f"{get_client_ip_hash(request)}:{get_user_agent_hash(request)}")
    if user is None:
        drafts_used = get_quota_count("anon_ai_draft", anon_binding)
        if drafts_used >= settings.anon_draft_free_limit:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=(
                    f"Free preview allows {settings.anon_draft_free_limit} sample document draft. "
                    "Sign in or create a free JanAdhikar account to generate unlimited formal letters."
                ),
                headers={"X-Auth-Required": "true"},
            )

    tpl = db.query(Template).filter(Template.slug == payload.template_slug, Template.is_active == True).first()  # noqa: E712
    if not tpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document template not found.")

    ver = (
        db.query(TemplateVersion)
        .filter(TemplateVersion.template_id == tpl.id, TemplateVersion.status == "published")
        .order_by(TemplateVersion.version_number.desc())
        .first()
    )
    if not ver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No published template version found.")

    raw_body = ver.body_hi if payload.language == "hi" else ver.body_en
    title = ver.title_hi if payload.language == "hi" else ver.title_en
    today_str = datetime.now(timezone.utc).strftime("%d-%m-%Y")

    render_map = {**payload.fields, "date": payload.fields.get("date") or today_str}
    optional_keys = {
        str(f.get("key", "")).strip()
        for f in (ver.fields_schema_json or [])
        if isinstance(f, dict) and not f.get("required", True)
    }

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1).strip()
        val = str(render_map.get(key) or "").strip()
        if val:
            return val
        return "" if key in optional_keys else f"[{key}]"

    rendered = re.sub(r"\{\{([a-zA-Z0-9_]+)\}\}", _replace, raw_body)
    rendered = re.sub(r"(?m)^(?:Additional Notes|Details|अतिरिक्त विवरण|विवरण):\s*$\n?", "", rendered)
    rendered = re.sub(r"[ \t]+\n", "\n", rendered)
    rendered = re.sub(r"\n{3,}", "\n\n", rendered).strip()

    free_limit = settings.anon_draft_free_limit if user is None else None
    free_remaining = None
    if user:
        db.add(
            GeneratedDocument(
                user_id=user.id,
                template_id=tpl.id,
                language=payload.language,
                rendered_title=title,
                rendered_content=rendered,
                metadata_json={"template_slug": tpl.slug},
            )
        )
        db.commit()
    else:
        drafts_now = increment_quota_count("anon_ai_draft", anon_binding)
        free_remaining = max(0, settings.anon_draft_free_limit - drafts_now)

    return {
        "template_slug": tpl.slug,
        "title": title,
        "language": payload.language,
        "rendered_content": rendered,
        "required_documents": ver.required_docs_json,
        "disclaimer": (
            "यह प्रारूप जनअधिकार द्वारा तैयार किया गया है। यह कोई आधिकारिक सरकारी प्रपत्र नहीं है; कृपया जमा करने से पहले सभी विवरण जांच लें।"
            if payload.language == "hi"
            else "Prepared using JanAdhikar Document Generator. This is a citizen draft, not an official government form; verify all details before submission."
        ),
        "free_preview_limit": free_limit,
        "free_preview_remaining": free_remaining,
    }


@router.post(
    "/feedback",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit("ai_feedback", 20))],
)
def ai_feedback(
    payload: AIFeedbackRequest,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    fb = Feedback(
        message_id=payload.message_id,
        user_id=user.id if user else None,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    db.add(fb)
    db.commit()
    return {"status": "recorded", "id": str(fb.id)}
