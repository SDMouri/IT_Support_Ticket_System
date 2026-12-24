"""FastAPI dependencies for SQLite connections and JWT-authenticated actors."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

import jwt
from fastapi import Depends, Header, HTTPException, status

from config.settings import get_settings
from database.connection import get_connection
from schemas.auth import ActorContext
from services.auth_service import AuthService
from utils.exceptions import AuthenticationError


def get_db() -> Iterator[sqlite3.Connection]:
    settings = get_settings()
    conn = get_connection(settings.db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_current_actor(
    authorization: str | None = Header(default=None),
    conn: sqlite3.Connection = Depends(get_db),
) -> ActorContext:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    token = authorization.removeprefix("Bearer ").strip()
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        actor_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.") from exc

    from repositories.user_repo import UserRepository

    user = UserRepository().get_by_id(conn, actor_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is inactive or missing.")
    return ActorContext(id=user.id, username=user.username, role=user.role, is_active=True)
