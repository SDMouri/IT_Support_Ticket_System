"""Streamlit Summary Dashboard page (FR-029, FR-030 — presentation layer only)."""

from __future__ import annotations

import sqlite3

import streamlit as st

from schemas.auth import ActorContext
from schemas.enums import Priority, Role, TicketStatus
from services.dashboard_service import DashboardService
from utils.exceptions import AppError


def render_dashboard_page(conn: sqlite3.Connection, actor: ActorContext) -> None:
    """Render role-scoped ticket summary counts across all 7 statuses and 4 priorities."""
    st.subheader("Summary Dashboard")
    scope_label = (
        "Your Tickets Only"
        if actor.role == Role.EMPLOYEE
        else "All Team Tickets"
    )
    st.caption(f"Scope: **{scope_label}** (`{actor.role.value}`)")

    try:
        summary = DashboardService().get_summary_counts(conn, actor)
    except AppError as exc:
        st.error(str(exc))
        return

    st.metric("Total Tickets", summary.total)

    st.divider()
    st.markdown("### By Status")
    status_cols = st.columns(len(TicketStatus))
    for col, status in zip(status_cols, TicketStatus):
        col.metric(status.value, summary.by_status.get(status.value, 0))

    st.divider()
    st.markdown("### By Priority")
    priority_cols = st.columns(len(Priority))
    for col, priority in zip(priority_cols, Priority):
        col.metric(priority.value, summary.by_priority.get(priority.value, 0))
