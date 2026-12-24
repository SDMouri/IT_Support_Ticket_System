"""Ticket activity history service with server-side RBAC & ownership checks (FR-027, FR-028)."""

from __future__ import annotations

import sqlite3

from repositories.history_repo import HistoryRepository
from repositories.ticket_repo import TicketRepository
from schemas.auth import ActorContext
from schemas.enums import Role
from schemas.history import AuditEntryDTO
from services.auth_service import AuthService
from utils.exceptions import AuthorizationError, NotFoundError


class HistoryService:
    """Read-only service for viewing append-only ticket activity history."""

    def __init__(
        self,
        history_repo: HistoryRepository | None = None,
        ticket_repo: TicketRepository | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._history_repo = history_repo or HistoryRepository()
        self._ticket_repo = ticket_repo or TicketRepository()
        self._auth = auth_service or AuthService()

    def list_ticket_history(
        self, conn: sqlite3.Connection, actor: ActorContext | None, ticket_id: int
    ) -> list[AuditEntryDTO]:
        """Return chronological audit history scoped by role and ticket ownership."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")
        if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
            raise AuthorizationError("You can only view history for your own tickets.")
        return self._history_repo.list_by_ticket(conn, ticket_id)
