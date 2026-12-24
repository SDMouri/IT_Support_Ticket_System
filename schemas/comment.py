"""Comment creation and display schemas (FR-023–FR-026)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CommentCreate(BaseModel):
    """Validated comment payload (1–3,000 chars)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    body: str = Field(..., min_length=1, max_length=3000)
    is_internal: bool = False


class CommentDTO(BaseModel):
    """Immutable comment display DTO."""

    model_config = ConfigDict(frozen=True)

    id: int
    ticket_id: int
    author_id: int
    author_username: str
    body: str
    is_internal: bool
    created_at: str
