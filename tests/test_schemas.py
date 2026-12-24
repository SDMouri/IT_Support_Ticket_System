"""Tests for Pydantic v2 domain schemas and enums (NFR-004, FR-035)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from schemas import (
    ClassificationSuggestion,
    CommentCreate,
    Priority,
    PrioritySuggestion,
    ReplyDraft,
    Role,
    SummaryOutput,
    TicketCreate,
    TicketEdit,
    TicketFilter,
    TicketStatus,
    UserPublicDTO,
)


def test_approved_enums_match_decisions() -> None:
    assert [r.value for r in Role] == ["Employee", "IT Support Agent", "Admin"]
    assert [p.value for p in Priority] == ["Low", "Medium", "High", "Critical"]
    assert [s.value for s in TicketStatus] == [
        "Open",
        "Assigned",
        "In Progress",
        "Pending",
        "Resolved",
        "Closed",
        "Reopened",
    ]


def test_ticket_create_and_edit_validation() -> None:
    ticket = TicketCreate(
        title="  VPN fails  ",
        description="  Cannot connect to corporate VPN since morning.  ",
        category_id=1,
    )
    assert ticket.title == "VPN fails"
    assert ticket.priority == Priority.MEDIUM

    with pytest.raises(ValidationError):
        TicketCreate(title="Hi", description="Too short", category_id=1)

    with pytest.raises(ValidationError):
        TicketEdit()


def test_comment_and_filter_validation() -> None:
    comment = CommentCreate(body="  Restarted router  ")
    assert comment.body == "Restarted router"
    assert comment.is_internal is False

    with pytest.raises(ValidationError):
        CommentCreate(body="   ")

    with pytest.raises(ValidationError):
        TicketFilter(sort_by="password_hash")  # type: ignore[arg-type]


def test_user_public_dto_excludes_password_fields() -> None:
    assert "password_hash" not in UserPublicDTO.model_fields
    assert "password_salt" not in UserPublicDTO.model_fields


def test_ai_schemas_validate_strictly() -> None:
    cls_sugg = ClassificationSuggestion(category="Network", rationale="Mentions VPN.")
    assert cls_sugg.category == "Network"

    prio = PrioritySuggestion(priority=Priority.HIGH, rationale="Blocks work.")
    assert prio.priority == Priority.HIGH

    summary = SummaryOutput(summary="User cannot connect to VPN.")
    assert summary.summary

    draft = ReplyDraft(suggested_reply="Please try reconnecting.")
    assert draft.suggested_reply

    with pytest.raises(ValidationError):
        PrioritySuggestion(priority="Urgent", rationale="Invalid enum")  # type: ignore[arg-type]
