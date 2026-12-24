"""Structured JSON prompt builders for the 4 approved AI capabilities."""

from __future__ import annotations

from collections.abc import Sequence

from schemas.comment import CommentDTO
from schemas.ticket import TicketDTO


def build_classification_prompts(
    title: str, description: str, active_categories: Sequence[str]
) -> tuple[str, str]:
    """Build system and user prompts for ticket classification (FR-031)."""
    cats = ", ".join(active_categories)
    system = (
        "You are an IT support triage assistant. Classify the ticket into EXACTLY ONE "
        f"of these active categories: [{cats}]. "
        'Respond ONLY with valid JSON: {"category": "<exact category>", "rationale": "<brief reason>"}.'
    )
    user = f"Title: {title}\nDescription: {description}"
    return system, user


def build_priority_prompts(title: str, description: str) -> tuple[str, str]:
    """Build system and user prompts for priority recommendation (FR-032)."""
    system = (
        "You are an IT support triage assistant. Recommend EXACTLY ONE priority from: "
        "[Low, Medium, High, Critical]. "
        'Respond ONLY with valid JSON: {"priority": "<Low|Medium|High|Critical>", "rationale": "<brief reason>"}.'
    )
    user = f"Title: {title}\nDescription: {description}"
    return system, user


def build_summary_prompts(
    ticket: TicketDTO, comments: Sequence[CommentDTO]
) -> tuple[str, str]:
    """Build system and user prompts for ticket summarization (FR-033, max 2,000 chars)."""
    system = (
        "You are an IT support assistant. Summarize the ticket clearly in 2000 characters or fewer. "
        'Respond ONLY with valid JSON: {"summary": "<concise summary>"}.'
    )
    lines = [
        f"Ticket: {ticket.ticket_key}",
        f"Title: {ticket.title}",
        f"Status: {ticket.status.value}",
        f"Priority: {ticket.priority.value}",
        f"Category: {ticket.category_name}",
        f"Description: {ticket.description}",
    ]
    if comments:
        lines.append("Comments:")
        for c in comments:
            prefix = "[INTERNAL]" if c.is_internal else "[PUBLIC]"
            lines.append(f"- {prefix} {c.author_username}: {c.body}")
    return system, "\n".join(lines)


def build_reply_draft_prompts(
    ticket: TicketDTO,
    public_comments: Sequence[CommentDTO],
    internal_notes: Sequence[CommentDTO],
) -> tuple[str, str]:
    """Build system and user prompts for Agent/Admin draft reply (FR-034, DEC-016)."""
    system = (
        "You are an IT support assistant helping an IT Support Agent draft a helpful, polite, "
        "PUBLIC-SAFE reply to an employee (max 3000 characters). "
        "You may use internal IT notes as private troubleshooting context, but NEVER quote, "
        "reference, or leak internal notes or internal-only details in the suggested reply. "
        'Respond ONLY with valid JSON: {"suggested_reply": "<public-safe draft reply>"}.'
    )
    lines = [
        f"Ticket: {ticket.ticket_key}",
        f"Title: {ticket.title}",
        f"Status: {ticket.status.value}",
        f"Priority: {ticket.priority.value}",
        f"Category: {ticket.category_name}",
        f"Description: {ticket.description}",
    ]
    if public_comments:
        lines.append("Public Conversation:")
        for c in public_comments:
            lines.append(f"- {c.author_username}: {c.body}")
    if internal_notes:
        lines.append("Private Internal IT Notes (DO NOT expose to employee):")
        for n in internal_notes:
            lines.append(f"- {n.author_username}: {n.body}")
    return system, "\n".join(lines)
