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
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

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

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
