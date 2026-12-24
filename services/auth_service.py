"""Authentication, session verification, lockout protection, and explicit seeding."""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from config.settings import AppConfig, get_settings
from database.seed import seed_users_if_missing
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext, LoginRequest
from schemas.enums import Role
from schemas.user import UserCreate
from ui.session import clear_session
from utils.exceptions import AuthenticationError, AuthorizationError, ValidationError
from utils.security import verify_password

logger = logging.getLogger("it_support.auth")


def _parse_iso_utc(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _format_iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class AuthService:
    """Handles login, logout, server-side actor verification, and explicit starter seeding."""

    def __init__(self, user_repo: UserRepository | None = None) -> None:
        self._user_repo = user_repo or UserRepository()

    def login(
        self,
        conn: sqlite3.Connection,
        payload: LoginRequest,
        config: AppConfig | None = None,
        *,
        now: datetime | None = None,
    ) -> ActorContext:
        """Authenticate user with case-insensitive username, PBKDF2, and lockout protection."""
        cfg = config or get_settings()
        current_dt = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        now_iso = _format_iso_utc(current_dt)
        username = payload.username

        lockout = self._user_repo.get_lockout(conn, username)
        if lockout is not None and lockout.locked_until is not None:
            locked_until_dt = _parse_iso_utc(lockout.locked_until)
            if current_dt < locked_until_dt:
                logger.warning("Blocked login attempt for locked username=%s", username)
                raise AuthenticationError(
                    "Too many failed login attempts. Please wait before trying again."
                )
            # Lockout window expired; reset counter before evaluating this attempt.
            self._user_repo.reset_lockout(conn, username)
            lockout = None

        record = self._user_repo.get_auth_record_by_username(conn, username)
        if record is None or not verify_password(
            payload.password,
            record.password_hash,
            record.password_salt,
            iterations=cfg.pbkdf2_iterations,
        ):
            prior_attempts = lockout.failed_attempts if lockout is not None else 0
            new_attempts = prior_attempts + 1
            locked_until: str | None = None
            if new_attempts >= cfg.login_max_attempts:
                locked_until = _format_iso_utc(
                    current_dt + timedelta(seconds=cfg.login_lockout_seconds)
                )
                logger.warning("Account locked out after %d failed attempts: %s", new_attempts, username)
            else:
                logger.warning("Failed login attempt %d for username=%s", new_attempts, username)
            self._user_repo.upsert_lockout(
                conn,
                normalized_username=username,
                failed_attempts=new_attempts,
                locked_until=locked_until,
                now=now_iso,
            )
            if locked_until is not None:
                raise AuthenticationError(
                    "Too many failed login attempts. Please wait before trying again."
                )
            raise AuthenticationError("Invalid username or password.")

        if not record.is_active:
            logger.warning("Inactive account login rejected for username=%s", username)
            raise AuthenticationError("This account is deactivated. Contact an Administrator.")

        self._user_repo.reset_lockout(conn, username)
        return ActorContext(
            id=record.id,
            username=record.username,
            role=record.role,
            is_active=True,
        )

    def logout(self, session_state: dict[str, Any]) -> None:
        """Clear authenticated user identity and cached AI state."""
        clear_session(session_state)

    def verify_active_actor(self, conn: sqlite3.Connection, actor: ActorContext | None) -> ActorContext:
        """Re-verify caller exists and is active in SQLite (server-side RBAC check)."""
        if actor is None:
            raise AuthenticationError("Authentication is required.")
        user = self._user_repo.get_by_id(conn, actor.id)
        if user is None or not user.is_active:
            raise AuthenticationError("Authenticated account is inactive or missing.")
        return ActorContext(
            id=user.id,
            username=user.username,
            role=user.role,
            is_active=user.is_active,
        )

    def require_roles(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        allowed_roles: set[Role] | tuple[Role, ...],
    ) -> ActorContext:
        """Verify caller is active and holds one of the allowed roles."""
        verified = self.verify_active_actor(conn, actor)
        if verified.role not in allowed_roles:
            raise AuthorizationError("You do not have permission to perform this action.")
        return verified

    def seed_starter_accounts(
        self, conn: sqlite3.Connection, config: AppConfig | None = None
    ) -> int:
        """Explicitly seed starter accounts only when SEED_DEMO_DATA=true and credentials are set."""
        cfg = config or get_settings()
        if not cfg.seed_demo_data:
            return 0

        candidates = [
            (cfg.seed_admin_username, Role.ADMIN, cfg.seed_admin_password),
            (cfg.seed_agent_username, Role.AGENT, cfg.seed_agent_password),
            (cfg.seed_employee_username, Role.EMPLOYEE, cfg.seed_employee_password),
        ]

        to_seed: list[tuple[str, str, str]] = []
        for username, role, password in candidates:
            if not username and not password:
                continue
            if not username or not password:
                raise ValidationError(
                    f"Incomplete starter credentials for role {role.value}: "
                    "both username and password must be set."
                )
            try:
                validated = UserCreate(username=username, role=role, password=password)
            except PydanticValidationError as exc:
                raise ValidationError(f"Invalid starter account config for {role.value}: {exc}") from exc
            to_seed.append((validated.username, validated.role.value, validated.password))

        if not to_seed:
            return 0
        return seed_users_if_missing(conn, to_seed, iterations=cfg.pbkdf2_iterations)
