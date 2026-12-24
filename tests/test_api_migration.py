"""Focused FastAPI migration and JWT tests."""

from __future__ import annotations

import jwt
from fastapi.testclient import TestClient

from api.dependencies import get_current_actor
from api.main import app, create_token
from config.settings import get_settings
from schemas.auth import ActorContext
from schemas.enums import Role


def test_jwt_token_contains_actor_identity() -> None:
    actor = ActorContext(id=7, username="agent.one", role=Role.AGENT)
    token = create_token(actor)
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
    assert payload["sub"] == "7"
    assert payload["username"] == "agent.one"
    assert payload["role"] == "IT Support Agent"


def test_api_me_returns_dependency_actor() -> None:
    actor = ActorContext(id=3, username="admin", role=Role.ADMIN)

    def override_actor() -> ActorContext:
        return actor

    app.dependency_overrides[get_current_actor] = override_actor
    try:
        client = TestClient(app)
        response = client.get("/api/auth/me")
        assert response.status_code == 200
        assert response.json()["role"] == "Admin"
    finally:
        app.dependency_overrides.clear()
