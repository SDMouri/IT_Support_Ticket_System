"""Phase 12 tests for DashboardService: SQL aggregations, role visibility, & scope boundary."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import TicketCreate, TransitionRequest
from schemas.user import UserActiveUpdate
from services.dashboard_service import DashboardService
from services.ticket_service import TicketService
from services.user_service import UserService
from utils.exceptions import AuthenticationError
from utils.security import hash_password

PW = "correct horse battery staple"


def _setup(
    tmp_path: Path,
) -> tuple[sqlite3.Connection, ActorContext, ActorContext, ActorContext, ActorContext]:
    conn = get_connection(str(tmp_path / "dashboard.db"))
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


def test_dashboard_empty_database_returns_zero_for_all_statuses_and_priorities(
    tmp_path: Path,
) -> None:
    conn, adm, agt, emp1, _ = _setup(tmp_path)
    try:
        dash = DashboardService()
        for actor in (adm, agt, emp1):
            summary = dash.get_summary_counts(conn, actor)
            assert summary.total == 0
            assert set(summary.by_status.keys()) == {s.value for s in TicketStatus}
            assert set(summary.by_priority.keys()) == {p.value for p in Priority}
            assert all(v == 0 for v in summary.by_status.values())
            assert all(v == 0 for v in summary.by_priority.values())
    finally:
        conn.close()


def test_dashboard_role_scoping_and_updates_across_statuses_and_priorities(
    tmp_path: Path,
) -> None:
    conn, adm, agt, emp1, emp2 = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        dash = DashboardService()

        # emp1 creates 2 tickets (Low, Critical), emp2 creates 1 ticket (High)
        t1 = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Mouse broken", description="Left click stopped working.", category_id=1, priority=Priority.LOW),
        )
        t2 = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="VPN outage", description="Cannot connect to corporate VPN.", category_id=3, priority=Priority.CRITICAL),
        )
        t3 = tkt_svc.create_ticket(
            conn,
            emp2,
            TicketCreate(title="Email bounce", description="External emails bouncing back.", category_id=5, priority=Priority.HIGH),
        )

        # Agent moves t2 -> In Progress -> Resolved, and t3 -> Pending
        tkt_svc.transition_status(conn, agt, t2.id, TransitionRequest(next_status=TicketStatus.IN_PROGRESS))
        tkt_svc.transition_status(
            conn,
            agt,
            t2.id,
            TransitionRequest(next_status=TicketStatus.RESOLVED, resolution_note="Restarted VPN concentrator."),
        )
        tkt_svc.transition_status(
            conn,
            agt,
            t3.id,
            TransitionRequest(next_status=TicketStatus.PENDING, comment_body="Which recipient domain?"),
        )
        tkt_svc.update_priority(conn, agt, t1.id, Priority.MEDIUM)

        # Employee 1 sees ONLY their 2 tickets
        emp1_sum = dash.get_summary_counts(conn, emp1)
        assert emp1_sum.total == 2
        assert emp1_sum.by_status["Open"] == 1
        assert emp1_sum.by_status["Resolved"] == 1
        assert emp1_sum.by_status["Pending"] == 0
        assert emp1_sum.by_priority["Medium"] == 1
        assert emp1_sum.by_priority["Critical"] == 1
        assert emp1_sum.by_priority["High"] == 0

        # Employee 2 sees ONLY their 1 ticket
        emp2_sum = dash.get_summary_counts(conn, emp2)
        assert emp2_sum.total == 1
        assert emp2_sum.by_status["Pending"] == 1
        assert emp2_sum.by_priority["High"] == 1

        # Agent & Admin see ALL 3 tickets
        for privileged in (agt, adm):
            team_sum = dash.get_summary_counts(conn, privileged)
            assert team_sum.total == 3
            assert team_sum.by_status["Open"] == 1
            assert team_sum.by_status["Resolved"] == 1
            assert team_sum.by_status["Pending"] == 1
            assert team_sum.by_priority["Medium"] == 1
            assert team_sum.by_priority["High"] == 1
            assert team_sum.by_priority["Critical"] == 1
    finally:
        conn.close()


def test_dashboard_rejects_unauthenticated_or_inactive_actor_and_has_no_exports(
    tmp_path: Path,
) -> None:
    conn, adm, _, emp1, _ = _setup(tmp_path)
    try:
        dash = DashboardService()
        with pytest.raises(AuthenticationError):
            dash.get_summary_counts(conn, None)

        UserService().set_user_active(conn, adm, emp1.id, UserActiveUpdate(is_active=False))
        with pytest.raises(AuthenticationError):
            dash.get_summary_counts(conn, emp1)

        # FR-030 / DEC-006: no CSV or PDF export methods exist
        export_attrs = [a for a in dir(dash) if "csv" in a.lower() or "pdf" in a.lower() or "export" in a.lower()]
        assert export_attrs == []
    finally:
        conn.close()
