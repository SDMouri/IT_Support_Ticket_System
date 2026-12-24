"""Tests for TicketService: CRUD, pagination, RBAC, 12 approved transitions, DEC-012..015."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from pydantic import ValidationError as PydanticValidationError

from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import TicketCreate, TicketEdit, TicketFilter, TransitionRequest
from services.ticket_service import TicketService
from utils.exceptions import AuthorizationError, BusinessRuleError
from utils.security import hash_password

PW = "correct horse battery staple"


def _setup(
    tmp_path: Path,
) -> tuple[sqlite3.Connection, ActorContext, ActorContext, ActorContext, ActorContext]:
    conn = get_connection(str(tmp_path / "tickets.db"))
    apply_migrations(conn)
    seed_default_categories(conn)
    repo = UserRepository()
    h, s = hash_password(PW, iterations=1_000)
    now = "2026-12-23T00:00:00Z"
    adm = repo.create_user(conn, username="admin1", role=Role.ADMIN, password_hash=h, password_salt=s, now=now)
    agt = repo.create_user(conn, username="agent1", role=Role.AGENT, password_hash=h, password_salt=s, now=now)
    emp1 = repo.create_user(conn, username="emp1", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    emp2 = repo.create_user(conn, username="emp2", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    return (
        conn,
        ActorContext(id=adm.id, username=adm.username, role=Role.ADMIN),
        ActorContext(id=agt.id, username=agt.username, role=Role.AGENT),
        ActorContext(id=emp1.id, username=emp1.username, role=Role.EMPLOYEE),
        ActorContext(id=emp2.id, username=emp2.username, role=Role.EMPLOYEE),
    )


def test_create_get_list_pagination_and_employee_isolation(tmp_path: Path) -> None:
    conn, _, agt, emp1, emp2 = _setup(tmp_path)
    try:
        svc = TicketService()
        for i in range(25):
            svc.create_ticket(
                conn,
                emp1,
                TicketCreate(
                    title=f"Ticket {i:02d}",
                    description=f"Detailed issue description number {i:02d}.",
                    category_id=1,
                ),
            )
        t_other = svc.create_ticket(
            conn,
            emp2,
            TicketCreate(title="Emp2 issue", description="Belongs to emp2 only.", category_id=2),
        )

        # Default pagination = 20 (DEC-013)
        page1, total1 = svc.list_tickets(conn, emp1)
        assert total1 == 25
        assert len(page1) == 20
        assert page1[0].ticket_key == "TKT-0025"  # updated_at DESC / latest ID first

        page2, total2 = svc.list_tickets(conn, emp1, TicketFilter(limit=20, offset=20))
        assert total2 == 25
        assert len(page2) == 5

        # Employee cannot view other employee's ticket
        with pytest.raises(AuthorizationError):
            svc.get_ticket(conn, emp1, t_other.ticket_key)

        # Agent sees all 26 tickets
        _, total_agt = svc.list_tickets(conn, agt)
        assert total_agt == 26
    finally:
        conn.close()


def test_edit_rules_and_assignment_rules(tmp_path: Path) -> None:
    conn, adm, agt, emp1, emp2 = _setup(tmp_path)
    try:
        svc = TicketService()
        t = svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Initial Title", description="Initial description text.", category_id=1),
        )

        # Employee edits own Open ticket
        edited = svc.edit_ticket_text(conn, emp1, t.id, TicketEdit(title="Updated Title"))
        assert edited.title == "Updated Title"

        # Other employee & Agent cannot edit
        with pytest.raises(AuthorizationError):
            svc.edit_ticket_text(conn, emp2, t.id, TicketEdit(title="Hacked Title"))
        with pytest.raises(AuthorizationError):
            svc.edit_ticket_text(conn, agt, t.id, TicketEdit(title="Agent Edit"))

        # Self-assign & assign to Employee blocked (EXC-007)
        assigned = svc.self_assign_ticket(conn, agt, t.id)
        assert assigned.assigned_to == agt.id
        with pytest.raises(BusinessRuleError, match="Agents or Admins"):
            svc.assign_ticket(conn, agt, t.id, emp1.id)

        # Move to In Progress -> Employee can no longer edit, Admin still can
        svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.IN_PROGRESS))
        with pytest.raises(BusinessRuleError, match="Open"):
            svc.edit_ticket_text(conn, emp1, t.id, TicketEdit(title="Too Late"))
        adm_edited = svc.edit_ticket_text(conn, adm, t.id, TicketEdit(title="Admin Edit"))
        assert adm_edited.title == "Admin Edit"
    finally:
        conn.close()


def test_approved_12_transitions_and_disallowed_jumps(tmp_path: Path) -> None:
    conn, adm, agt, emp1, _ = _setup(tmp_path)
    try:
        svc = TicketService()
        t = svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Email sync broken", description="Outlook fails to sync inbox.", category_id=5),
        )

        # Agent CANNOT do Open -> Closed
        with pytest.raises(AuthorizationError):
            svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.CLOSED))

        # Invalid jump Open -> Resolved rejected (EXC-006)
        with pytest.raises(BusinessRuleError):
            svc.transition_status(
                conn,
                agt,
                t.id,
                TransitionRequest(next_status=TicketStatus.RESOLVED, resolution_note="Fixed"),
            )

        # Unapproved PBC-013 statuses (Assigned / Reopened) rejected
        with pytest.raises(BusinessRuleError):
            svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.ASSIGNED))

        # Open -> Pending requires public comment
        with pytest.raises(BusinessRuleError, match="public comment"):
            svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.PENDING))
        t = svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.PENDING, comment_body="Please share screenshot."),
        )
        assert t.status == TicketStatus.PENDING

        # Pending -> In Progress (explicit by Employee per DEC-014)
        t = svc.transition_status(conn, emp1, t.id, TransitionRequest(next_status=TicketStatus.IN_PROGRESS))
        assert t.status == TicketStatus.IN_PROGRESS

        # In Progress -> Resolved requires resolution_note (1-2000 chars)
        with pytest.raises(BusinessRuleError, match="resolution note"):
            svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.RESOLVED))
        with pytest.raises(PydanticValidationError):
            TransitionRequest(next_status=TicketStatus.RESOLVED, resolution_note="x" * 2001)

        t = svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.RESOLVED, resolution_note="Reset OAuth token."),
        )
        assert t.status == TicketStatus.RESOLVED
        assert t.resolved_at is not None

        # Resolved -> Open requires comment & clears resolved_at
        with pytest.raises(BusinessRuleError, match="public comment"):
            svc.transition_status(conn, emp1, t.id, TransitionRequest(next_status=TicketStatus.OPEN))
        t = svc.transition_status(
            conn,
            emp1,
            t.id,
            TransitionRequest(next_status=TicketStatus.OPEN, comment_body="Issue came back today."),
        )
        assert t.status == TicketStatus.OPEN
        assert t.resolved_at is None

        # Re-resolve then close, then test Closed -> Open (Admin only, clears both timestamps per DEC-015)
        t = svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.IN_PROGRESS))
        t = svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.RESOLVED, resolution_note="Applied permanent patch."),
        )
        t = svc.transition_status(conn, emp1, t.id, TransitionRequest(next_status=TicketStatus.CLOSED))
        assert t.status == TicketStatus.CLOSED
        assert t.closed_at is not None
        assert t.resolved_at is not None

        # Non-Admin cannot reopen Closed (EXC-005)
        with pytest.raises(AuthorizationError):
            svc.transition_status(conn, agt, t.id, TransitionRequest(next_status=TicketStatus.OPEN))
        with pytest.raises(AuthorizationError):
            svc.transition_status(conn, emp1, t.id, TransitionRequest(next_status=TicketStatus.OPEN))

        # Admin reopens Closed -> Open and clears BOTH closed_at and resolved_at (DEC-015)
        reopened = svc.transition_status(conn, adm, t.id, TransitionRequest(next_status=TicketStatus.OPEN))
        assert reopened.status == TicketStatus.OPEN
        assert reopened.closed_at is None
        assert reopened.resolved_at is None

        # Employee can cancel own Open ticket (Open -> Closed)
        t2 = svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Duplicate ticket", description="Created by mistake.", category_id=6),
        )
        cancelled = svc.transition_status(conn, emp1, t2.id, TransitionRequest(next_status=TicketStatus.CLOSED))
        assert cancelled.status == TicketStatus.CLOSED
    finally:
        conn.close()
