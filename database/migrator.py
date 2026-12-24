"""Numbered, idempotent SQL migration runner tracked in schema_migrations."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from utils.time_utils import utc_now_iso

logger = logging.getLogger("it_support.migrator")

DEFAULT_MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def ensure_migrations_table(conn: sqlite3.Connection) -> None:
    """Create the schema_migrations tracking table if missing."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version    TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL
        );
        """
    )
    conn.commit()


def get_applied_migrations(conn: sqlite3.Connection) -> set[str]:
    """Return the set of already-applied migration version names."""
    rows = conn.execute("SELECT version FROM schema_migrations;").fetchall()
    return {row["version"] for row in rows}


def apply_migrations(
    conn: sqlite3.Connection,
    migrations_dir: Path | None = None,
) -> list[str]:
    """Apply pending numbered .sql migrations in filename order and return applied versions."""
    directory = migrations_dir or DEFAULT_MIGRATIONS_DIR
    ensure_migrations_table(conn)
    applied = get_applied_migrations(conn)

    sql_files = sorted(directory.glob("*.sql"))
    newly_applied: list[str] = []

    for sql_file in sql_files:
        version = sql_file.stem
        if version in applied:
            continue

        sql_script = sql_file.read_text(encoding="utf-8")
        try:
            conn.executescript(sql_script)
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?);",
                (version, utc_now_iso()),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

        newly_applied.append(version)
        logger.info("Applied database migration: %s", version)

    return newly_applied
