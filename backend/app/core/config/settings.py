"""
Central configuration for SentinelAI.

Every environment-dependent value (secrets, DB URL, CORS origins, JWT
parameters, rate limits) is read from environment variables via
pydantic-settings. Nothing security-sensitive is hard-coded here.
"""

import ipaddress
import re
from functools import lru_cache
from typing import Any, List
from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────
    app_name: str = Field(default="SentinelAI")
    app_env: str = Field(default="development")
    debug: bool = Field(default=True)
    api_v1_prefix: str = Field(default="/api/v1")

    # ── Security ─────────────────────────────────────────────
    jwt_secret_key: str = Field(...)
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=60)
    jwt_refresh_token_expire_days: int = Field(default=7)
    credentials_encryption_key: str = Field(...)

    # ── Database ─────────────────────────────────────────────
    database_url: str = Field(default="sqlite:///./sentinelai.db")
    database_pool_size: int = Field(default=5, ge=1, le=20)
    database_max_overflow: int = Field(default=0, ge=0, le=20)
    database_pool_recycle_seconds: int = Field(default=300, ge=0, le=3600)

    # ── CORS ─────────────────────────────────────────────────
    cors_origins: str = Field(default="http://localhost:5173")

    # ── Rate limiting ────────────────────────────────────────
    rate_limit_per_minute: int = Field(default=60)

    # ── Groq AI ──────────────────────────────────────────────
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="llama-3.3-70b-versatile")
    groq_timeout_seconds: int = Field(default=30)
    groq_max_retries: int = Field(default=3)
    groq_temperature: float = Field(default=0.2)
    groq_max_tokens: int = Field(default=2048)
    ai_tool_result_limit: int = Field(default=25, ge=1, le=50)
    ai_observability_enabled: bool = Field(default=True)
    ai_log_sensitive_data: bool = Field(default=False)
    ai_metrics_enabled: bool = Field(default=True)

    # RAG indices are derived from persisted findings, never the source of truth.
    rag_embedding_model: str = Field(default="BAAI/bge-small-en-v1.5")
    rag_index_dir: str = Field(default="./data/rag")
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_semantic_candidate_k: int = Field(default=10, ge=1, le=50)
    rag_keyword_candidate_k: int = Field(default=10, ge=1, le=50)
    rag_rerank_candidate_k: int = Field(default=15, ge=1, le=50)
    rag_final_top_k: int = Field(default=5, ge=1, le=20)
    rag_rerank_enabled: bool = Field(default=True)
    rag_reranker_model: str = Field(default="Xenova/ms-marco-MiniLM-L-6-v2")

    # Directory FastEmbed uses to cache downloaded ONNX model files.
    # Development default keeps everything local to the repo checkout;
    # production should point at a persistent, writable directory.
    fastembed_cache_dir: str = Field(default="./.fastembed_cache")

    # ── AWS ──────────────────────────────────────────────────
    aws_default_region: str = Field(default="us-east-1")

    # ── Reports ──────────────────────────────────────────────
    # Directory generated PDF/CSV/JSON audit reports are written to.
    sentinelai_reports_dir: str = Field(default="./generated_reports")

    @field_validator("jwt_secret_key", "credentials_encryption_key")
    @classmethod
    def _reject_placeholder_secrets(cls, value: str) -> str:
        value = value.strip()
        if not value or value.startswith("change-me"):
            raise ValueError(
                "Refusing to start with a placeholder secret. Set a real "
                "JWT_SECRET_KEY / CREDENTIALS_ENCRYPTION_KEY in your .env file."
            )
        return value

    @field_validator("credentials_encryption_key")
    @classmethod
    def _validate_fernet_key(cls, value: str) -> str:
        try:
            Fernet(value.encode("utf-8"))
        except (TypeError, ValueError) as exc:
            raise ValueError("CREDENTIALS_ENCRYPTION_KEY must be a valid Fernet key") from exc
        return value

    @field_validator("app_env")
    @classmethod
    def _normalize_app_env(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"development", "test", "production"}:
            raise ValueError("APP_ENV must be development, test, or production")
        return normalized

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("DATABASE_URL must be a non-empty SQLAlchemy URL")

        normalized = value.strip()
        if normalized.startswith("postgres://"):
            normalized = "postgresql://" + normalized.removeprefix("postgres://")
        if normalized.startswith("postgresql://"):
            normalized = "postgresql+psycopg://" + normalized.removeprefix("postgresql://")
        return normalized

    @model_validator(mode="after")
    def _validate_runtime_configuration(self) -> "Settings":
        try:
            make_url(self.database_url)
        except Exception as exc:  # noqa: BLE001 - avoid leaking URL contents
            raise ValueError("DATABASE_URL must be a valid SQLAlchemy URL") from exc

        if self.app_env != "production":
            return self

        if self.debug:
            raise ValueError("DEBUG must be false when APP_ENV=production")

        if len(self.jwt_secret_key) < 32 or self._looks_like_placeholder(self.jwt_secret_key):
            raise ValueError("JWT_SECRET_KEY must be a strong, non-placeholder production secret")

        if self._looks_like_placeholder(self.credentials_encryption_key):
            raise ValueError("CREDENTIALS_ENCRYPTION_KEY must be a non-placeholder production secret")

        origins = self.cors_origins_list
        if not origins:
            raise ValueError("CORS_ORIGINS must contain at least one production origin")
        if any(character.isspace() for character in self.cors_origins):
            raise ValueError("Production CORS_ORIGINS must not contain whitespace")
        raw_origins = self.cors_origins.split(",")
        if any(not origin for origin in raw_origins) or any(
            not self._is_valid_production_cors_origin(origin) for origin in raw_origins
        ):
            raise ValueError("Production CORS_ORIGINS must contain valid HTTPS origins only")

        if make_url(self.database_url).drivername != "postgresql+psycopg":
            raise ValueError("Production DATABASE_URL must use PostgreSQL via the psycopg driver")

        return self

    @staticmethod
    def _is_valid_production_cors_origin(origin: str) -> bool:
        if "*" in origin or "?" in origin or "#" in origin:
            return False

        try:
            parsed = urlsplit(origin)
            if (
                parsed.scheme != "https"
                or not parsed.netloc
                or parsed.path not in {"", "/"}
                or parsed.username is not None
                or parsed.password is not None
            ):
                return False
            hostname = parsed.hostname
            port = parsed.port
        except ValueError:
            return False

        if not hostname or parsed.netloc.endswith(":") or "%" in hostname:
            return False
        if port is not None and not 1 <= port <= 65535:
            return False

        try:
            address = ipaddress.ip_address(hostname)
            if parsed.netloc.startswith("[") and address.version != 6:
                return False
            return True
        except ValueError:
            if parsed.netloc.startswith("["):
                return False
        if re.fullmatch(r"[0-9.]+", hostname):
            return False

        try:
            ascii_hostname = hostname.encode("idna").decode("ascii").lower()
        except UnicodeError:
            return False
        if ascii_hostname.endswith("."):
            ascii_hostname = ascii_hostname[:-1]
        if not ascii_hostname or len(ascii_hostname) > 253:
            return False

        return all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) is not None
            for label in ascii_hostname.split(".")
        )

    @staticmethod
    def _looks_like_placeholder(value: str) -> bool:
        lowered = value.lower()
        if any(
            marker in lowered
            for marker in ("change-me", "placeholder", "not-for-production", "your-", "example")
        ):
            return True
        if lowered in {"secret", "password", "secret-key", "jwt-secret", "sentinelai"}:
            return True
        if len(set(value)) < 8:
            return True
        return any(
            len(value) % size == 0 and value == value[:size] * (len(value) // size)
            for size in range(1, 9)
        )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance; environment is only read once per process."""
    return Settings()
