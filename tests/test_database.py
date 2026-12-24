"""Tests for SQLite connection, migrations, constraints, and seeding (NFR-003, NFR-012)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from database.connection import get_connection, transaction
from database.migrator import apply_migrations
from database.seed import DEFAULT_CATEGORIES, seed_default_categories, seed_users_if_missing
from utils.time_utils import utc_now_iso


def _setup_db(tmp_path: Path) -> sqlite3.Connection:
    conn = get_connection(str(tmp_path / "test.db"))
    apply_migrations(conn)
    return conn


def test_foreign_keys_enabled_on_every_connection(tmp_path: Path) -> None:
    conn = get_connection(str(tmp_path / "fk.db"))
    try:
        fk = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert fk == 1
    finally:
        conn.close()


def test_migrations_create_tables_indexes_and_are_idempotent(tmp_path: Path) -> None:
    conn = _setup_db(tmp_path)
    try:
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence';"
            )
        }
        assert tables == {
            "schema_migrations",
            "users",
            "categories",
            "tickets",
            "comments",
            "ticket_history",
            "login_lockouts",
            "ai_suggestions",
        }
        indexes = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%';"
            )
        }
        assert indexes == {
            "idx_tickets_created_by",
            "idx_tickets_assigned_to",
            "idx_tickets_status_priority",
            "idx_tickets_category_id",
            "idx_comments_ticket_internal",
            "idx_history_ticket_changed_at",
            "idx_ai_suggestions_ticket_created",
        }
        second_run = apply_migrations(conn)
        assert second_run == []
    finally:
        conn.close()


def test_seed_default_categories_and_users_idempotent(tmp_path: Path) -> None:
    conn = _setup_db(tmp_path)
    try:
        assert seed_default_categories(conn) == 6
        assert seed_default_categories(conn) == 0
        cats = tuple(r[0] for r in conn.execute("SELECT name FROM categories ORDER BY id;"))
        assert cats == DEFAULT_CATEGORIES

        users = [("emp1", "Employee", "pass1"), ("agent1", "IT Support Agent", "pass2")]
        assert seed_users_if_missing(conn, users) == 2
        assert seed_users_if_missing(conn, users) == 0
    finally:
        conn.close()


def test_check_constraints_and_fk_restrict(tmp_path: Path) -> None:
    conn = _setup_db(tmp_path)
    try:
        seed_default_categories(conn)
        seed_users_if_missing(conn, [("emp1", "Employee", "pass1")])
        now = utc_now_iso()

        # All 7 approved statuses should be accepted by CHECK constraint
        for idx, status in enumerate(
            ("Open", "Assigned", "In Progress", "Pending", "Resolved", "Closed", "Reopened"),
            start=1,
        ):
            conn.execute(
                """
                INSERT INTO tickets
                    (ticket_key, title, description, category_id, priority, status, created_by, created_at, updated_at)
                VALUES (?, ?, ?, 1, 'Medium', ?, 1, ?, ?);
                """,
                (f"TKT-{idx:04d}", "Valid Title", "Valid description with enough chars.", status, now, now),
            )
        conn.commit()

        # Invalid status rejected
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO tickets
                    (ticket_key, title, description, category_id, priority, status, created_by, created_at, updated_at)
                VALUES ('TKT-9999', 'Valid Title', 'Valid description with enough chars.', 1, 'Medium', 'Unknown', 1, ?, ?);
                """,
                (now, now),
            )

        # ON DELETE RESTRICT prevents deleting a referenced category
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM categories WHERE id = 1;")
    finally:
        conn.close()


def test_transaction_rolls_back_on_error(tmp_path: Path) -> None:
    conn = _setup_db(tmp_path)
    try:
        now = utc_now_iso()
        with pytest.raises(RuntimeError):
            with transaction(conn):
                conn.execute(
                    "INSERT INTO categories (name, is_active, created_at, updated_at) VALUES ('Temp', 1, ?, ?);",
                    (now, now),
                )
                raise RuntimeError("Simulated failure")

        row = conn.execute("SELECT name FROM categories WHERE name = 'Temp';").fetchone()
        assert row is None
    finally:
        conn.close()
