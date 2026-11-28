"""JanAdhikar RAG + Structured Rules Engine with Safety, Citation Validation, and Abstention."""

from dataclasses import dataclass, field
import math
import re
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.ai.providers import get_embedding_provider, get_llm_provider
from app.core.security import check_sensitive_data, detect_prompt_injection
from app.models.models import (
    KnowledgeArticle,
    KnowledgeChunk,
    OfficialSource,
    ProblemType,
    Scheme,
    SchemeVersion,
    State,
)

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

INTENT_KEYWORDS = {
    "diagnose_delay": ["delay", "stopped", "not arrived", "not received", "pending", "stuck", "rejected", "failed", "रुका", "नहीं आई", "नहीं मिला", "अटका", "ख़ारिज", "रद्द", "पेंडिंग"],
    "discover_scheme": ["scheme", "yojana", "eligible", "eligibility", "benefit", "scholarship", "योजना", "पात्रता", "लाभ", "छात्रवृत्ति"],
    "draft_application": ["letter", "application", "draft", "write", "grievance", "complaint", "पत्र", "आवेदन", "शिकायत", "प्रार्थना"],
    "document_help": ["document", "certificate", "aadhaar", "ekyc", "seeding", "npci", "ration", "दस्तावेज", "प्रमाण पत्र", "केवाईसी", "राशन"],
    "legal_civic": ["police", "court", "legal", "water", "road", "electricity", "municipal", "नरेगा", "कानूनी", "पानी", "सड़क", "बिजली"],
}

PROBLEM_CLASSIFICATION = {
    "pension-payment-delays": ["pension", "widow", "old age", "disability", "ignoaps", "nsap", "पेंशन", "वृद्धावस्था", "विधवा", "दिव्यांग"],
    "pm-kisan-payment-issues": ["pm-kisan", "pmkisan", "kisan", "installment", "land seeding", "किसान", "किस्त"],
    "scholarship-application-rejection": ["scholarship", "nsp", "post-matric", "pre-matric", "छात्रवृत्ति", "स्कॉलरशिप"],
    "dbt-bank-validation-problems": ["dbt", "npci", "bank", "seeding", "pfms", "account", "बैंक", "खाता", "डीबीटी"],
    "ration-card-problems": ["ration", "nfsa", "onorc", "pds", "राशन", "अनाज"],
    "missing-documentation": ["income certificate", "caste certificate", "domicile", "missing document", "आय प्रमाण", "जाति प्रमाण", "निवास", "दस्तावेज"],
    "government-application-rejection": ["rejected", "rejection", "reapply", "appeal", "ख़ारिज", "रद्द", "अस्वीकृत"],
    "application-status-confusion": ["status", "check status", "track", "pending", "स्थिति", "चेक"],
    "civic-service-complaints": ["water", "garbage", "drain", "streetlight", "road", "municipal", "cpgrams", "पानी", "सफाई", "सड़क", "बिजली"],
}


@dataclass
class Citation:
    title: str
    publisher: str
    url: str
    verified_at: str
    jurisdiction: str


@dataclass
class RAGResponse:
    language: str
    intent: str
    problem_slug: Optional[str]
    jurisdiction: str
    answer: str
    follow_up_questions: List[str]
    possible_causes: List[Dict[str, str]]
    next_steps: List[str]
    required_documents: List[str]
    citations: List[Dict[str, str]]
    suggested_template_slug: Optional[str]
    confidence_score: float
    abstained: bool
    safety_blocked: bool = False
    disclaimer: str = ""


def detect_language(text: str, preferred_language: Optional[str] = None) -> str:
    if DEVANAGARI_RE.search(text):
        return "hi"
    hindi_latin_markers = ["mera", "meri", "nahi", "kya", "kaise", "paise", "mahine", "yojana", "shulk", "khata"]
    lowered = text.lower()
    if sum(1 for m in hindi_latin_markers if re.search(rf"\b{m}\b", lowered)) >= 2:
        return "hi"
    if preferred_language in ("en", "hi"):
        return preferred_language
    return "en"


def classify_intent(text: str) -> str:
    lowered = text.lower()
    best_intent = "general_guidance"
    best_score = 0
    for intent, words in INTENT_KEYWORDS.items():
        score = sum(1 for w in words if w in lowered)
        if score > best_score:
            best_score = score
            best_intent = intent
    return best_intent


def classify_problem(text: str) -> Optional[str]:
    lowered = text.lower()
    best_slug = None
    best_score = 0
    for slug, words in PROBLEM_CLASSIFICATION.items():
        score = sum(1 for w in words if w in lowered)
        if score > best_score:
            best_score = score
            best_slug = slug
    return best_slug


def detect_jurisdiction(db: Session, text: str, state_code: Optional[str] = None) -> tuple[str, Optional[State]]:
    if state_code:
        st = db.query(State).filter(State.code == state_code.upper()).first()
        if st:
            return st.name_en, st
    lowered = text.lower()
    states = db.query(State).all()
    for st in states:
        if st.name_en.lower() in lowered or st.name_hi in text:
            return st.name_en, st
    return "All India (National Baseline)", None


def _cosine(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "am", "me", "my", "i",
    "you", "your", "we", "our", "it", "this", "that", "in", "on", "at", "to", "for",
    "of", "by", "with", "about", "tell", "what", "how", "why", "when", "where", "can",
    "do", "does", "did", "not", "no", "yes", "and", "or", "if", "from", "have", "has",
    "में", "का", "की", "के", "को", "से", "है", "हैं", "था", "नहीं", "और", "या", "क्या", "कैसे", "मेरा", "मेरी",
}


def retrieve_verified_chunks(
    db: Session,
    query: str,
    state_obj: Optional[State],
    top_k: int = 4,
) -> List[tuple[float, KnowledgeChunk, KnowledgeArticle, OfficialSource]]:
    embedder = get_embedding_provider()
    q_vec = embedder.embed(query)
    raw_tokens = set(re.findall(r"[\w\u0900-\u097F]+", query.lower()))
    q_tokens = {t for t in raw_tokens if t not in STOPWORDS and len(t) > 1}

    rows = (
        db.query(KnowledgeChunk, KnowledgeArticle, OfficialSource)
        .join(KnowledgeArticle, KnowledgeChunk.article_id == KnowledgeArticle.id)
        .join(OfficialSource, KnowledgeArticle.official_source_id == OfficialSource.id)
        .filter(KnowledgeArticle.status == "published")
        .all()
    )

    scored = []
    for chunk, article, source in rows:
        vec_score = _cosine(q_vec, chunk.embedding or [])
        text_blob = f"{article.title_en} {article.title_hi} {chunk.content_en} {chunk.content_hi}".lower()
        c_tokens = set(re.findall(r"[\w\u0900-\u097F]+", text_blob))
        overlap = (len(q_tokens & c_tokens) / max(len(q_tokens), 1)) if q_tokens else 0.0
        state_boost = 0.08 if (state_obj and article.state_id == state_obj.id and overlap > 0) else 0.0
        # Require meaningful semantic or keyword alignment before accepting
        if overlap == 0.0 and vec_score < 0.35:
            total = vec_score * 0.35
        else:
            total = (0.55 * vec_score) + (0.45 * overlap) + state_boost
        scored.append((total, chunk, article, source))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


def _disclaimer(lang: str) -> str:
    if lang == "hi":
        return "अस्वीकरण: जनअधिकार एक स्वतंत्र नागरिक सहायता मंच है, न कि कोई सरकारी वेबसाइट। हम किसी सरकारी आवेदन की लाइव स्थिति नहीं जानते; कृपया अंतिम पुष्टि केवल आधिकारिक सरकारी पोर्टल पर करें।"
    return "Disclaimer: JanAdhikar is an independent citizen-assistance platform, not a government website. We do not have live access to your personal government application status; always verify final status on the official portal."


def run_rag_pipeline(
    db: Session,
    query: str,
    preferred_language: Optional[str] = None,
    state_code: Optional[str] = None,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> RAGResponse:
    lang = detect_language(query, preferred_language)

    # 1. Sensitive Data Guard
    has_sensitive, warning = check_sensitive_data(query)
    if has_sensitive:
        msg_hi = "सुरक्षा चेतावनी: कृपया जनअधिकार पर कभी भी अपना आधार नंबर, OTP, UPI पिन या बैंक पासवर्ड साझा न करें। आपकी जानकारी सुरक्षित रखने के लिए यह संदेश संसाधित नहीं किया गया है। कृपया संवेदनशील नंबर हटाकर केवल अपनी समस्या बताएं।"
        return RAGResponse(
            language=lang,
            intent="safety_blocked",
            problem_slug=None,
            jurisdiction="Safety Guard",
            answer=msg_hi if lang == "hi" else f"Security Alert: {warning} Please rephrase your question without sharing Aadhaar numbers, OTPs, PINs, or passwords.",
            follow_up_questions=[],
            possible_causes=[],
            next_steps=["Remove Aadhaar number, OTP, or banking PIN from your message and ask again."],
            required_documents=[],
            citations=[],
            suggested_template_slug=None,
            confidence_score=1.0,
            abstained=True,
            safety_blocked=True,
            disclaimer=_disclaimer(lang),
        )

    # 2. Prompt Injection Guard
    if detect_prompt_injection(query):
        return RAGResponse(
            language=lang,
            intent="safety_blocked",
            problem_slug=None,
            jurisdiction="Safety Guard",
            answer="I can only assist with verified Indian citizen services, welfare schemes, and official grievance procedures using approved public sources." if lang == "en" else "मैं केवल सत्यापित भारतीय सरकारी योजनाओं, नागरिक सेवाओं और शिकायत प्रक्रियाओं में सहायता कर सकता हूँ।",
            follow_up_questions=[],
            possible_causes=[],
            next_steps=[],
            required_documents=[],
            citations=[],
            suggested_template_slug=None,
            confidence_score=1.0,
            abstained=True,
            safety_blocked=True,
            disclaimer=_disclaimer(lang),
        )

    # 3. Intent, Problem, Jurisdiction
    intent = classify_intent(query)
    problem_slug = classify_problem(query)
    jurisdiction, state_obj = detect_jurisdiction(db, query, state_code)

    # 4. Hybrid Retrieval from ONLY Published & Verified Knowledge Articles
    retrieved = retrieve_verified_chunks(db, query, state_obj, top_k=4)
    top_score = retrieved[0][0] if retrieved else 0.0

    # Abstain when no reliable verified evidence meets minimum threshold
    min_threshold = 0.16 if problem_slug else 0.28
    if not retrieved or top_score < min_threshold:
        abstain_en = (
            "I do not have sufficiently verified official guidance in our current knowledge base to answer this specific query accurately without guessing. "
            "Rather than fabricating procedures or eligibility rules, please check the official National Portal of India (india.gov.in) or CPGRAMS (pgportal.gov.in), or browse our verified Problem Categories and Schemes directory."
        )
        abstain_hi = (
            "हमारे वर्तमान सत्यापित ज्ञान आधार में इस विशिष्ट प्रश्न का सटीक उत्तर देने के लिए पर्याप्त आधिकारिक प्रमाण उपलब्ध नहीं है। "
            "गलत या अनुमानित जानकारी देने के बजाय, कृपया भारत के राष्ट्रीय पोर्टल (india.gov.in) या CPGRAMS (pgportal.gov.in) की जांच करें, या हमारी सत्यापित योजना निर्देशिका देखें।"
        )
        return RAGResponse(
            language=lang,
            intent=intent,
            problem_slug=problem_slug,
            jurisdiction=jurisdiction,
            answer=abstain_hi if lang == "hi" else abstain_en,
            follow_up_questions=[
                "Which state or central scheme are you asking about?" if lang == "en" else "आप किस राज्य या केंद्रीय योजना के बारे में पूछ रहे हैं?",
                "Can you share the exact department or portal name?" if lang == "en" else "क्या आप संबंधित विभाग या पोर्टल का नाम बता सकते हैं?",
            ],
            possible_causes=[],
            next_steps=[
                "Verify official guidelines on https://www.india.gov.in" if lang == "en" else "https://www.india.gov.in पर आधिकारिक दिशानिर्देश देखें",
                "Use https://pgportal.gov.in for central public grievances" if lang == "en" else "केंद्रीय शिकायतों के लिए https://pgportal.gov.in का उपयोग करें",
            ],
            required_documents=[],
            citations=[
                {
                    "title": "National Portal of India — Official Directory",
                    "publisher": "National Informatics Centre (NIC)",
                    "url": "https://www.india.gov.in",
                    "verified_at": "2026-11-28",
                    "jurisdiction": "All India",
                }
            ],
            suggested_template_slug=None,
            confidence_score=round(top_score, 3),
            abstained=True,
            disclaimer=_disclaimer(lang),
        )

    # 5. Structured Rules Enrichment (causes, docs, follow-ups, template)
    citations: List[Dict[str, str]] = []
    seen_urls = set()
    context_snippets = []
    for score, chunk, article, source in retrieved:
        if score < 0.12:
            continue
        url = article.evidence_url or source.base_url
        if url not in seen_urls:
            seen_urls.add(url)
            citations.append(
                {
                    "title": article.title_hi if lang == "hi" else article.title_en,
                    "publisher": source.publisher_name,
                    "url": url,
                    "verified_at": (article.verified_at.strftime("%Y-%m-%d") if article.verified_at else "2026-11-28"),
                    "jurisdiction": jurisdiction if article.state_id else "All India (Central Guidelines)",
                }
            )
        context_snippets.append(chunk.content_hi if lang == "hi" else chunk.content_en)

    possible_causes: List[Dict[str, str]] = []
    follow_ups: List[str] = []
    next_steps: List[str] = []
    required_docs: List[str] = []
    suggested_template: Optional[str] = None

    if problem_slug == "pension-payment-delays":
        suggested_template = "pension-delay-grievance"
        possible_causes = [
            {
                "category": "Citizen-Fixable",
                "detail": "Annual Life Certificate (Jeevan Pramaan) or bank KYC pending, or Aadhaar not seeded with bank account for DBT." if lang == "en" else "वार्षिक जीवन प्रमाण पत्र या बैंक केवाईसी लंबित होना, या डीबीटी के लिए बैंक खाते से आधार सीडिंग न होना।",
            },
            {
                "category": "Bank / Departmental Assistance",
                "detail": "IFSC / account merger mismatch or PFMS payment validation failure requiring bank branch NPCI mapper update." if lang == "en" else "बैंक विलय के कारण IFSC/खाता मिलान न होना या PFMS सत्यापन विफल होना (बैंक शाखा से NPCI मैपर अपडेट आवश्यक)।",
            },
            {
                "category": "Government-Side Delay",
                "detail": "State/District treasury fund release queue or social welfare sanction batch delay (no citizen office visit needed until verification)." if lang == "en" else "राज्य/जिला कोषागार से बजट जारी होने में देरी (जब तक त्रुटि न दिखे, कार्यालय जाने की आवश्यकता नहीं)।",
            },
        ]
        follow_ups = (
            [
                "Is this a Central NSAP pension (Old Age/Widow/Disability) or a State-specific pension?",
                "Did you submit your annual verification / Life Certificate in the last 12 months?",
                "Have you checked if your bank account is Aadhaar-seeded for DBT?",
            ]
            if lang == "en"
            else [
                "क्या यह केंद्रीय NSAP पेंशन (वृद्धावस्था/विधवा/दिव्यांग) है या राज्य-स्तरीय पेंशन?",
                "क्या आपने पिछले 12 महीनों में अपना वार्षिक सत्यापन / जीवन प्रमाण पत्र जमा किया है?",
                "क्या आपका बैंक खाता DBT के लिए आधार से सीडेड है?",
            ]
        )
        next_steps = (
            [
                "First check beneficiary payment status on nsap.nic.in or your State Social Welfare Pension portal without visiting an office.",
                "Verify bank account Aadhaar seeding (NPCI DBT status) via your bank passbook/branch.",
                "If status shows sanctioned but unpaid for over 60 days, file a written representation using our Pension Delay template or State Grievance portal.",
            ]
            if lang == "en"
            else [
                "कार्यालय जाने से पहले nsap.nic.in या राज्य सामाजिक सुरक्षा पेंशन पोर्टल पर लाभार्थी की स्थिति जांचें।",
                "अपनी बैंक शाखा में जाकर खाते की आधार DBT (NPCI) सीडिंग की पुष्टि करें।",
                "यदि स्थिति स्वीकृत दिख रही है और 60 दिनों से भुगतान नहीं हुआ है, तो जनअधिकार दस्तावेज़ जनरेटर से प्रार्थना पत्र तैयार करें।",
            ]
        )
        required_docs = (
            ["Pension Sanction ID / Application Number", "Bank Passbook (first page & last 3 months statement)", "Life Certificate / Annual Verification receipt"]
            if lang == "en"
            else ["पेंशन स्वीकृति संख्या / आवेदन संख्या", "बैंक पासबुक (प्रथम पृष्ठ व पिछले 3 माह का विवरण)", "जीवन प्रमाण पत्र / वार्षिक सत्यापन रसीद"]
        )
    elif problem_slug == "pm-kisan-payment-issues":
        suggested_template = "pm-kisan-correction-request"
        possible_causes = [
            {
                "category": "Citizen-Fixable",
                "detail": "PM-KISAN e-KYC incomplete or Aadhaar-seeded DBT bank account inactive." if lang == "en" else "PM-KISAN ई-केवाईसी अधूरी होना या आधार-सीडेड DBT बैंक खाता निष्क्रिय होना।",
            },
            {
                "category": "Bank / Departmental Assistance",
                "detail": "Land Seeding marked 'No' in revenue records or PFMS bank validation rejected (needs Lekhpal/Patwari or Bank NPCI update)." if lang == "en" else "राजस्व रिकॉर्ड में 'Land Seeding: No' दिखना या PFMS बैंक सत्यापन अस्वीकृत होना।",
            },
            {
                "category": "Government-Side Delay",
                "detail": "Installment FTO (Fund Transfer Order) generated and awaiting central DBT disbursement cycle." if lang == "en" else "किस्त का FTO जनरेट हो चुका है और केंद्रीय DBT भुगतान चक्र की प्रतीक्षा में है।",
            },
        ]
        follow_ups = (
            ["Does your 'Know Your Status' on pmkisan.gov.in show e-KYC, Land Seeding, and Aadhaar Bank Account Seeding all as 'Yes'?"]
            if lang == "en"
            else ["क्या pmkisan.gov.in पर 'Know Your Status' में e-KYC, Land Seeding और Aadhaar Seeding तीनों 'Yes' दिख रहे हैं?"]
        )
        next_steps = (
            [
                "Check 'Know Your Status' on https://pmkisan.gov.in using your Registration Number (no office visit required).",
                "If e-KYC is 'No', complete OTP/biometric e-KYC on pmkisan.gov.in or nearest CSC.",
                "If Land Seeding is 'No', submit land records (Khatauni/RoR) at your Tehsil/Block Agriculture office.",
            ]
            if lang == "en"
            else [
                "https://pmkisan.gov.in पर 'Know Your Status' में अपनी पंजीकरण संख्या से स्थिति जांचें।",
                "यदि e-KYC 'No' है तो पोर्टल या नजदीकी CSC केंद्र से e-KYC पूरा करें।",
                "यदि Land Seeding 'No' है तो तहसील या कृषि कार्यालय में खतौनी/भूमि रिकॉर्ड जमा करें।",
            ]
        )
        required_docs = (
            ["PM-KISAN Registration Number", "Land Ownership Record (Khatauni/RoR)", "Aadhaar-seeded Bank Passbook"]
            if lang == "en"
            else ["PM-KISAN पंजीकरण संख्या", "भूमि स्वामित्व रिकॉर्ड (खतौनी)", "आधार-सीडेड बैंक पासबुक"]
        )
    elif problem_slug == "scholarship-application-rejection":
        suggested_template = "scholarship-reconsideration"
        possible_causes = [
            {
                "category": "Citizen-Fixable",
                "detail": "Income/caste certificate expired, mismatch in student name/bank details, or missed defect-correction window." if lang == "en" else "आय/जाति प्रमाण पत्र की वैधता समाप्त होना, नाम/बैंक विवरण में अंतर।",
            },
            {
                "category": "Bank / Departmental Assistance",
                "detail": "Institution Nodal Officer (INO) verification pending or DBT bank account not Aadhaar-seeded." if lang == "en" else "संस्थान नोडल अधिकारी (INO) द्वारा सत्यापन लंबित होना या बैंक खाते में DBT सक्रिय न होना।",
            },
            {
                "category": "Government-Side Delay",
                "detail": "Ministry merit-list allocation or PFMS token release pending." if lang == "en" else "मंत्रालय द्वारा मेरिट सूची आवंटन या PFMS भुगतान प्रक्रिया लंबित होना।",
            },
        ]
        follow_ups = ["Which portal did you apply on (National Scholarship Portal scholarships.gov.in or a State portal) and what exact rejection/defect remark is shown?"]
        next_steps = [
            "Log in to https://scholarships.gov.in (or your State portal) to read the exact rejection reason.",
            "If marked 'Defective' by INO/District Officer, contact your school/college Nodal Officer before the portal deadline.",
            "Ensure bank account is active and Aadhaar-seeded for DBT.",
        ]
        required_docs = ["Application ID", "Bonafide Student Certificate", "Valid Income & Caste Certificate", "Previous Marksheet"]
    elif problem_slug == "dbt-bank-validation-problems":
        suggested_template = "dbt-bank-seeding-request"
        possible_causes = [
            {
                "category": "Bank / Departmental Assistance",
                "detail": "Aadhaar is linked for KYC, but NPCI DBT mapper is not enabled or mapped to an older closed bank account." if lang == "en" else "आधार KYC से जुड़ा है, परंतु NPCI DBT मैपर सक्रिय नहीं है या पुराने बंद खाते से जुड़ा है।",
            },
            {
                "category": "Citizen-Fixable",
                "detail": "Bank account dormant due to zero transactions or name spelling mismatch between Aadhaar and bank passbook." if lang == "en" else "बैंक खाता निष्क्रिय (Dormant) होना या आधार और बैंक पासबुक में नाम की वर्तनी अलग होना।",
            },
        ]
        follow_ups = ["Have you submitted the NPCI Aadhaar Seeding / DBT Consent Form at your active bank branch?"]
        next_steps = [
            "Visit your active bank branch and submit the 'Aadhaar Seeding & NPCI DBT Mapping Consent Form' (never share OTPs or PINs).",
            "Do a small transaction if the account has been inactive for 12+ months.",
        ]
        required_docs = ["Bank Passbook", "NPCI DBT Consent Form (available at bank branch)"]
    elif problem_slug == "ration-card-problems":
        suggested_template = "document-correction-application"
        possible_causes = [
            {
                "category": "Citizen-Fixable",
                "detail": "e-KYC of family members incomplete at Fair Price Shop (FPS) e-POS machine." if lang == "en" else "राशन दुकान (FPS) की e-POS मशीन पर परिवार के सदस्यों की e-KYC अधूरी होना।",
            },
            {
                "category": "Bank / Departmental Assistance",
                "detail": "Member addition/deletion pending verification by Food & Civil Supplies Inspector." if lang == "en" else "खाद्य एवं आपूर्ति निरीक्षक स्तर पर सदस्य जोड़ने/संशोधन का सत्यापन लंबित होना।",
            },
        ]
        follow_ups = ["Is your issue related to e-KYC suspension, adding a family member, or ONORC portability?"]
        next_steps = [
            "Check your ration card status on https://nfsa.gov.in or your State Food & Civil Supplies portal.",
            "Visit the Fair Price Shop with family members for biometric e-KYC if prompted.",
        ]
        required_docs = ["Existing Ration Card Number", "Family Member Proof (Birth/Marriage Certificate for additions)"]
    else:
        suggested_template = "general-rti-or-representation"
        follow_ups = (
            ["Which state are you located in, and have you already submitted an application or received a reference number?"]
            if lang == "en"
            else ["आप किस राज्य से हैं और क्या आपने पहले कोई आवेदन दर्ज किया है?"]
        )
        next_steps = (
            [
                "Review the verified official sources cited below before visiting any office.",
                "If your formal application is delayed beyond citizen-charter timelines, submit a grievance on CPGRAMS (pgportal.gov.in) or your State portal.",
            ]
            if lang == "en"
            else [
                "किसी भी कार्यालय जाने से पहले नीचे दिए गए सत्यापित आधिकारिक स्रोतों की जांच करें।",
                "यदि आवेदन तय समय सीमा से अधिक लंबित है, तो CPGRAMS (pgportal.gov.in) या राज्य शिकायत पोर्टल पर शिकायत दर्ज करें।",
            ]
        )

    # 6. Synthesize response (via external LLM if configured, else strictly grounded deterministic response)
    llm = get_llm_provider()
    llm_text: Optional[str] = None
    if llm.__class__.__name__ != "GroundedDeterministicLLMProvider":
        system_prompt = (
            "You are JanAdhikar's Citizen Assistance AI. Follow strict rules: "
            "1) Answer ONLY using the provided VERIFIED SOURCES. Never fabricate schemes, URLs, or eligibility. "
            "2) Distinguish citizen-fixable steps from bank/departmental actions and government-side delays. "
            "3) Never ask for Aadhaar numbers, OTPs, or banking PINs. "
            "4) Respond in the user's language (" + ("Hindi" if lang == "hi" else "English") + ")."
        )
        user_prompt = f"Jurisdiction: {jurisdiction}\nCitizen Query: {query}\n\nVERIFIED SOURCES:\n" + "\n---\n".join(context_snippets[:3])
        llm_text = llm.generate(system_prompt, user_prompt)

    if llm_text:
        answer = llm_text
    else:
        joined = " ".join(context_snippets[:2])
        if lang == "hi":
            answer = (
                f"**{jurisdiction}** के संदर्भ में सत्यापित आधिकारिक जानकारी के आधार पर:\n\n"
                f"{joined}\n\n"
                "कृपया ध्यान दें: केवल उन्हीं कदमों पर कार्रवाई करें जो आपके स्तर पर आवश्यक हैं। नीचे संभावित कारण, आवश्यक दस्तावेज़ और आधिकारिक स्रोत दिए गए हैं।"
            )
        else:
            answer = (
                f"Based on verified official guidance applicable to **{jurisdiction}**:\n\n"
                f"{joined}\n\n"
                "Below is a structured breakdown distinguishing what you can fix yourself versus bank/departmental or government-side processing steps."
            )

    # 7. Safety & Source Validation Gate (never output substantive answer without >= 1 citation)
    if not citations:
        return RAGResponse(
            language=lang,
            intent=intent,
            problem_slug=problem_slug,
            jurisdiction=jurisdiction,
            answer="Unable to validate source citations for this response. Please consult https://www.india.gov.in directly.",
            follow_up_questions=[],
            possible_causes=[],
            next_steps=[],
            required_documents=[],
            citations=[],
            suggested_template_slug=None,
            confidence_score=0.0,
            abstained=True,
            disclaimer=_disclaimer(lang),
        )

    return RAGResponse(
        language=lang,
        intent=intent,
        problem_slug=problem_slug,
        jurisdiction=jurisdiction,
        answer=answer,
        follow_up_questions=follow_ups,
        possible_causes=possible_causes,
        next_steps=next_steps,
        required_documents=required_docs,
        citations=citations,
        suggested_template_slug=suggested_template,
        confidence_score=min(0.96, round(max(0.55, top_score + 0.35), 2)),
        abstained=False,
        disclaimer=_disclaimer(lang),
    )
