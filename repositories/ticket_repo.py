"""Parameterized SQLite repository for tickets with atomic audit history writes."""

from __future__ import annotations

import sqlite3
import uuid

from database.connection import transaction
from repositories.history_repo import HistoryRepository
from schemas.enums import Priority, TicketStatus
from schemas.ticket import TicketDTO, TicketFilter
from utils.exceptions import DatabaseError, NotFoundError

_SORT_COLUMNS: dict[str, str] = {
    "created_at": "t.created_at",
    "updated_at": "t.updated_at",
    "priority": (
        "CASE t.priority "
        "WHEN 'Critical' THEN 4 "
        "WHEN 'High' THEN 3 "
        "WHEN 'Medium' THEN 2 "
        "WHEN 'Low' THEN 1 ELSE 0 END"
    ),
    "status": "t.status",
    "ticket_key": "t.ticket_key",
}

_SELECT_TICKET_SQL = """
SELECT
    t.id,
    t.ticket_key,
    t.title,
    t.description,
    t.category_id,
    c.name AS category_name,
    t.priority,
    t.status,
    t.created_by,
    cu.username AS created_by_username,
    t.assigned_to,
    au.username AS assigned_to_username,
    t.resolution_note,
    t.created_at,
    t.updated_at,
    t.resolved_at,
    t.closed_at
FROM tickets t
JOIN categories c ON c.id = t.category_id
JOIN users cu ON cu.id = t.created_by
LEFT JOIN users au ON au.id = t.assigned_to
"""


class TicketRepository:
    """Data-access layer for tickets table."""

    def __init__(self, history_repo: HistoryRepository | None = None) -> None:
        self._history_repo = history_repo or HistoryRepository()

    @staticmethod
    def _row_to_dto(row: sqlite3.Row) -> TicketDTO:
        return TicketDTO(
            id=int(row["id"]),
            ticket_key=str(row["ticket_key"]),
            title=str(row["title"]),
            description=str(row["description"]),
            category_id=int(row["category_id"]),
            category_name=str(row["category_name"]),
            priority=Priority(row["priority"]),
            status=TicketStatus(row["status"]),
            created_by=int(row["created_by"]),
            created_by_username=str(row["created_by_username"]),
            assigned_to=int(row["assigned_to"]) if row["assigned_to"] is not None else None,
            assigned_to_username=(
                str(row["assigned_to_username"]) if row["assigned_to_username"] is not None else None
            ),
            resolution_note=(
                str(row["resolution_note"]) if row["resolution_note"] is not None else None
            ),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            resolved_at=str(row["resolved_at"]) if row["resolved_at"] is not None else None,
            closed_at=str(row["closed_at"]) if row["closed_at"] is not None else None,
        )

    def get_by_id(self, conn: sqlite3.Connection, ticket_id: int) -> TicketDTO | None:
        """Fetch ticket by numeric ID."""
        row = conn.execute(f"{_SELECT_TICKET_SQL} WHERE t.id = ?;", (ticket_id,)).fetchone()
        return self._row_to_dto(row) if row is not None else None

    def get_by_id_or_key(
        self, conn: sqlite3.Connection, ticket_id_or_key: int | str
    ) -> TicketDTO | None:
        """Fetch ticket by numeric ID or TKT-xxxx key."""
        if isinstance(ticket_id_or_key, int):
            return self.get_by_id(conn, ticket_id_or_key)
        cleaned = ticket_id_or_key.strip()
        if cleaned.isdigit():
            return self.get_by_id(conn, int(cleaned))
        row = conn.execute(
            f"{_SELECT_TICKET_SQL} WHERE upper(t.ticket_key) = ?;",
            (cleaned.upper(),),
        ).fetchone()
        return self._row_to_dto(row) if row is not None else None

    def create_ticket(
        self,
        conn: sqlite3.Connection,
        *,
        title: str,
        description: str,
        category_id: int,
        priority: Priority,
        created_by: int,
        now: str,
    ) -> TicketDTO:
        """Insert a new Open ticket with generated TKT-xxxx key and initial audit entry."""
        temp_key = f"TKT-TMP-{uuid.uuid4().hex[:12]}"
        try:
            with transaction(conn):
                cursor = conn.execute(
                    """
                    INSERT INTO tickets (
                        ticket_key, title, description, category_id, priority, status,
                        created_by, assigned_to, resolution_note, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, 'Open', ?, NULL, NULL, ?, ?);
                    """,
                    (temp_key, title, description, category_id, priority.value, created_by, now, now),
                )
                ticket_id = int(cursor.lastrowid)
                ticket_key = f"TKT-{ticket_id:04d}"
                conn.execute(
                    "UPDATE tickets SET ticket_key = ? WHERE id = ?;",
                    (ticket_key, ticket_id),
                )
                self._history_repo.add_entry(
                    conn,
                    ticket_id=ticket_id,
                    changed_by=created_by,
                    field_name="created",
                    old_value=None,
                    new_value="Open",
                    changed_at=now,
                    commit=False,
                )
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to create ticket.") from exc

        created = self.get_by_id(conn, ticket_id)
        if created is None:
            raise DatabaseError("Created ticket could not be reloaded.")
        return created

    @staticmethod
    def _build_where(
        filters: TicketFilter, *, created_by_only: int | None
    ) -> tuple[str, list[object]]:
        clauses: list[str] = []
        params: list[object] = []

        if created_by_only is not None:
            clauses.append("t.created_by = ?")
            params.append(created_by_only)
        if filters.status is not None:
            clauses.append("t.status = ?")
            params.append(filters.status.value)
        if filters.priority is not None:
            clauses.append("t.priority = ?")
            params.append(filters.priority.value)
        if filters.category_id is not None:
            clauses.append("t.category_id = ?")
            params.append(filters.category_id)
        if filters.assigned_to is not None:
            clauses.append("t.assigned_to = ?")
            params.append(filters.assigned_to)
        if filters.keyword:
            like_kw = f"%{filters.keyword}%"
            clauses.append("(t.ticket_key LIKE ? OR t.title LIKE ? OR t.description LIKE ?)")
            params.extend([like_kw, like_kw, like_kw])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return where_sql, params

    def list_tickets(
        self,
        conn: sqlite3.Connection,
        filters: TicketFilter,
        *,
        created_by_only: int | None = None,
    ) -> list[TicketDTO]:
        """List tickets with parameterized filtering, allow-listed sort, and limit/offset."""
        where_sql, params = self._build_where(filters, created_by_only=created_by_only)
        sort_expr = _SORT_COLUMNS[filters.sort_by]
        direction = "ASC" if filters.sort_dir == "asc" else "DESC"
        query = (
            f"{_SELECT_TICKET_SQL} "
            f"{where_sql} "
            f"ORDER BY {sort_expr} {direction}, t.id DESC "
            f"LIMIT ? OFFSET ?;"
        )
        rows = conn.execute(query, (*params, filters.limit, filters.offset)).fetchall()
        return [self._row_to_dto(r) for r in rows]

    def count_tickets(
        self,
        conn: sqlite3.Connection,
        filters: TicketFilter,
        *,
        created_by_only: int | None = None,
    ) -> int:
        """Count matching tickets for pagination."""
        where_sql, params = self._build_where(filters, created_by_only=created_by_only)
        row = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM tickets t {where_sql};",
            tuple(params),
        ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def update_ticket_with_audit(
        self,
        conn: sqlite3.Connection,
        ticket_id: int,
        *,
        updates: dict[str, object],
        audit_entries: list[tuple[str, str | None, str | None]],
        changed_by: int,
        now: str,
        extra_comment: tuple[str, bool] | None = None,
    ) -> TicketDTO:
        """Atomically update ticket columns, record audit rows, and optionally insert a comment."""
        if not updates:
            existing = self.get_by_id(conn, ticket_id)
            if existing is None:
                raise NotFoundError(f"Ticket ID {ticket_id} not found.")
            return existing

        allowed_cols = {
            "title",
            "description",
            "category_id",
            "priority",
            "status",
            "assigned_to",
            "resolution_note",
            "resolved_at",
            "closed_at",
        }
        for col in updates:
            if col not in allowed_cols:
                raise ValueError(f"Unsupported ticket update column: {col}")

        set_parts = [f"{col} = ?" for col in updates] + ["updated_at = ?"]
        values: list[object] = [*updates.values(), now, ticket_id]

        try:
            with transaction(conn):
                cursor = conn.execute(
                    f"UPDATE tickets SET {', '.join(set_parts)} WHERE id = ?;",
                    tuple(values),
                )
                if cursor.rowcount == 0:
                    raise NotFoundError(f"Ticket ID {ticket_id} not found.")

                if extra_comment is not None:
                    comment_body, is_internal = extra_comment
                    conn.execute(
                        """
                        INSERT INTO comments (ticket_id, author_id, body, is_internal, created_at)
                        VALUES (?, ?, ?, ?, ?);
                        """,
                        (ticket_id, changed_by, comment_body, 1 if is_internal else 0, now),
                    )

                for field_name, old_val, new_val in audit_entries:
                    self._history_repo.add_entry(
                        conn,
                        ticket_id=ticket_id,
                        changed_by=changed_by,
                        field_name=field_name,
                        old_value=old_val,
                        new_value=new_val,
                        changed_at=now,
                        commit=False,
                    )
        except NotFoundError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError("Failed to update ticket.") from exc

        updated = self.get_by_id(conn, ticket_id)
        assert updated is not None
        return updated

    def get_dashboard_counts(
        self,
        conn: sqlite3.Connection,
        *,
        created_by_only: int | None = None,
    ) -> tuple[int, dict[str, int], dict[str, int]]:
        """Aggregate total, status, and priority counts in SQLite (zero Python-side row loading)."""
        where_sql = "WHERE created_by = ?" if created_by_only is not None else ""
        params: tuple[object, ...] = (created_by_only,) if created_by_only is not None else ()

        total_row = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM tickets {where_sql};",
            params,
        ).fetchone()
        total = int(total_row["cnt"]) if total_row is not None else 0

        status_counts: dict[str, int] = {s.value: 0 for s in TicketStatus}
        for row in conn.execute(
            f"SELECT status, COUNT(*) AS cnt FROM tickets {where_sql} GROUP BY status;",
            params,
        ).fetchall():
            status_counts[str(row["status"])] = int(row["cnt"])

        priority_counts: dict[str, int] = {p.value: 0 for p in Priority}
        for row in conn.execute(
            f"SELECT priority, COUNT(*) AS cnt FROM tickets {where_sql} GROUP BY priority;",
            params,
        ).fetchall():
            priority_counts[str(row["priority"])] = int(row["cnt"])

        return total, status_counts, priority_counts
