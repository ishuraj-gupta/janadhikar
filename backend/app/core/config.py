"""Application configuration using Pydantic Settings (12-factor, env-driven)."""

from functools import lru_cache
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_db_url(cls, v: str) -> str:
        if isinstance(v, str):
            if v.startswith("postgres://"):
                return "postgresql+psycopg://" + v[len("postgres://") :]
            if v.startswith("postgresql://") and "+psycopg" not in v:
                return "postgresql+psycopg://" + v[len("postgresql://") :]
        return v

    # Application
    app_name: str = "JanAdhikar API"
    app_version: str = "1.0.0"
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    api_v1_prefix: str = "/api/v1"
    site_url: str = Field(default="http://localhost:3000")

    # Security & Auth
    secret_key: str = Field(default="dev-only-change-in-production-janadhikar-2026-key")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    remember_me_refresh_days: int = 30
    recent_auth_window_minutes: int = 15
    otp_expiry_seconds: int = 600
    otp_resend_cooldown_seconds: int = 60
    otp_max_attempts: int = 5
    captcha_enabled: bool = Field(default=True)
    admin_mfa_required: bool = Field(default=False)
    totp_issuer: str = Field(default="JanAdhikar")
    max_failed_login_attempts: int = 5
    lockout_minutes: int = 15
    anon_ai_free_limit: int = 3
    anon_draft_free_limit: int = 1
    cookie_domain: str = Field(default="")
    cookie_secure: bool | None = Field(default=None)
    cookie_samesite: str = Field(default="")
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Email OTP Provider (resend | sendgrid | ses | smtp | disabled)
    email_provider: str = Field(default="disabled")
    email_from_address: str = Field(default="no-reply@janadhikar.org")
    email_from_name: str = Field(default="JanAdhikar Security")
    resend_api_key: str = Field(default="")
    sendgrid_api_key: str = Field(default="")
    ses_region: str = Field(default="ap-south-1")
    aws_access_key_id: str = Field(default="")
    aws_secret_access_key: str = Field(default="")
    smtp_host: str = Field(default="")
    smtp_port: int = Field(default=587)
    smtp_user: str = Field(default="")
    smtp_password: str = Field(default="")

    # SMS OTP Provider (msg91 | twilio | disabled)
    sms_provider: str = Field(default="disabled")
    msg91_auth_key: str = Field(default="")
    msg91_template_id: str = Field(default="")
    msg91_sender_id: str = Field(default="JANADH")
    twilio_account_sid: str = Field(default="")
    twilio_auth_token: str = Field(default="")
    twilio_from_number: str = Field(default="")

    # Google OAuth 2.0 / OpenID Connect
    google_client_id: str = Field(default="")
    google_client_secret: str = Field(default="")
    google_redirect_uri: str = Field(default="http://localhost:3000/auth/google/callback")

    # Database & Cache
    database_url: str = Field(default="sqlite:///./janadhikar.db")
    redis_url: str = Field(default="")

    # AI Provider Abstraction
    ai_provider: str = Field(default="grounded_deterministic")  # grounded_deterministic | gemini | openai
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.5-flash")
    openai_api_key: str = Field(default="")
    openai_base_url: str = Field(default="https://api.openai.com/v1")
    openai_model: str = Field(default="gpt-4o-mini")
    embedding_provider: str = Field(default="local_hash")  # local_hash | gemini | openai

    # Rate Limiting
    rate_limit_ai_per_minute: int = 30
    rate_limit_auth_per_minute: int = 20

    # Scheduled Official Source Sync
    sync_cron_token: str = Field(default="")
    data_gov_api_key: str = Field(default="")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    def validate_production_security(self) -> None:
        """Fail closed if production is booted with insecure defaults or wildcard CORS."""
        if self.environment.lower() != "production":
            return
        if not self.secret_key or self.secret_key == "dev-only-change-in-production-janadhikar-2026-key" or len(self.secret_key) < 16:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: Production environment requires a strong SECRET_KEY (at least 16 characters)."
            )
        if "*" in self.cors_origin_list:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: Wildcard CORS origin '*' is forbidden with credentialed authentication."
            )
        if not self.captcha_enabled:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: CAPTCHA_ENABLED=false is forbidden in production."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
