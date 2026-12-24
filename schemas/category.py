"""Ticket category schemas (DEC-012: 2-50 chars, case-insensitive uniqueness)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    """Admin payload to create a ticket category."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=2, max_length=50)


class CategoryRename(BaseModel):
    """Admin payload to rename a ticket category."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=2, max_length=50)


class CategoryDTO(BaseModel):
    """Category display DTO."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    is_active: bool
    created_at: str
    updated_at: str
