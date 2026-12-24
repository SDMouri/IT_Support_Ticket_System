"""Idempotent database seeding for approved default categories and starter accounts."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence

from utils.security import hash_password
from utils.time_utils import utc_now_iso

DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Hardware",
    "Software",
    "Network",
    "Access Management",
    "Email",
    "Other",
)


def seed_default_categories(conn: sqlite3.Connection) -> int:
    """Idempotently insert the 6 approved default categories and return rows inserted."""
    now = utc_now_iso()
    inserted = 0
    for name in DEFAULT_CATEGORIES:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO categories (name, is_active, created_at, updated_at)
            VALUES (?, 1, ?, ?);
            """,
            (name, now, now),
        )
        inserted += cursor.rowcount
    conn.commit()
    return inserted


def seed_users_if_missing(
    conn: sqlite3.Connection,
    users: Sequence[tuple[str, str, str]],
    *,
    iterations: int = 600_000,
) -> int:
    """Idempotently insert (username, role, plaintext_password) tuples using salted PBKDF2 hashes."""
    now = utc_now_iso()
    inserted = 0
    for username, role, password in users:
        normalized_username = username.strip().lower()
        password_hash, password_salt = hash_password(password, iterations=iterations)
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO users
                (username, role, password_hash, password_salt, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?);
            """,
            (normalized_username, role, password_hash, password_salt, now, now),
        )
        inserted += cursor.rowcount
    conn.commit()
    return inserted
