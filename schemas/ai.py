"""Strict Pydantic v2 schemas for validating local Ollama AI outputs and metadata (FR-035, FR-038)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from schemas.enums import Priority


class AICapability(str, Enum):
    """Supported local AI capabilities."""

    CLASSIFICATION = "classification"
    PRIORITY = "priority"
    SUMMARY = "summary"
    REPLY_DRAFT = "reply_draft"


class AIMetadataStatus(str, Enum):
    """Append-only lifecycle states for AI suggestion audit metadata (DEC-017)."""

    GENERATED = "generated"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    UNAVAILABLE = "unavailable"
    VALIDATION_FAILED = "validation_failed"


class ClassificationSuggestion(BaseModel):
    """AI ticket classification output (service additionally verifies category is active)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    category: str = Field(..., min_length=1)
    rationale: str = Field(..., min_length=1, max_length=500)


class PrioritySuggestion(BaseModel):
    """AI ticket priority recommendation output."""

    model_config = ConfigDict(str_strip_whitespace=True)

    priority: Priority
    rationale: str = Field(..., min_length=1, max_length=500)


class SummaryOutput(BaseModel):
    """AI ticket summary output (max 2,000 chars per DEC-016)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    summary: str = Field(..., min_length=1, max_length=2000)


class ReplyDraft(BaseModel):
    """AI response suggestion output (Agent/Admin only, matches comment max length)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    suggested_reply: str = Field(..., min_length=1, max_length=3000)


class AISuggestionMetadataDTO(BaseModel):
    """Lightweight append-only AI metadata DTO (never contains prompts or generated text)."""

    model_config = ConfigDict(frozen=True)

    id: int
    ticket_id: int | None = None
    requested_by: int
    requested_by_username: str
    capability: AICapability
    model_name: str
    status: AIMetadataStatus
    created_at: str
