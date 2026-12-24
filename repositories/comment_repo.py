"""Parameterized SQLite repository for immutable ticket comments (FR-023–FR-026)."""

from __future__ import annotations

import sqlite3

from database.connection import transaction
from schemas.comment import CommentDTO
from utils.exceptions import DatabaseError


class CommentRepository:
    """Data-access layer for immutable comments (no update or delete methods)."""

    @staticmethod
    def _row_to_dto(row: sqlite3.Row) -> CommentDTO:
        return CommentDTO(
            id=int(row["id"]),
            ticket_id=int(row["ticket_id"]),
            author_id=int(row["author_id"]),
            author_username=str(row["author_username"]),
            body=str(row["body"]),
            is_internal=bool(row["is_internal"]),
            created_at=str(row["created_at"]),
        )

    def add_comment(
        self,
        conn: sqlite3.Connection,
        *,
        ticket_id: int,
        author_id: int,
        body: str,
        is_internal: bool,
        now: str,
    ) -> CommentDTO:
        """Insert an immutable comment and refresh tickets.updated_at atomically."""
        try:
            with transaction(conn):
                cursor = conn.execute(
                    """
                    INSERT INTO comments (ticket_id, author_id, body, is_internal, created_at)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (ticket_id, author_id, body, 1 if is_internal else 0, now),
                )
                comment_id = int(cursor.lastrowid)
                conn.execute(
                    "UPDATE tickets SET updated_at = ? WHERE id = ?;",
                    (now, ticket_id),
                )
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to save comment.") from exc

        row = conn.execute(
            """
            SELECT c.id, c.ticket_id, c.author_id, u.username AS author_username,
                   c.body, c.is_internal, c.created_at
            FROM comments c
            JOIN users u ON u.id = c.author_id
            WHERE c.id = ?;
            """,
            (comment_id,),
        ).fetchone()
        assert row is not None
        return self._row_to_dto(row)

    def list_by_ticket(
        self,
        conn: sqlite3.Connection,
        ticket_id: int,
        *,
        include_internal: bool,
    ) -> list[CommentDTO]:
        """List comments in chronological order (created_at ASC, id ASC) per DEC-013."""
        if include_internal:
            rows = conn.execute(
                """
                SELECT c.id, c.ticket_id, c.author_id, u.username AS author_username,
                       c.body, c.is_internal, c.created_at
                FROM comments c
                JOIN users u ON u.id = c.author_id
                WHERE c.ticket_id = ?
                ORDER BY c.created_at ASC, c.id ASC;
                """,
                (ticket_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT c.id, c.ticket_id, c.author_id, u.username AS author_username,
                       c.body, c.is_internal, c.created_at
                FROM comments c
                JOIN users u ON u.id = c.author_id
                WHERE c.ticket_id = ? AND c.is_internal = 0
                ORDER BY c.created_at ASC, c.id ASC;
                """,
                (ticket_id,),
            ).fetchall()
        return [self._row_to_dto(r) for r in rows]
