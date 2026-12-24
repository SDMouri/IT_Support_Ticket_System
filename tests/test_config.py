"""Tests for config/settings.py (FR-037, NFR-002)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError as PydanticValidationError

from config.settings import AppConfig


def test_app_config_defaults() -> None:
    cfg = AppConfig.from_env({}, load_env_file=False)
    assert cfg.app_env == "development"
    assert cfg.db_path == "data/it_support.db"
    assert cfg.ollama_base_url == "http://localhost:11434"
    assert cfg.ollama_model == "llama3.2:3b"
    assert cfg.ollama_timeout_seconds == 30
    assert cfg.ai_enabled is True
    assert cfg.log_level == "INFO"
    assert cfg.seed_demo_data is False


def test_app_config_env_overrides() -> None:
    cfg = AppConfig.from_env(
        {
            "APP_ENV": "testing",
            "DB_PATH": "tmp/test.db",
            "OLLAMA_BASE_URL": "http://127.0.0.1:11434/",
            "OLLAMA_MODEL": "llama3.2:3b",
            "OLLAMA_TIMEOUT_SECONDS": "15",
            "AI_ENABLED": "false",
            "LOG_LEVEL": "debug",
            "SEED_DEMO_DATA": "true",
        },
        load_env_file=False,
    )
    assert cfg.app_env == "testing"
    assert cfg.db_path == "tmp/test.db"
    assert cfg.ollama_base_url == "http://127.0.0.1:11434"
    assert cfg.ollama_timeout_seconds == 15
    assert cfg.ai_enabled is False
    assert cfg.log_level == "DEBUG"
    assert cfg.seed_demo_data is True


@pytest.mark.parametrize(
    "env",
    [
        {"OLLAMA_BASE_URL": "ftp://localhost:11434"},
        {"OLLAMA_TIMEOUT_SECONDS": "0"},
        {"OLLAMA_MODEL": "   "},
        {"DB_PATH": ""},
    ],
)
def test_app_config_rejects_invalid_values(env: dict[str, str]) -> None:
    with pytest.raises((PydanticValidationError, ValueError)):
        AppConfig.from_env(env, load_env_file=False)


def test_app_config_rejects_invalid_boolean() -> None:
    with pytest.raises(ValueError, match="Invalid boolean"):
        AppConfig.from_env({"AI_ENABLED": "maybe"}, load_env_file=False)
