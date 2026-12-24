"""Comment service enforcing role visibility and immutability (FR-023–FR-026, DEC-013, DEC-014)."""

from __future__ import annotations

import sqlite3

from repositories.comment_repo import CommentRepository
from repositories.ticket_repo import TicketRepository
from schemas.auth import ActorContext
from schemas.comment import CommentCreate, CommentDTO
from schemas.enums import Role
from services.auth_service import AuthService
from utils.exceptions import AuthorizationError, NotFoundError
from utils.time_utils import utc_now_iso


class CommentService:
    """Service layer for adding and viewing public comments and IT-only internal notes."""

    def __init__(
        self,
        comment_repo: CommentRepository | None = None,
        ticket_repo: TicketRepository | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._comment_repo = comment_repo or CommentRepository()
        self._ticket_repo = ticket_repo or TicketRepository()
        self._auth = auth_service or AuthService()

    def add_comment(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
        payload: CommentCreate,
    ) -> CommentDTO:
        """Add an immutable public comment or internal note (never auto-transitions status)."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        if verified.role == Role.EMPLOYEE:
            if payload.is_internal:
                raise AuthorizationError("Employees cannot create internal IT notes.")
            if ticket.created_by != verified.id:
                raise AuthorizationError("You can only comment on your own tickets.")

        return self._comment_repo.add_comment(
            conn,
            ticket_id=ticket_id,
            author_id=verified.id,
            body=payload.body,
            is_internal=payload.is_internal,
            now=utc_now_iso(),
        )

    def list_comments(
        self, conn: sqlite3.Connection, actor: ActorContext | None, ticket_id: int
    ) -> list[CommentDTO]:
        """List comments in chronological order, excluding internal notes for Employees."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
            raise AuthorizationError("You can only view comments on your own tickets.")

        include_internal = verified.role in (Role.AGENT, Role.ADMIN)
        return self._comment_repo.list_by_ticket(
            conn, ticket_id, include_internal=include_internal
        )
