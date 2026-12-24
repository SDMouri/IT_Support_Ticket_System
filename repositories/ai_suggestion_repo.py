"""Parameterized SQLite repository for append-only AI suggestion metadata (DEC-017)."""

from __future__ import annotations

import sqlite3

from schemas.ai import AICapability, AIMetadataStatus, AISuggestionMetadataDTO
from utils.exceptions import DatabaseError


class AISuggestionRepository:
    """Append-only repository for lightweight AI suggestion audit metadata."""

    @staticmethod
    def _row_to_dto(row: sqlite3.Row) -> AISuggestionMetadataDTO:
        return AISuggestionMetadataDTO(
            id=int(row["id"]),
            ticket_id=int(row["ticket_id"]) if row["ticket_id"] is not None else None,
            requested_by=int(row["requested_by"]),
            requested_by_username=str(row["requested_by_username"]),
            capability=AICapability(row["capability"]),
            model_name=str(row["model_name"]),
            status=AIMetadataStatus(row["status"]),
            created_at=str(row["created_at"]),
        )

    def record_metadata(
        self,
        conn: sqlite3.Connection,
        *,
        ticket_id: int | None,
        requested_by: int,
        capability: AICapability,
        model_name: str,
        status: AIMetadataStatus,
        created_at: str,
    ) -> AISuggestionMetadataDTO:
        """Insert an append-only AI metadata row (never stores prompts or generated text)."""
        try:
            cursor = conn.execute(
                """
                INSERT INTO ai_suggestions
                    (ticket_id, requested_by, capability, model_name, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (
                    ticket_id,
                    requested_by,
                    capability.value,
                    model_name.strip(),
                    status.value,
                    created_at,
                ),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Failed to record AI suggestion metadata.") from exc

        row = conn.execute(
            """
            SELECT a.id, a.ticket_id, a.requested_by, u.username AS requested_by_username,
                   a.capability, a.model_name, a.status, a.created_at
            FROM ai_suggestions a
            JOIN users u ON u.id = a.requested_by
            WHERE a.id = ?;
            """,
            (int(cursor.lastrowid),),
        ).fetchone()
        assert row is not None
        return self._row_to_dto(row)

    def list_by_ticket(
        self,
        conn: sqlite3.Connection,
        ticket_id: int,
        *,
        include_reply_draft: bool,
    ) -> list[AISuggestionMetadataDTO]:
        """List AI metadata for a ticket, excluding reply_draft when include_reply_draft=False."""
        if include_reply_draft:
            rows = conn.execute(
                """
                SELECT a.id, a.ticket_id, a.requested_by, u.username AS requested_by_username,
                       a.capability, a.model_name, a.status, a.created_at
                FROM ai_suggestions a
                JOIN users u ON u.id = a.requested_by
                WHERE a.ticket_id = ?
                ORDER BY a.created_at ASC, a.id ASC;
                """,
                (ticket_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT a.id, a.ticket_id, a.requested_by, u.username AS requested_by_username,
                       a.capability, a.model_name, a.status, a.created_at
                FROM ai_suggestions a
                JOIN users u ON u.id = a.requested_by
                WHERE a.ticket_id = ? AND a.capability != ?
                ORDER BY a.created_at ASC, a.id ASC;
                """,
                (ticket_id, AICapability.REPLY_DRAFT.value),
            ).fetchall()
        return [self._row_to_dto(r) for r in rows]
