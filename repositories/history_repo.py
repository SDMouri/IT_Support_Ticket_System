"""Parameterized SQLite repository for append-only ticket_history (FR-027, FR-028)."""

from __future__ import annotations

import sqlite3

from schemas.history import AuditEntryDTO


class HistoryRepository:
    """Append-only audit history repository (no update or delete methods)."""

    def add_entry(
        self,
        conn: sqlite3.Connection,
        *,
        ticket_id: int,
        changed_by: int,
        field_name: str,
        old_value: str | None,
        new_value: str | None,
        changed_at: str,
        commit: bool = False,
    ) -> None:
        """Insert a single audit history row (part of caller's transaction by default)."""
        conn.execute(
            """
            INSERT INTO ticket_history
                (ticket_id, changed_by, field_name, old_value, new_value, changed_at)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (ticket_id, changed_by, field_name, old_value, new_value, changed_at),
        )
        if commit:
            conn.commit()

    def list_by_ticket(
        self, conn: sqlite3.Connection, ticket_id: int
    ) -> list[AuditEntryDTO]:
        """Return chronological audit entries (changed_at ASC, id ASC) per DEC-013."""
        rows = conn.execute(
            """
            SELECT
                h.id,
                h.ticket_id,
                h.changed_by,
                u.username AS changed_by_username,
                h.field_name,
                h.old_value,
                h.new_value,
                h.changed_at
            FROM ticket_history h
            JOIN users u ON u.id = h.changed_by
            WHERE h.ticket_id = ?
            ORDER BY h.changed_at ASC, h.id ASC;
            """,
            (ticket_id,),
        ).fetchall()
        return [
            AuditEntryDTO(
                id=int(r["id"]),
                ticket_id=int(r["ticket_id"]),
                changed_by=int(r["changed_by"]),
                changed_by_username=str(r["changed_by_username"]),
                field_name=str(r["field_name"]),
                old_value=str(r["old_value"]) if r["old_value"] is not None else None,
                new_value=str(r["new_value"]) if r["new_value"] is not None else None,
                changed_at=str(r["changed_at"]),
            )
            for r in rows
        ]
