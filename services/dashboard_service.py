"""Role-scoped summary dashboard service (FR-029, FR-030)."""

from __future__ import annotations

import sqlite3

from repositories.ticket_repo import TicketRepository
from schemas.auth import ActorContext
from schemas.dashboard import DashboardSummaryDTO
from schemas.enums import Role
from services.auth_service import AuthService


class DashboardService:
    """Service layer for role-scoped ticket summary aggregations."""

    def __init__(
        self,
        ticket_repo: TicketRepository | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._ticket_repo = ticket_repo or TicketRepository()
        self._auth = auth_service or AuthService()

    def get_summary_counts(
        self, conn: sqlite3.Connection, actor: ActorContext | None
    ) -> DashboardSummaryDTO:
        """Return ticket counts by all 7 statuses and 4 priorities, scoped by caller role."""
        verified = self._auth.verify_active_actor(conn, actor)
        created_by_only = verified.id if verified.role == Role.EMPLOYEE else None
        total, by_status, by_priority = self._ticket_repo.get_dashboard_counts(
            conn, created_by_only=created_by_only
        )
        return DashboardSummaryDTO(
            total=total,
            by_status=by_status,
            by_priority=by_priority,
        )
