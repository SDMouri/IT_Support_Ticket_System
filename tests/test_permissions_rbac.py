"""Dedicated security, SQL-injection resistance, and server-side RBAC tests (TEST_PLAN Cat. 4)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from config.settings import AppConfig
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext, LoginRequest
from schemas.category import CategoryCreate
from schemas.comment import CommentCreate
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import TicketCreate, TicketFilter, TransitionRequest
from services.auth_service import AuthService
from services.category_service import CategoryService
from services.comment_service import CommentService
from services.ticket_service import TicketService
from utils.exceptions import AuthenticationError, AuthorizationError
from utils.security import hash_password

PW = "correct horse battery staple"


def _setup(
    tmp_path: Path,
) -> tuple[sqlite3.Connection, AppConfig, ActorContext, ActorContext, ActorContext, ActorContext]:
    cfg = AppConfig.from_env(
        {"APP_ENV": "testing", "DB_PATH": str(tmp_path / "rbac.db"), "PBKDF2_ITERATIONS": "1000"},
        load_env_file=False,
    )
    conn = get_connection(cfg.db_path)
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
        cfg,
        ActorContext(id=adm.id, username=adm.username, role=Role.ADMIN),
        ActorContext(id=agt.id, username=agt.username, role=Role.AGENT),
        ActorContext(id=emp1.id, username=emp1.username, role=Role.EMPLOYEE),
        ActorContext(id=emp2.id, username=emp2.username, role=Role.EMPLOYEE),
    )


def test_employee_blocked_from_agent_and_admin_ticket_operations(tmp_path: Path) -> None:
    conn, _, _, agt, emp1, emp2 = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Laptop battery", description="Battery drains in 20 minutes.", category_id=1),
        )

        # Employee blocked from classification, priority, assignment, assignable list, and category mgmt
        with pytest.raises(AuthorizationError):
            tkt_svc.update_category(conn, emp1, t.id, 2)
        with pytest.raises(AuthorizationError):
            tkt_svc.update_priority(conn, emp1, t.id, Priority.CRITICAL)
        with pytest.raises(AuthorizationError):
            tkt_svc.self_assign_ticket(conn, emp1, t.id)
        with pytest.raises(AuthorizationError):
            tkt_svc.assign_ticket(conn, emp1, t.id, agt.id)
        with pytest.raises(AuthorizationError):
            tkt_svc.list_assignable_users(conn, emp1)
        with pytest.raises(AuthorizationError):
            CategoryService().create_category(conn, emp1, CategoryCreate(name="Facilities"))

        # emp2 blocked from emp1's ticket across get, comments, and transitions
        with pytest.raises(AuthorizationError):
            tkt_svc.get_ticket(conn, emp2, t.id)
        with pytest.raises(AuthorizationError):
            CommentService().list_comments(conn, emp2, t.id)
        with pytest.raises(AuthorizationError):
            tkt_svc.transition_status(conn, emp2, t.id, TransitionRequest(next_status=TicketStatus.CLOSED))
    finally:
        conn.close()


def test_list_assignable_users_returns_only_active_agents_and_admins(tmp_path: Path) -> None:
    conn, _, adm, agt, emp1, _ = _setup(tmp_path)
    try:
        assignable = TicketService().list_assignable_users(conn, agt)
        usernames = {u.username for u in assignable}
        assert usernames == {adm.username, agt.username}
        assert emp1.username not in usernames
    finally:
        conn.close()


def test_sql_injection_payloads_safely_parameterized(tmp_path: Path) -> None:
    conn, cfg, adm, _, emp1, _ = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Normal ticket", description="Safe normal ticket body.", category_id=1),
        )

        # SQL injection in keyword search returns 0 matches without error or table drop
        items, total = tkt_svc.list_tickets(
            conn, adm, TicketFilter(keyword="'; DROP TABLE tickets; --")
        )
        assert items == []
        assert total == 0

        # SQL injection in login username fails cleanly
        with pytest.raises(AuthenticationError):
            AuthService().login(
                conn,
                LoginRequest(username="admin1' OR '1'='1", password="wrong password long enough"),
                cfg,
            )

        # Verify tickets table still intact
        all_items, all_total = tkt_svc.list_tickets(conn, adm)
        assert all_total == 1
        assert len(all_items) == 1
    finally:
        conn.close()
