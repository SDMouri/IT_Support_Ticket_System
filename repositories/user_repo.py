"""Parameterized SQLite repository for users and persistent login lockouts."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from schemas.enums import Role
from schemas.user import UserPublicDTO
from utils.exceptions import ConflictError, DatabaseError, NotFoundError


@dataclass(frozen=True, slots=True)
class UserAuthRecord:
    """Internal authentication record (used only inside AuthService)."""

    id: int
    username: str
    role: Role
    password_hash: str
    password_salt: str
    is_active: bool


@dataclass(frozen=True, slots=True)
class LoginLockoutRecord:
    """Persistent failed-login counter and lockout timestamp."""

    username: str
    failed_attempts: int
    locked_until: str | None
    updated_at: str


class UserRepository:
    """Data-access layer for users and login_lockouts tables."""

    @staticmethod
    def _row_to_public_dto(row: sqlite3.Row) -> UserPublicDTO:
        return UserPublicDTO(
            id=int(row["id"]),
            username=str(row["username"]),
            role=Role(row["role"]),
            is_active=bool(row["is_active"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def get_auth_record_by_username(
        self, conn: sqlite3.Connection, normalized_username: str
    ) -> UserAuthRecord | None:
        """Fetch authentication record by case-insensitive normalized username."""
        row = conn.execute(
            """
            SELECT id, username, role, password_hash, password_salt, is_active
            FROM users
            WHERE lower(username) = ?;
            """,
            (normalized_username.lower(),),
        ).fetchone()
        if row is None:
            return None
        return UserAuthRecord(
            id=int(row["id"]),
            username=str(row["username"]),
            role=Role(row["role"]),
            password_hash=str(row["password_hash"]),
            password_salt=str(row["password_salt"]),
            is_active=bool(row["is_active"]),
        )

    def get_by_id(self, conn: sqlite3.Connection, user_id: int) -> UserPublicDTO | None:
        """Fetch a safe UserPublicDTO by ID (never includes hashes or salts)."""
        row = conn.execute(
            """
            SELECT id, username, role, is_active, created_at, updated_at
            FROM users
            WHERE id = ?;
            """,
            (user_id,),
        ).fetchone()
        return self._row_to_public_dto(row) if row is not None else None

    def list_users(self, conn: sqlite3.Connection) -> list[UserPublicDTO]:
        """List all users ordered by username (never includes hashes or salts)."""
        rows = conn.execute(
            """
            SELECT id, username, role, is_active, created_at, updated_at
            FROM users
            ORDER BY lower(username) ASC;
            """
        ).fetchall()
        return [self._row_to_public_dto(row) for row in rows]

    def create_user(
        self,
        conn: sqlite3.Connection,
        *,
        username: str,
        role: Role,
        password_hash: str,
        password_salt: str,
        now: str,
    ) -> UserPublicDTO:
        """Insert a new user and return its safe public DTO."""
        existing = self.get_auth_record_by_username(conn, username)
        if existing is not None:
            raise ConflictError(f"Username '{username}' already exists.")
        try:
            cursor = conn.execute(
                """
                INSERT INTO users
                    (username, role, password_hash, password_salt, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?);
                """,
                (username, role.value, password_hash, password_salt, now, now),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise ConflictError(f"Username '{username}' already exists.") from exc
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to create user.") from exc

        created = self.get_by_id(conn, int(cursor.lastrowid))
        if created is None:
            raise DatabaseError("Created user could not be reloaded.")
        return created

    def update_role(
        self, conn: sqlite3.Connection, user_id: int, role: Role, now: str
    ) -> UserPublicDTO:
        """Update an existing user's role."""
        try:
            cursor = conn.execute(
                "UPDATE users SET role = ?, updated_at = ? WHERE id = ?;",
                (role.value, now, user_id),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to update user role.") from exc

        if cursor.rowcount == 0:
            raise NotFoundError(f"User ID {user_id} not found.")
        updated = self.get_by_id(conn, user_id)
        assert updated is not None
        return updated

    def set_active(
        self, conn: sqlite3.Connection, user_id: int, is_active: bool, now: str
    ) -> UserPublicDTO:
        """Activate or deactivate an existing user."""
        try:
            cursor = conn.execute(
                "UPDATE users SET is_active = ?, updated_at = ? WHERE id = ?;",
                (1 if is_active else 0, now, user_id),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to update user active status.") from exc

        if cursor.rowcount == 0:
            raise NotFoundError(f"User ID {user_id} not found.")
        updated = self.get_by_id(conn, user_id)
        assert updated is not None
        return updated

    def count_active_admins(self, conn: sqlite3.Connection) -> int:
        """Return count of currently active Admin users."""
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM users WHERE role = ? AND is_active = 1;",
            (Role.ADMIN.value,),
        ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def get_lockout(
        self, conn: sqlite3.Connection, normalized_username: str
    ) -> LoginLockoutRecord | None:
        """Return persistent lockout record for a normalized username."""
        row = conn.execute(
            """
            SELECT username, failed_attempts, locked_until, updated_at
            FROM login_lockouts
            WHERE username = ?;
            """,
            (normalized_username,),
        ).fetchone()
        if row is None:
            return None
        return LoginLockoutRecord(
            username=str(row["username"]),
            failed_attempts=int(row["failed_attempts"]),
            locked_until=str(row["locked_until"]) if row["locked_until"] is not None else None,
            updated_at=str(row["updated_at"]),
        )

    def upsert_lockout(
        self,
        conn: sqlite3.Connection,
        *,
        normalized_username: str,
        failed_attempts: int,
        locked_until: str | None,
        now: str,
    ) -> None:
        """Persist failed login attempt count and optional lockout timestamp."""
        conn.execute(
            """
            INSERT INTO login_lockouts (username, failed_attempts, locked_until, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                failed_attempts = excluded.failed_attempts,
                locked_until    = excluded.locked_until,
                updated_at      = excluded.updated_at;
            """,
            (normalized_username, failed_attempts, locked_until, now),
        )
        conn.commit()

    def reset_lockout(self, conn: sqlite3.Connection, normalized_username: str) -> None:
        """Clear failed-login attempts and lockout state on successful login."""
        conn.execute("DELETE FROM login_lockouts WHERE username = ?;", (normalized_username,))
        conn.commit()
