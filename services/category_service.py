"""Category management service (FR-018)."""

from __future__ import annotations

import sqlite3

from repositories.category_repo import CategoryRepository
from schemas.auth import ActorContext
from schemas.category import CategoryCreate, CategoryDTO, CategoryRename
from schemas.enums import Role
from services.auth_service import AuthService
from utils.time_utils import utc_now_iso


class CategoryService:
    """Service layer for listing and Admin-managing ticket categories."""

    def __init__(
        self,
        category_repo: CategoryRepository | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._repo = category_repo or CategoryRepository()
        self._auth = auth_service or AuthService()

    def list_categories(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        *,
        active_only: bool = True,
    ) -> list[CategoryDTO]:
        """List categories for any active authenticated user."""
        self._auth.verify_active_actor(conn, actor)
        return self._repo.list_categories(conn, active_only=active_only)

    def create_category(
        self, conn: sqlite3.Connection, actor: ActorContext | None, payload: CategoryCreate
    ) -> CategoryDTO:
        """Create a new category (Admin only)."""
        self._auth.require_roles(conn, actor, (Role.ADMIN,))
        return self._repo.create_category(conn, name=payload.name, now=utc_now_iso())

    def rename_category(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        category_id: int,
        payload: CategoryRename,
    ) -> CategoryDTO:
        """Rename an existing category (Admin only)."""
        self._auth.require_roles(conn, actor, (Role.ADMIN,))
        return self._repo.rename_category(
            conn, category_id, name=payload.name, now=utc_now_iso()
        )

    def set_category_active(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        category_id: int,
        is_active: bool,
    ) -> CategoryDTO:
        """Enable or disable a category (Admin only)."""
        self._auth.require_roles(conn, actor, (Role.ADMIN,))
        return self._repo.set_active(
            conn, category_id, is_active=is_active, now=utc_now_iso()
        )
