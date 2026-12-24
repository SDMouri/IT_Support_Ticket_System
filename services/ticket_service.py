"""Ticket management service enforcing RBAC, ownership, and the 12 approved transitions."""

from __future__ import annotations

import sqlite3

from repositories.category_repo import CategoryRepository
from repositories.comment_repo import CommentRepository
from repositories.history_repo import HistoryRepository
from repositories.ticket_repo import TicketRepository
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import (
    TicketCreate,
    TicketDetailDTO,
    TicketDTO,
    TicketEdit,
    TicketFilter,
    TransitionRequest,
)
from schemas.user import UserPublicDTO
from services.auth_service import AuthService
from utils.exceptions import AuthorizationError, BusinessRuleError, NotFoundError
from utils.time_utils import utc_now_iso

# Strictly the 12 approved transitions (PBC-013: Assigned and Reopened transitions not authorized).
_APPROVED_TRANSITIONS: dict[tuple[TicketStatus, TicketStatus], set[Role]] = {
    (TicketStatus.OPEN, TicketStatus.IN_PROGRESS): {Role.AGENT, Role.ADMIN},
    (TicketStatus.OPEN, TicketStatus.PENDING): {Role.AGENT, Role.ADMIN},
    (TicketStatus.OPEN, TicketStatus.CLOSED): {Role.EMPLOYEE, Role.ADMIN},  # NOT Agent
    (TicketStatus.IN_PROGRESS, TicketStatus.PENDING): {Role.AGENT, Role.ADMIN},
    (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED): {Role.AGENT, Role.ADMIN},
    (TicketStatus.IN_PROGRESS, TicketStatus.OPEN): {Role.AGENT, Role.ADMIN},
    (TicketStatus.PENDING, TicketStatus.IN_PROGRESS): {Role.EMPLOYEE, Role.AGENT, Role.ADMIN},
    (TicketStatus.PENDING, TicketStatus.RESOLVED): {Role.AGENT, Role.ADMIN},
    (TicketStatus.PENDING, TicketStatus.CLOSED): {Role.EMPLOYEE, Role.AGENT, Role.ADMIN},
    (TicketStatus.RESOLVED, TicketStatus.CLOSED): {Role.EMPLOYEE, Role.AGENT, Role.ADMIN},
    (TicketStatus.RESOLVED, TicketStatus.OPEN): {Role.EMPLOYEE, Role.AGENT, Role.ADMIN},
    (TicketStatus.CLOSED, TicketStatus.OPEN): {Role.ADMIN},  # Admin ONLY
}


class TicketService:
    """Business service for ticket CRUD, transitions, classification, priority, and assignment."""

    def __init__(
        self,
        ticket_repo: TicketRepository | None = None,
        category_repo: CategoryRepository | None = None,
        user_repo: UserRepository | None = None,
        comment_repo: CommentRepository | None = None,
        history_repo: HistoryRepository | None = None,
        auth_service: AuthService | None = None,
    ) -> None:
        self._ticket_repo = ticket_repo or TicketRepository()
        self._category_repo = category_repo or CategoryRepository()
        self._user_repo = user_repo or UserRepository()
        self._comment_repo = comment_repo or CommentRepository()
        self._history_repo = history_repo or HistoryRepository()
        self._auth = auth_service or AuthService(self._user_repo)

    def create_ticket(
        self, conn: sqlite3.Connection, actor: ActorContext | None, payload: TicketCreate
    ) -> TicketDTO:
        """Create a new Open ticket in an active category (FR-009, FR-019)."""
        verified = self._auth.verify_active_actor(conn, actor)
        category = self._category_repo.get_by_id(conn, payload.category_id)
        if category is None or not category.is_active:
            raise BusinessRuleError("Selected category does not exist or is disabled.")

        return self._ticket_repo.create_ticket(
            conn,
            title=payload.title,
            description=payload.description,
            category_id=payload.category_id,
            priority=payload.priority,
            created_by=verified.id,
            now=utc_now_iso(),
        )

    def get_ticket(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id_or_key: int | str,
    ) -> TicketDetailDTO:
        """Fetch ticket details with role-filtered comments and audit history (FR-010)."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id_or_key(conn, ticket_id_or_key)
        if ticket is None:
            raise NotFoundError("Ticket not found.")
        if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
            raise AuthorizationError("You can only view your own tickets.")

        include_internal = verified.role in (Role.AGENT, Role.ADMIN)
        comments = self._comment_repo.list_by_ticket(
            conn, ticket.id, include_internal=include_internal
        )
        history = self._history_repo.list_by_ticket(conn, ticket.id)
        return TicketDetailDTO(ticket=ticket, comments=comments, history=history)

    def list_tickets(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        filters: TicketFilter | None = None,
    ) -> tuple[list[TicketDTO], int]:
        """List and count tickets scoped by role, search, filters, sort, and pagination (FR-011)."""
        verified = self._auth.verify_active_actor(conn, actor)
        effective_filters = filters or TicketFilter()
        created_by_only = verified.id if verified.role == Role.EMPLOYEE else None
        items = self._ticket_repo.list_tickets(
            conn, effective_filters, created_by_only=created_by_only
        )
        total = self._ticket_repo.count_tickets(
            conn, effective_filters, created_by_only=created_by_only
        )
        return items, total

    def edit_ticket_text(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
        payload: TicketEdit,
    ) -> TicketDTO:
        """Edit ticket title/description: Employee (own Open only) or Admin; Agent forbidden (FR-012)."""
        verified = self._auth.verify_active_actor(conn, actor)
        if verified.role == Role.AGENT:
            raise AuthorizationError("IT Support Agents cannot edit ticket title or description.")

        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        if verified.role == Role.EMPLOYEE:
            if ticket.created_by != verified.id:
                raise AuthorizationError("You can only edit your own tickets.")
            if ticket.status != TicketStatus.OPEN:
                raise BusinessRuleError("Employees can only edit tickets while status is Open.")

        updates: dict[str, object] = {}
        audits: list[tuple[str, str | None, str | None]] = []
        if payload.title is not None and payload.title != ticket.title:
            updates["title"] = payload.title
            audits.append(("title", ticket.title, payload.title))
        if payload.description is not None and payload.description != ticket.description:
            updates["description"] = payload.description
            audits.append(("description", ticket.description, payload.description))

        if not updates:
            return ticket

        return self._ticket_repo.update_ticket_with_audit(
            conn,
            ticket_id,
            updates=updates,
            audit_entries=audits,
            changed_by=verified.id,
            now=utc_now_iso(),
        )

    def transition_status(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
        payload: TransitionRequest,
    ) -> TicketDTO:
        """Execute one of the 12 approved status transitions with role, ownership & rule checks."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        transition_key = (ticket.status, payload.next_status)
        allowed_roles = _APPROVED_TRANSITIONS.get(transition_key)
        if allowed_roles is None:
            raise BusinessRuleError(
                f"Transition from '{ticket.status.value}' to '{payload.next_status.value}' is not allowed."
            )

        if verified.role not in allowed_roles:
            raise AuthorizationError(
                f"Role '{verified.role.value}' cannot perform transition "
                f"'{ticket.status.value} -> {payload.next_status.value}'."
            )

        if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
            raise AuthorizationError("You can only transition your own tickets.")

        now = utc_now_iso()
        updates: dict[str, object] = {"status": payload.next_status.value}
        audits: list[tuple[str, str | None, str | None]] = [
            ("status", ticket.status.value, payload.next_status.value)
        ]
        extra_comment: tuple[str, bool] | None = None

        if payload.next_status == TicketStatus.RESOLVED:
            note = (payload.resolution_note or "").strip()
            if not note:
                raise BusinessRuleError("A non-empty resolution note is required to resolve a ticket.")
            updates["resolution_note"] = note
            updates["resolved_at"] = now
            audits.append(("resolution_note", ticket.resolution_note, note))

        elif transition_key in {
            (TicketStatus.OPEN, TicketStatus.PENDING),
            (TicketStatus.RESOLVED, TicketStatus.OPEN),
        }:
            comment = (payload.comment_body or "").strip()
            if not comment:
                raise BusinessRuleError(
                    f"A public comment is required for '{ticket.status.value} -> {payload.next_status.value}'."
                )
            extra_comment = (comment, False)

        if transition_key == (TicketStatus.RESOLVED, TicketStatus.OPEN):
            updates["resolved_at"] = None
        elif transition_key == (TicketStatus.CLOSED, TicketStatus.OPEN):
            # DEC-015: Admin-only Closed -> Open clears both closed_at and resolved_at.
            updates["closed_at"] = None
            updates["resolved_at"] = None
        elif payload.next_status == TicketStatus.CLOSED:
            updates["closed_at"] = now

        return self._ticket_repo.update_ticket_with_audit(
            conn,
            ticket_id,
            updates=updates,
            audit_entries=audits,
            changed_by=verified.id,
            now=now,
            extra_comment=extra_comment,
        )

    def update_category(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
        category_id: int,
    ) -> TicketDTO:
        """Update ticket category (IT Support Agent or Admin only, active category required)."""
        verified = self._auth.require_roles(conn, actor, (Role.AGENT, Role.ADMIN))
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        category = self._category_repo.get_by_id(conn, category_id)
        if category is None or not category.is_active:
            raise BusinessRuleError("Selected category does not exist or is disabled.")

        if ticket.category_id == category_id:
            return ticket

        return self._ticket_repo.update_ticket_with_audit(
            conn,
            ticket_id,
            updates={"category_id": category_id},
            audit_entries=[("category", ticket.category_name, category.name)],
            changed_by=verified.id,
            now=utc_now_iso(),
        )

    def update_priority(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
        priority: Priority,
    ) -> TicketDTO:
        """Update ticket priority (IT Support Agent or Admin only)."""
        verified = self._auth.require_roles(conn, actor, (Role.AGENT, Role.ADMIN))
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        if ticket.priority == priority:
            return ticket

        return self._ticket_repo.update_ticket_with_audit(
            conn,
            ticket_id,
            updates={"priority": priority.value},
            audit_entries=[("priority", ticket.priority.value, priority.value)],
            changed_by=verified.id,
            now=utc_now_iso(),
        )

    def list_assignable_users(
        self, conn: sqlite3.Connection, actor: ActorContext | None
    ) -> list[UserPublicDTO]:
        """Return active Agents and Admins eligible for ticket assignment (Agent/Admin only)."""
        self._auth.require_roles(conn, actor, (Role.AGENT, Role.ADMIN))
        return [
            u
            for u in self._user_repo.list_users(conn)
            if u.is_active and u.role in (Role.AGENT, Role.ADMIN)
        ]

    def self_assign_ticket(
        self, conn: sqlite3.Connection, actor: ActorContext | None, ticket_id: int
    ) -> TicketDTO:
        """Assign a ticket to the calling active Agent or Admin (FR-021)."""
        verified = self._auth.require_roles(conn, actor, (Role.AGENT, Role.ADMIN))
        return self.assign_ticket(conn, verified, ticket_id, verified.id)

    def assign_ticket(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
        assignee_id: int | None,
    ) -> TicketDTO:
        """Assign/reassign ticket to an active Agent/Admin, or unassign (None) (FR-022)."""
        verified = self._auth.require_roles(conn, actor, (Role.AGENT, Role.ADMIN))
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        new_assignee_name: str | None = None
        if assignee_id is not None:
            target_user = self._user_repo.get_by_id(conn, assignee_id)
            if target_user is None or not target_user.is_active:
                raise BusinessRuleError("Assignee must be an active user.")
            if target_user.role not in (Role.AGENT, Role.ADMIN):
                raise BusinessRuleError("Tickets can only be assigned to IT Support Agents or Admins.")
            new_assignee_name = target_user.username

        if ticket.assigned_to == assignee_id:
            return ticket

        return self._ticket_repo.update_ticket_with_audit(
            conn,
            ticket_id,
            updates={"assigned_to": assignee_id},
            audit_entries=[("assigned_to", ticket.assigned_to_username, new_assignee_name)],
            changed_by=verified.id,
            now=utc_now_iso(),
        )
