"""Pydantic v2 request and response schemas for JanAdhikar API v1."""

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    preferred_language: str = Field(default="en", pattern="^(en|hi)$")
    state_code: Optional[str] = Field(default=None, max_length=10)
    dpdp_consent: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class PreferenceUpdateRequest(BaseModel):
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|hi)$")
    state_code: Optional[str] = Field(default=None, max_length=10)
    high_contrast: Optional[bool] = None
    low_bandwidth_mode: Optional[bool] = None


class AIChatRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    conversation_id: Optional[uuid.UUID] = None
    language: Optional[str] = Field(default=None, pattern="^(en|hi)$")
    state_code: Optional[str] = Field(default=None, max_length=10)


class AIClassifyRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    language: Optional[str] = None
    state_code: Optional[str] = None


class AIDiagnoseRequest(BaseModel):
    problem_slug: str
    answers: Dict[str, str] = Field(default_factory=dict)
    language: str = Field(default="en", pattern="^(en|hi)$")
    state_code: Optional[str] = None


class AIEligibilityRequest(BaseModel):
    scheme_id: str  # UUID or slug
    applicant_profile: Dict[str, Any] = Field(default_factory=dict)
    language: str = Field(default="en", pattern="^(en|hi)$")


class AIExplainRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=500)
    language: str = Field(default="en", pattern="^(en|hi)$")
    state_code: Optional[str] = None


class AIDraftRequest(BaseModel):
    template_slug: str
    language: str = Field(default="en", pattern="^(en|hi)$")
    fields: Dict[str, str] = Field(default_factory=dict)


class AIFeedbackRequest(BaseModel):
    message_id: Optional[uuid.UUID] = None
    rating: str = Field(pattern="^(helpful|not_helpful)$")
    comment: str = Field(default="", max_length=1000)


class CaseCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=220)
    summary: str = Field(default="", max_length=2000)
    problem_slug: Optional[str] = None
    scheme_slug: Optional[str] = None
    state_code: Optional[str] = None
    priority: str = Field(default="normal", pattern="^(low|normal|high)$")


class CaseUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=220)
    summary: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[str] = Field(default=None, pattern="^(open|in_progress|waiting_govt|resolved|closed)$")
    priority: Optional[str] = Field(default=None, pattern="^(low|normal|high)$")


class CaseEventCreateRequest(BaseModel):
    event_type: str = Field(min_length=2, max_length=48)
    description: str = Field(min_length=2, max_length=1000)


class KnowledgeCreateRequest(BaseModel):
    slug: str = Field(min_length=3, max_length=140)
    title_en: str = Field(min_length=3, max_length=255)
    title_hi: str = Field(min_length=3, max_length=255)
    body_en: str = Field(min_length=20)
    body_hi: str = Field(min_length=10)
    category_slug: str
    source_domain: str = "india.gov.in"
    evidence_url: str = Field(min_length=8, max_length=500)
    jurisdiction_level: str = Field(default="national", pattern="^(national|state)$")
    state_code: Optional[str] = None


class KnowledgeUpdateRequest(BaseModel):
    title_en: Optional[str] = None
    title_hi: Optional[str] = None
    body_en: Optional[str] = None
    body_hi: Optional[str] = None
    evidence_url: Optional[str] = None


class ReviewActionRequest(BaseModel):
    notes: str = Field(default="", max_length=1000)


class ContentReportCreateRequest(BaseModel):
    entity_type: str = Field(min_length=2, max_length=40)
    entity_id: str = Field(min_length=1, max_length=120)
    reporter_email: Optional[EmailStr] = None
    reason: str = Field(min_length=3, max_length=120)
    details: str = Field(min_length=5, max_length=2000)


class ContentReportResolveRequest(BaseModel):
    status: str = Field(pattern="^(open|investigating|resolved|dismissed)$")


class RoleUpdateRequest(BaseModel):
    role: str


class ContactRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=10, max_length=3000)


class GenericMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    message: str
    timestamp: datetime
