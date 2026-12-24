"""Role-scoped summary dashboard schema (FR-029)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class DashboardSummaryDTO(BaseModel):
    """Ticket counts grouped by approved status and priority."""

    model_config = ConfigDict(frozen=True)

    total: int = Field(..., ge=0)
    by_status: dict[str, int]
    by_priority: dict[str, int]
