"""Application configuration loaded from environment variables via python-dotenv."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, field_validator

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
AppEnv = Literal["development", "testing", "production"]


class AppConfig(BaseModel):
    """Validated runtime configuration for the IT Support Ticket System."""

    model_config = ConfigDict(frozen=True)

    app_env: AppEnv = "development"
    db_path: str = Field(default="data/it_support.db", min_length=1)
    ollama_base_url: str = Field(default="http://localhost:11434", min_length=1)
    ollama_model: str = Field(default="llama3.2:3b", min_length=1)
    ollama_timeout_seconds: int = Field(default=30, gt=0, le=300)
    ai_enabled: bool = True
    log_level: LogLevel = "INFO"
    pbkdf2_iterations: int = Field(default=600_000, gt=0)
    login_max_attempts: int = Field(default=5, gt=0)
    login_lockout_seconds: int = Field(default=300, gt=0)
    seed_demo_data: bool = False
    seed_admin_username: str | None = None
    seed_admin_password: str | None = None
    seed_agent_username: str | None = None
    seed_agent_password: str | None = None
    seed_employee_username: str | None = None
    seed_employee_password: str | None = None
    jwt_secret: str = Field(default="change-me-for-local-development-2026", min_length=32)
    jwt_algorithm: str = Field(default="HS256", min_length=2)
    jwt_expire_minutes: int = Field(default=480, gt=0, le=10080)
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")

    @field_validator("db_path", "ollama_base_url", "ollama_model")
    @classmethod
    def _strip_and_require_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Configuration value must not be blank.")
        return cleaned

    @field_validator("ollama_base_url")
    @classmethod
    def _validate_http_url(cls, value: str) -> str:
        if not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("OLLAMA_BASE_URL must start with http:// or https://")
        return value.rstrip("/")

    @field_validator("jwt_secret")
    @classmethod
    def _strip_and_require_jwt_secret(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("JWT_SECRET must not be blank.")
        return cleaned

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None, *, load_env_file: bool = True) -> "AppConfig":
        """Build a validated AppConfig from environment variables (and optional .env)."""
        if load_env_file and env is None:
            load_dotenv(override=False)
        source = env if env is not None else os.environ

        def _get_bool(key: str, default: bool) -> bool:
            raw = source.get(key)
            if raw is None:
                return default
            normalized = raw.strip().lower()
            if normalized in {"1", "true", "yes", "on"}:
                return True
            if normalized in {"0", "false", "no", "off"}:
                return False
            raise ValueError(f"Invalid boolean value for {key}: {raw!r}")

        def _get_optional_str(key: str) -> str | None:
            raw = source.get(key)
            if raw is None:
                return None
            cleaned = raw.strip()
            return cleaned if cleaned else None

        cors_raw = source.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        )
        cors_origins = tuple(
            item.strip() for item in cors_raw.split(",") if item.strip()
        )

        return cls(
            app_env=source.get("APP_ENV", "development").strip().lower(),  # type: ignore[arg-type]
            db_path=source.get("DB_PATH", "data/it_support.db"),
            ollama_base_url=source.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            ollama_model=source.get("OLLAMA_MODEL", "llama3.2:3b"),
            ollama_timeout_seconds=int(source.get("OLLAMA_TIMEOUT_SECONDS", "30")),
            ai_enabled=_get_bool("AI_ENABLED", True),
            log_level=source.get("LOG_LEVEL", "INFO").strip().upper(),  # type: ignore[arg-type]
            pbkdf2_iterations=int(source.get("PBKDF2_ITERATIONS", "600000")),
            login_max_attempts=int(source.get("LOGIN_MAX_ATTEMPTS", "5")),
            login_lockout_seconds=int(source.get("LOGIN_LOCKOUT_SECONDS", "300")),
            seed_demo_data=_get_bool("SEED_DEMO_DATA", False),
            seed_admin_username=_get_optional_str("SEED_ADMIN_USERNAME"),
            seed_admin_password=_get_optional_str("SEED_ADMIN_PASSWORD"),
            seed_agent_username=_get_optional_str("SEED_AGENT_USERNAME"),
            seed_agent_password=_get_optional_str("SEED_AGENT_PASSWORD"),
            seed_employee_username=_get_optional_str("SEED_EMPLOYEE_USERNAME"),
            seed_employee_password=_get_optional_str("SEED_EMPLOYEE_PASSWORD"),
            jwt_secret=source.get(
                "JWT_SECRET",
                "change-me-for-local-development-2026",
            ),
            jwt_algorithm=source.get("JWT_ALGORITHM", "HS256").strip(),
            jwt_expire_minutes=int(source.get("JWT_EXPIRE_MINUTES", "480")),
            cors_origins=cors_origins,
        )


@lru_cache(maxsize=1)
def get_settings() -> AppConfig:
    """Return cached AppConfig instance for the running process."""
    return AppConfig.from_env()
