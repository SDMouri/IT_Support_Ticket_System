"""Append-only ticket activity history schema (FR-027, FR-028)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AuditEntryDTO(BaseModel):
    """Immutable audit log entry DTO."""

    model_config = ConfigDict(frozen=True)

    id: int
    ticket_id: int
    changed_by: int
    changed_by_username: str
    field_name: str
    old_value: str | None = None
    new_value: str | None = None
    changed_at: str
