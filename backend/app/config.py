"""Application configuration loaded from environment variables."""
from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CareerSync AI"
    APP_TAGLINE: str = "A resume you can defend."
    DEBUG: bool = False

    # SQLite locally, PostgreSQL in production via DATABASE_URL
    DATABASE_URL: str = f"sqlite:///{(BACKEND_ROOT / 'data' / 'careersync.db').as_posix()}"

    # JWT Security
    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-production-careersync-ai"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # File storage
    UPLOAD_DIR: str = str(BACKEND_ROOT / "uploads")
    MAX_UPLOAD_MB: int = 10

    # Optional LLM configuration (deterministic rule-based mode when unconfigured)
    LLM_PROVIDER: str = "none"  # none | openai | gemini | openai_compatible
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: int = 25
    LLM_MAX_RETRIES: int = 2

    # Password reset
    DEV_RETURN_RESET_TOKEN: bool = True
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "no-reply@careersync.local"

    # Prompt versions for traceability
    PROMPT_VERSION_ANALYZER: str = "analyzer-v1.0"
    PROMPT_VERSION_TAILOR: str = "tailor-v1.0-evidence-guarded"
    PROMPT_VERSION_INTERVIEW: str = "interview-v1.0-claim-grounded"
    PROMPT_VERSION_ASSISTANT: str = "assistant-v1.0"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def llm_enabled(self) -> bool:
        return (
            self.LLM_PROVIDER.strip().lower() in {"openai", "gemini", "openai_compatible"}
            and bool(self.LLM_API_KEY.strip())
        )

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache()
def get_settings() -> Settings:
    s = Settings()
    # Ensure SQLite parent dir exists
    if s.DATABASE_URL.startswith("sqlite:///"):
        db_file = Path(s.DATABASE_URL.replace("sqlite:///", "", 1))
        db_file.parent.mkdir(parents=True, exist_ok=True)
    # Generate ephemeral secret warning avoidance only in tests if blank
    if not s.JWT_SECRET_KEY:
        s.JWT_SECRET_KEY = secrets.token_urlsafe(48)
    s.upload_path.mkdir(parents=True, exist_ok=True)
    return s

