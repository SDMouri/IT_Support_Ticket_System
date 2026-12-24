"""Tests for utils/* and ui/session.py (NFR-011, FR-002)."""

from __future__ import annotations

import logging
import re

import pytest

from schemas.auth import ActorContext
from schemas.enums import Role
from ui.session import AI_CACHE_KEY, clear_session, get_actor, set_actor
from utils.exceptions import (
    AIUnavailableError,
    AIValidationError,
    AppError,
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    DatabaseError,
    NotFoundError,
    ValidationError,
)
from utils.logging_config import configure_logging
from utils.security import hash_password, verify_password
from utils.time_utils import utc_now_iso


def test_password_hash_and_verify_with_unique_salts() -> None:
    hash1, salt1 = hash_password("TestPass123!", iterations=1_000)
    hash2, salt2 = hash_password("TestPass123!", iterations=1_000)
    assert salt1 != salt2
    assert hash1 != hash2
    assert verify_password("TestPass123!", hash1, salt1, iterations=1_000) is True
    assert verify_password("WrongPass!", hash1, salt1, iterations=1_000) is False
    assert verify_password("", hash1, salt1, iterations=1_000) is False


def test_hash_password_rejects_empty() -> None:
    with pytest.raises(ValueError):
        hash_password("")


def test_utc_now_iso_format() -> None:
    ts = utc_now_iso()
    assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", ts)


def test_configure_logging_sets_level() -> None:
    logger = configure_logging("WARNING")
    assert logger.level == logging.WARNING


def test_domain_exception_hierarchy() -> None:
    for exc_cls in (
        ValidationError,
        AuthenticationError,
        AuthorizationError,
        NotFoundError,
        BusinessRuleError,
        ConflictError,
        DatabaseError,
        AIUnavailableError,
        AIValidationError,
    ):
        assert issubclass(exc_cls, AppError)


def test_session_helpers_clear_actor_and_ai_cache() -> None:
    state: dict[str, object] = {}
    assert get_actor(state) is None
    actor = ActorContext(id=1, username="alice", role=Role.EMPLOYEE)
    set_actor(state, actor)
    state[AI_CACHE_KEY] = {"summary": "cached"}
    assert get_actor(state) == actor

    clear_session(state)
    assert get_actor(state) is None
    assert AI_CACHE_KEY not in state
