"""Parameterized SQLite repository for ticket categories."""

from __future__ import annotations

import sqlite3

from schemas.category import CategoryDTO
from utils.exceptions import ConflictError, DatabaseError, NotFoundError


class CategoryRepository:
    """Data-access layer for categories table with case-insensitive uniqueness."""

    @staticmethod
    def _row_to_dto(row: sqlite3.Row) -> CategoryDTO:
        return CategoryDTO(
            id=int(row["id"]),
            name=str(row["name"]),
            is_active=bool(row["is_active"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def get_by_id(self, conn: sqlite3.Connection, category_id: int) -> CategoryDTO | None:
        """Return category by ID or None."""
        row = conn.execute(
            "SELECT id, name, is_active, created_at, updated_at FROM categories WHERE id = ?;",
            (category_id,),
        ).fetchone()
        return self._row_to_dto(row) if row is not None else None

    def get_by_name_ci(self, conn: sqlite3.Connection, name: str) -> CategoryDTO | None:
        """Return category matching name case-insensitively."""
        row = conn.execute(
            """
            SELECT id, name, is_active, created_at, updated_at
            FROM categories
            WHERE lower(name) = ?;
            """,
            (name.strip().lower(),),
        ).fetchone()
        return self._row_to_dto(row) if row is not None else None

    def list_categories(
        self, conn: sqlite3.Connection, *, active_only: bool = True
    ) -> list[CategoryDTO]:
        """List categories ordered alphabetically."""
        if active_only:
            rows = conn.execute(
                """
                SELECT id, name, is_active, created_at, updated_at
                FROM categories
                WHERE is_active = 1
                ORDER BY lower(name) ASC;
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, name, is_active, created_at, updated_at
                FROM categories
                ORDER BY lower(name) ASC;
                """
            ).fetchall()
        return [self._row_to_dto(r) for r in rows]

    def create_category(
        self, conn: sqlite3.Connection, *, name: str, now: str
    ) -> CategoryDTO:
        """Create a new category (case-insensitive unique)."""
        if self.get_by_name_ci(conn, name) is not None:
            raise ConflictError(f"Category '{name}' already exists.")
        try:
            cursor = conn.execute(
                """
                INSERT INTO categories (name, is_active, created_at, updated_at)
                VALUES (?, 1, ?, ?);
                """,
                (name.strip(), now, now),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise ConflictError(f"Category '{name}' already exists.") from exc
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to create category.") from exc

        created = self.get_by_id(conn, int(cursor.lastrowid))
        assert created is not None
        return created

    def rename_category(
        self, conn: sqlite3.Connection, category_id: int, *, name: str, now: str
    ) -> CategoryDTO:
        """Rename an existing category (case-insensitive unique)."""
        existing = self.get_by_name_ci(conn, name)
        if existing is not None and existing.id != category_id:
            raise ConflictError(f"Category '{name}' already exists.")
        try:
            cursor = conn.execute(
                "UPDATE categories SET name = ?, updated_at = ? WHERE id = ?;",
                (name.strip(), now, category_id),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise ConflictError(f"Category '{name}' already exists.") from exc
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to rename category.") from exc

        if cursor.rowcount == 0:
            raise NotFoundError(f"Category ID {category_id} not found.")
        updated = self.get_by_id(conn, category_id)
        assert updated is not None
        return updated

    def set_active(
        self, conn: sqlite3.Connection, category_id: int, *, is_active: bool, now: str
    ) -> CategoryDTO:
        """Enable or disable a category without deleting historical FK references."""
        try:
            cursor = conn.execute(
                "UPDATE categories SET is_active = ?, updated_at = ? WHERE id = ?;",
                (1 if is_active else 0, now, category_id),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to update category status.") from exc

        if cursor.rowcount == 0:
            raise NotFoundError(f"Category ID {category_id} not found.")
        updated = self.get_by_id(conn, category_id)
        assert updated is not None
        return updated
