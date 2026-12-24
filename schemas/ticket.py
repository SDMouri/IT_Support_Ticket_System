"""Ticket creation, update, transition, filter, and display schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from schemas.comment import CommentDTO
from schemas.enums import Priority, TicketStatus
from schemas.history import AuditEntryDTO

SortField = Literal["created_at", "updated_at", "priority", "status", "ticket_key"]
SortDirection = Literal["asc", "desc"]


class TicketCreate(BaseModel):
    """Validated ticket creation payload (FR-009, FR-019)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=5, max_length=150)
    description: str = Field(..., min_length=10, max_length=5000)
    category_id: int = Field(..., gt=0)
    priority: Priority = Priority.MEDIUM


class TicketEdit(BaseModel):
    """Validated ticket text edit payload (FR-012)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=5, max_length=150)
    description: str | None = Field(default=None, min_length=10, max_length=5000)

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "TicketEdit":
        if self.title is None and self.description is None:
            raise ValueError("At least one of title or description must be provided.")
        return self


class TransitionRequest(BaseModel):
    """Validated status transition request (FR-013–FR-016)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    next_status: TicketStatus
    resolution_note: str | None = Field(default=None, min_length=1, max_length=2000)
    comment_body: str | None = Field(default=None, min_length=1, max_length=3000)


class TicketFilter(BaseModel):
    """Validated search/filter/sort/pagination criteria (FR-011, DEC-013)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: TicketStatus | None = None
    priority: Priority | None = None
    category_id: int | None = Field(default=None, gt=0)
    assigned_to: int | None = Field(default=None, gt=0)
    keyword: str | None = None
    sort_by: SortField = "updated_at"
    sort_dir: SortDirection = "desc"
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class TicketDTO(BaseModel):
    """Core ticket display DTO."""

    model_config = ConfigDict(frozen=True)

    id: int
    ticket_key: str
    title: str
    description: str
    category_id: int
    category_name: str
    priority: Priority
    status: TicketStatus
    created_by: int
    created_by_username: str
    assigned_to: int | None = None
    assigned_to_username: str | None = None
    resolution_note: str | None = None
    created_at: str
    updated_at: str
    resolved_at: str | None = None
    closed_at: str | None = None


class TicketDetailDTO(BaseModel):
    """Full ticket view with role-filtered comments and audit history."""

    model_config = ConfigDict(frozen=True)

    ticket: TicketDTO
    comments: list[CommentDTO] = Field(default_factory=list)
    history: list[AuditEntryDTO] = Field(default_factory=list)
