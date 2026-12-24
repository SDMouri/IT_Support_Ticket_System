"""Admin-only user management service with server-side RBAC and last-Admin safeguard."""

from __future__ import annotations

import sqlite3

from config.settings import AppConfig, get_settings
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext
from schemas.enums import Role
from schemas.user import UserActiveUpdate, UserCreate, UserPublicDTO, UserRoleUpdate
from services.auth_service import AuthService
from utils.exceptions import BusinessRuleError, NotFoundError
from utils.security import hash_password
from utils.time_utils import utc_now_iso


class UserService:
    """Service layer for user creation, listing, role updates, and activation."""

    def __init__(
        self,
        user_repo: UserRepository | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._user_repo = user_repo or UserRepository()
        self._auth_service = auth_service or AuthService(self._user_repo)

    def create_user(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        payload: UserCreate,
        config: AppConfig | None = None,
    ) -> UserPublicDTO:
        """Create a new user account (Admin only)."""
        self._auth_service.require_roles(conn, actor, (Role.ADMIN,))
        cfg = config or get_settings()
        password_hash, password_salt = hash_password(
            payload.password,
            iterations=cfg.pbkdf2_iterations,
        )
        return self._user_repo.create_user(
            conn,
            username=payload.username,
            role=payload.role,
            password_hash=password_hash,
            password_salt=password_salt,
            now=utc_now_iso(),
        )

    def list_users(
        self, conn: sqlite3.Connection, actor: ActorContext | None
    ) -> list[UserPublicDTO]:
        """List all user accounts without password hashes or salts (Admin only)."""
        self._auth_service.require_roles(conn, actor, (Role.ADMIN,))
        return self._user_repo.list_users(conn)

    def update_user_role(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        user_id: int,
        payload: UserRoleUpdate,
    ) -> UserPublicDTO:
        """Update a user's role while protecting the last active Admin (Admin only)."""
        self._auth_service.require_roles(conn, actor, (Role.ADMIN,))
        target = self._user_repo.get_by_id(conn, user_id)
        if target is None:
            raise NotFoundError(f"User ID {user_id} not found.")

        if (
            target.role == Role.ADMIN
            and target.is_active
            and payload.role != Role.ADMIN
            and self._user_repo.count_active_admins(conn) <= 1
        ):
            raise BusinessRuleError("Cannot demote the last remaining active Admin.")

        return self._user_repo.update_role(conn, user_id, payload.role, utc_now_iso())

    def set_user_active(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        user_id: int,
        payload: UserActiveUpdate,
    ) -> UserPublicDTO:
        """Activate or deactivate a user while protecting the last active Admin (Admin only)."""
        self._auth_service.require_roles(conn, actor, (Role.ADMIN,))
        target = self._user_repo.get_by_id(conn, user_id)
        if target is None:
            raise NotFoundError(f"User ID {user_id} not found.")

        if (
            not payload.is_active
            and target.role == Role.ADMIN
            and target.is_active
            and self._user_repo.count_active_admins(conn) <= 1
        ):
            raise BusinessRuleError("Cannot deactivate the last remaining active Admin.")

        return self._user_repo.set_active(conn, user_id, payload.is_active, utc_now_iso())
