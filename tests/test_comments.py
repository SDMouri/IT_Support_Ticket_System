"""Tests for CommentService: public vs internal notes, immutability, DEC-013, DEC-014."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext
from schemas.comment import CommentCreate
from schemas.enums import Role, TicketStatus
from schemas.ticket import TicketCreate, TransitionRequest
from services.comment_service import CommentService
from services.ticket_service import TicketService
from utils.exceptions import AuthorizationError
from utils.security import hash_password

PW = "correct horse battery staple"


def _setup(tmp_path: Path) -> tuple[sqlite3.Connection, ActorContext, ActorContext, ActorContext]:
    conn = get_connection(str(tmp_path / "comments.db"))
    apply_migrations(conn)
    seed_default_categories(conn)
    repo = UserRepository()
    h, s = hash_password(PW, iterations=1_000)
    now = "2026-12-23T00:00:00Z"
    agt = repo.create_user(conn, username="agent1", role=Role.AGENT, password_hash=h, password_salt=s, now=now)
    emp1 = repo.create_user(conn, username="emp1", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    emp2 = repo.create_user(conn, username="emp2", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    return (
        conn,
        ActorContext(id=agt.id, username=agt.username, role=Role.AGENT),
        ActorContext(id=emp1.id, username=emp1.username, role=Role.EMPLOYEE),
        ActorContext(id=emp2.id, username=emp2.username, role=Role.EMPLOYEE),
    )


def test_internal_notes_isolated_from_employees_and_ordered_asc(tmp_path: Path) -> None:
    conn, agt, emp1, emp2 = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        cmt_svc = CommentService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Printer offline", description="Floor 2 printer not responding.", category_id=1),
        )

        # Employee cannot create internal note (EXC-003) or comment on another's ticket (EXC-002)
        with pytest.raises(AuthorizationError):
            cmt_svc.add_comment(conn, emp1, t.id, CommentCreate(body="Sneaky internal", is_internal=True))
        with pytest.raises(AuthorizationError):
            cmt_svc.add_comment(conn, emp2, t.id, CommentCreate(body="Other emp reply", is_internal=False))

        c1 = cmt_svc.add_comment(conn, emp1, t.id, CommentCreate(body="First public", is_internal=False))
        c2 = cmt_svc.add_comment(conn, agt, t.id, CommentCreate(body="Secret IT note", is_internal=True))
        c3 = cmt_svc.add_comment(conn, agt, t.id, CommentCreate(body="Second public", is_internal=False))

        # Employee sees ONLY public comments in chronological order (created_at ASC)
        emp_view = cmt_svc.list_comments(conn, emp1, t.id)
        assert [c.id for c in emp_view] == [c1.id, c3.id]
        assert all(not c.is_internal for c in emp_view)

        # Agent sees all 3 in chronological order
        agt_view = cmt_svc.list_comments(conn, agt, t.id)
        assert [c.id for c in agt_view] == [c1.id, c2.id, c3.id]
    finally:
        conn.close()


def test_public_comment_does_not_auto_transition_pending_ticket(tmp_path: Path) -> None:
    conn, agt, emp1, _ = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        cmt_svc = CommentService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Need software", description="Install approved IDE package.", category_id=2),
        )
        tkt_svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.PENDING, comment_body="Which version?"),
        )

        # Employee posts public reply -> status MUST remain Pending (DEC-014)
        cmt_svc.add_comment(conn, emp1, t.id, CommentCreate(body="Version 2026.1 please.", is_internal=False))
        detail = tkt_svc.get_ticket(conn, emp1, t.id)
        assert detail.ticket.status == TicketStatus.PENDING
    finally:
        conn.close()
