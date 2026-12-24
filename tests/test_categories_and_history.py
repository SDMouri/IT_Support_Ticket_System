"""Tests for CategoryService, HistoryService, and DEC-012/DEC-013 rules."""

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
from schemas.category import CategoryCreate, CategoryRename
from schemas.enums import Priority, Role
from schemas.ticket import TicketCreate
from services.category_service import CategoryService
from services.history_service import HistoryService
from services.ticket_service import TicketService
from utils.exceptions import AuthorizationError, BusinessRuleError, ConflictError
from utils.security import hash_password

PW = "correct horse battery staple"


def _setup(tmp_path: Path) -> tuple[sqlite3.Connection, ActorContext, ActorContext, ActorContext]:
    conn = get_connection(str(tmp_path / "cat_hist.db"))
    apply_migrations(conn)
    seed_default_categories(conn)
    repo = UserRepository()
    h, s = hash_password(PW, iterations=1_000)
    now = "2026-12-23T00:00:00Z"
    adm = repo.create_user(conn, username="admin1", role=Role.ADMIN, password_hash=h, password_salt=s, now=now)
    agt = repo.create_user(conn, username="agent1", role=Role.AGENT, password_hash=h, password_salt=s, now=now)
    emp = repo.create_user(conn, username="emp1", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    return (
        conn,
        ActorContext(id=adm.id, username=adm.username, role=Role.ADMIN),
        ActorContext(id=agt.id, username=agt.username, role=Role.AGENT),
        ActorContext(id=emp.id, username=emp.username, role=Role.EMPLOYEE),
    )


def test_category_bounds_and_case_insensitive_uniqueness(tmp_path: Path) -> None:
    conn, adm, agt, emp = _setup(tmp_path)
    try:
        cat_svc = CategoryService()
        assert len(cat_svc.list_categories(conn, emp, active_only=True)) == 6

        with pytest.raises(PydanticValidationError):
            CategoryCreate(name="A")
        with pytest.raises(PydanticValidationError):
            CategoryCreate(name="A" * 51)

        with pytest.raises(AuthorizationError):
            cat_svc.create_category(conn, agt, CategoryCreate(name="Printers"))
        with pytest.raises(AuthorizationError):
            cat_svc.create_category(conn, emp, CategoryCreate(name="Printers"))

        # Case-insensitive duplicate of default 'Network' rejected
        with pytest.raises(ConflictError):
            cat_svc.create_category(conn, adm, CategoryCreate(name="  network  "))

        created = cat_svc.create_category(conn, adm, CategoryCreate(name="Printers"))
        renamed = cat_svc.rename_category(conn, adm, created.id, CategoryRename(name="Office Printers"))
        assert renamed.name == "Office Printers"
    finally:
        conn.close()


def test_disabled_category_blocked_for_new_tickets_but_historical_preserved(tmp_path: Path) -> None:
    conn, adm, _, emp = _setup(tmp_path)
    try:
        cat_svc = CategoryService()
        tkt_svc = TicketService()
        cats = cat_svc.list_categories(conn, adm, active_only=True)
        network_id = next(c.id for c in cats if c.name == "Network")

        t = tkt_svc.create_ticket(
            conn,
            emp,
            TicketCreate(
                title="VPN down",
                description="Cannot reach corporate VPN gateway.",
                category_id=network_id,
                priority=Priority.HIGH,
            ),
        )

        cat_svc.set_category_active(conn, adm, network_id, False)
        with pytest.raises(BusinessRuleError, match="disabled"):
            tkt_svc.create_ticket(
                conn,
                emp,
                TicketCreate(
                    title="Another VPN issue",
                    description="Still cannot connect to VPN.",
                    category_id=network_id,
                ),
            )

        # Historical ticket remains readable with category name intact (EXC-008)
        detail = tkt_svc.get_ticket(conn, emp, t.id)
        assert detail.ticket.category_name == "Network"
    finally:
        conn.close()


def test_history_chronological_order_and_employee_isolation(tmp_path: Path) -> None:
    conn, adm, agt, emp1 = _setup(tmp_path)
    try:
        repo = UserRepository()
        h, s = hash_password(PW, iterations=1_000)
        emp2_dto = repo.create_user(
            conn, username="emp2", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now="2026-12-23T00:00:00Z"
        )
        emp2 = ActorContext(id=emp2_dto.id, username=emp2_dto.username, role=Role.EMPLOYEE)

        tkt_svc = TicketService()
        hist_svc = HistoryService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Laptop issue", description="Screen flickers on wake.", category_id=1),
        )
        tkt_svc.update_priority(conn, agt, t.id, Priority.CRITICAL)

        entries = hist_svc.list_ticket_history(conn, emp1, t.id)
        assert [e.field_name for e in entries] == ["created", "priority"]
        assert entries[0].changed_at <= entries[1].changed_at

        with pytest.raises(AuthorizationError):
            hist_svc.list_ticket_history(conn, emp2, t.id)
        assert len(hist_svc.list_ticket_history(conn, adm, t.id)) == 2
    finally:
        conn.close()
