"""Pydantic v2 request and response schemas for JanAdhikar API v1."""

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterStartRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    country_code: str = Field(default="+91", min_length=1, max_length=6)
    phone_number: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)
    preferred_language: str = Field(default="en", pattern="^(en|hi)$")
    state_code: Optional[str] = Field(default=None, max_length=10)
    dpdp_consent: bool = True
    captcha_token: Optional[str] = Field(default=None, max_length=2048)
    captcha_answer: Optional[str] = Field(default=None, max_length=32)


class OTPVerifyRequest(BaseModel):
    flow_token: str = Field(min_length=10, max_length=2048)
    challenge_id: uuid.UUID
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    remember_me: bool = False


class OTPResendRequest(BaseModel):
    flow_token: str = Field(min_length=10, max_length=2048)
    purpose: str = Field(min_length=3, max_length=40)


class EmailLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False
    captcha_token: Optional[str] = Field(default=None, max_length=2048)
    captcha_answer: Optional[str] = Field(default=None, max_length=32)


class PhoneLoginRequest(BaseModel):
    country_code: str = Field(default="+91", min_length=1, max_length=6)
    phone_number: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False
    captcha_token: Optional[str] = Field(default=None, max_length=2048)
    captcha_answer: Optional[str] = Field(default=None, max_length=32)


class GoogleIdTokenRequest(BaseModel):
    id_token: str = Field(min_length=20, max_length=8192)
    remember_me: bool = False


class GoogleCallbackRequest(BaseModel):
    code: str = Field(min_length=4, max_length=2048)
    state: str = Field(min_length=10, max_length=2048)
    redirect_uri: Optional[str] = Field(default=None, max_length=500)
    remember_me: bool = False


class GooglePhoneSendRequest(BaseModel):
    flow_token: str = Field(min_length=10, max_length=2048)
    country_code: str = Field(default="+91", min_length=1, max_length=6)
    phone_number: str = Field(min_length=6, max_length=20)


class GoogleLinkPasswordRequest(BaseModel):
    flow_token: str = Field(min_length=10, max_length=2048)
    password: str = Field(min_length=1, max_length=128)


class RecoveryRequest(BaseModel):
    channel: str = Field(pattern="^(email|sms)$")
    email: Optional[EmailStr] = None
    country_code: str = Field(default="+91", min_length=1, max_length=6)
    phone_number: Optional[str] = Field(default=None, max_length=20)


class RecoveryResetPasswordRequest(BaseModel):
    reset_token: str = Field(min_length=10, max_length=2048)
    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)


class ReauthenticateRequest(BaseModel):
    password: Optional[str] = Field(default=None, max_length=128)
    google_id_token: Optional[str] = Field(default=None, max_length=8192)
    totp_code: Optional[str] = Field(default=None, max_length=12)
    recovery_code: Optional[str] = Field(default=None, max_length=32)


class MfaTotpCodeRequest(BaseModel):
    totp_code: str = Field(min_length=6, max_length=12)


class MfaChallengeVerifyRequest(BaseModel):
    flow_token: str = Field(min_length=10, max_length=2048)
    totp_code: Optional[str] = Field(default=None, max_length=12)
    recovery_code: Optional[str] = Field(default=None, max_length=32)


class ChangePasswordRequest(BaseModel):
    current_password: Optional[str] = Field(default=None, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)


class ChangeEmailRequest(BaseModel):
    new_email: EmailStr


class ChangePhoneRequest(BaseModel):
    country_code: str = Field(default="+91", min_length=1, max_length=6)
    phone_number: str = Field(min_length=6, max_length=20)


class ChangeContactVerifyRequest(BaseModel):
    flow_token: str = Field(min_length=10, max_length=2048)
    challenge_id: uuid.UUID
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None


class TokenResponse(BaseModel):
    status: str = "authenticated"
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    csrf_token: Optional[str] = None
    expires_in: int = 900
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


class AdminSchemeCreateRequest(BaseModel):
    slug: Optional[str] = Field(default=None, max_length=120)
    title_en: str = Field(min_length=3, max_length=220)
    title_hi: Optional[str] = Field(default=None, max_length=220)
    summary_en: str = Field(min_length=10, max_length=3000)
    summary_hi: Optional[str] = Field(default=None, max_length=3000)
    benefits_en: str = Field(min_length=5, max_length=3000)
    benefits_hi: Optional[str] = Field(default=None, max_length=3000)
    eligibility_summary_en: str = Field(min_length=5, max_length=3000)
    eligibility_summary_hi: Optional[str] = Field(default=None, max_length=3000)
    application_process_en: str = Field(min_length=5, max_length=4000)
    application_process_hi: Optional[str] = Field(default=None, max_length=4000)
    category_slug: str = Field(default="civic", min_length=2, max_length=64)
    scheme_type: str = Field(default="central", pattern="^(central|state|joint)$")
    state_code: Optional[str] = Field(default=None, max_length=10)
    responsible_department: str = Field(min_length=3, max_length=255)
    official_application_url: str = Field(min_length=10, max_length=500)
    target_group: str = Field(default="all_citizens", min_length=2, max_length=100)
    is_featured: bool = False
    publish_immediately: bool = True
