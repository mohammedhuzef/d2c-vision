from decimal import Decimal
from pathlib import Path
from typing import Any, List, Literal, Optional, Union
import json
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_ENV = _BACKEND_DIR / ".env"
_ROOT_ENV = _BACKEND_DIR.parent / ".env"

# Prioritize backend/.env over root .env so backend-specific config takes precedence
_ENV_FILES = tuple(p for p in [_ROOT_ENV, _BACKEND_ENV] if p.exists()) or (".env",)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Core Service & Application Metadata
    PROJECT_NAME: str = "LaunchTwin AI Backend"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    # Database Configuration (loaded from backend/.env, no hardcoded database URL)
    DATABASE_URL: str = Field(
        default="",
        description="Database connection string loaded from environment or backend/.env",
    )
    SUPABASE_URL: str = Field(
        default="",
        description="Supabase project URL for Auth and JWKS token verification",
    )

    # Runtime & Security Environments
    ENVIRONMENT: str = "development"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    ENABLE_DOCS: bool = True
    CORS_ORIGINS: Union[List[str], str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://localhost:3000",
        ]
    )

    # Market Research Provider Mode
    RESEARCH_PROVIDER: Literal["mock", "ai"] = "mock"

    # LLM Provider Settings
    LLM_PROVIDER: str = "gemini"
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: str = "gemini-1.5-flash"
    LLM_TIMEOUT_SECONDS: int = 30
    LLM_CALL_BUDGET_PER_RUN: int = 10
    LLM_MAX_RETRIES: int = 3

    # Live Page Fetcher Limits & Anti-SSRF
    RESEARCH_FETCH_TIMEOUT_SECONDS: int = 10
    RESEARCH_MAX_PAGE_BYTES: int = 1048576
    RESEARCH_MAX_TEXT_LENGTH: int = 50000
    RESEARCH_MAX_REDIRECTS: int = 3
    RESEARCH_USER_AGENT: str = "LaunchTwinBot/1.0 (+https://launchtwin.example.com/bot)"

    # AI Research Guardrails & Quotas
    RESEARCH_MAX_COMPETITORS: int = 5
    RESEARCH_TIME_BUDGET_SECONDS: int = 60
    RESEARCH_CONFIDENCE_CAP: Decimal = Decimal("0.80")
    RESEARCH_MAX_EVIDENCE_PER_COMPETITOR: int = 10
    RESEARCH_MAX_STRENGTHS: int = 10
    RESEARCH_MAX_WEAKNESSES: int = 10

    # Access Protection & Rate Limiting (Day 5)
    AUTH_ENABLED: bool = False
    APP_API_KEY: str = ""
    RATE_LIMIT_RESEARCH_PER_MINUTE: int = 10
    RATE_LIMIT_VALIDATE_PER_MINUTE: int = 30
    DEFAULT_CURRENCY: str = "INR"
    RESEARCH_STALE_AFTER_SECONDS: int = 900

    # Abuse & Cost Controls
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 30
    MAX_REQUEST_BODY_BYTES: int = 1048576

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            v_clean = v.strip()
            if v_clean.startswith("[") and v_clean.endswith("]"):
                try:
                    parsed = json.loads(v_clean)
                    if isinstance(parsed, list):
                        return [str(i).strip() for i in parsed if str(i).strip()]
                except Exception:
                    pass
            return [i.strip() for i in v_clean.split(",") if i.strip()]
        elif isinstance(v, (list, tuple)):
            return [str(i).strip() for i in v if str(i).strip()]
        return ["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"]


settings = Settings()

