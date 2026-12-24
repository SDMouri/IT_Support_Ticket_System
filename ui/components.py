"""Reusable Streamlit UI components (presentation helpers only)."""

from __future__ import annotations

import streamlit as st

from schemas.enums import Priority, TicketStatus

_PRIORITY_BADGES: dict[Priority, str] = {
    Priority.LOW: "🟢 Low",
    Priority.MEDIUM: "🔵 Medium",
    Priority.HIGH: "🟠 High",
    Priority.CRITICAL: "🔴 Critical",
}


def format_priority(priority: Priority) -> str:
    """Return a readable label for a ticket priority."""
    return _PRIORITY_BADGES.get(priority, priority.value)


def format_status(status: TicketStatus) -> str:
    """Return a readable label for a ticket status."""
    return status.value


def render_page_notice(message: str, *, level: str = "info") -> None:
    """Render a standardized non-blocking banner."""
    if level == "warning":
        st.warning(message)
    elif level == "error":
        st.error(message)
    elif level == "success":
        st.success(message)
    else:
        st.info(message)
