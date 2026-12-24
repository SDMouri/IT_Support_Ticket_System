"""Streamlit Ticket List, Search/Filter/Pagination, and Ticket Creation page."""

from __future__ import annotations

import sqlite3

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from schemas.auth import ActorContext
from schemas.enums import Priority, TicketStatus
from schemas.ticket import TicketCreate, TicketFilter
from services.ai_service import AIAssistantService
from services.category_service import CategoryService
from services.ticket_service import TicketService
from ui.components import format_priority, format_status
from utils.exceptions import AIUnavailableError, AIValidationError, AppError

PAGE_SIZE = 20


def render_tickets_page(conn: sqlite3.Connection, actor: ActorContext) -> None:
    """Render ticket creation form and paginated, filterable ticket list."""
    ticket_service = TicketService()
    category_service = CategoryService()

    try:
        active_categories = category_service.list_categories(conn, actor, active_only=True)
    except AppError as exc:
        st.error(str(exc))
        return

    with st.expander("➕ Create New Ticket", expanded=False):
        if not active_categories:
            st.warning("No active categories are available. Contact an Administrator.")
        else:
            cat_map = {c.name: c.id for c in active_categories}
            cat_names = list(cat_map.keys())
            pri_names = [p.value for p in Priority]

            draft_title = st.text_input("Title (5–150 characters)", key="new_tkt_title")
            draft_desc = st.text_area("Description (10–5,000 characters)", height=120, key="new_tkt_desc")

            ai_col1, ai_col2 = st.columns(2)
            if ai_col1.button("✨ AI Suggest Category", key="ai_draft_cat"):
                try:
                    sugg = AIAssistantService().suggest_classification(
                        conn, actor, draft_title, draft_desc
                    )
                    st.session_state["ai_draft_cat_sugg"] = (sugg.category, sugg.rationale)
                except (AIUnavailableError, AIValidationError) as exc:
                    st.warning(str(exc))
                except AppError as exc:
                    st.error(str(exc))

            if ai_col2.button("✨ AI Recommend Priority", key="ai_draft_pri"):
                try:
                    sugg_p = AIAssistantService().recommend_priority(
                        conn, actor, draft_title, draft_desc
                    )
                    st.session_state["ai_draft_pri_sugg"] = (sugg_p.priority.value, sugg_p.rationale)
                except (AIUnavailableError, AIValidationError) as exc:
                    st.warning(str(exc))
                except AppError as exc:
                    st.error(str(exc))

            if "ai_draft_cat_sugg" in st.session_state:
                c_name, c_rat = st.session_state["ai_draft_cat_sugg"]
                st.info(f"**AI-generated Category Suggestion (review required):** `{c_name}` — {c_rat}")
            if "ai_draft_pri_sugg" in st.session_state:
                p_name, p_rat = st.session_state["ai_draft_pri_sugg"]
                st.info(f"**AI-generated Priority Recommendation (review required):** `{p_name}` — {p_rat}")

            default_cat = st.session_state.get("ai_draft_cat_sugg", (cat_names[0], ""))[0]
            default_pri = st.session_state.get("ai_draft_pri_sugg", (Priority.MEDIUM.value, ""))[0]
            col_cat, col_pri = st.columns(2)
            selected_cat = col_cat.selectbox(
                "Category",
                options=cat_names,
                index=cat_names.index(default_cat) if default_cat in cat_names else 0,
            )
            selected_pri = col_pri.selectbox(
                "Priority",
                options=pri_names,
                index=pri_names.index(default_pri) if default_pri in pri_names else 1,
            )
            if st.button("Submit Ticket", type="primary", key="submit_new_ticket"):
                try:
                    payload = TicketCreate(
                        title=draft_title,
                        description=draft_desc,
                        category_id=cat_map[selected_cat],
                        priority=Priority(selected_pri),
                    )
                    created = ticket_service.create_ticket(conn, actor, payload)
                    st.session_state.pop("ai_draft_cat_sugg", None)
                    st.session_state.pop("ai_draft_pri_sugg", None)
                    st.success(f"Created ticket **{created.ticket_key}** (Status: {created.status.value}).")
                    st.session_state["selected_ticket_id"] = created.id
                    st.rerun()
                except PydanticValidationError as exc:
                    st.error(exc.errors()[0]["msg"])
                except AppError as exc:
                    st.error(str(exc))

    st.divider()
    st.subheader("Support Tickets")

    f_col1, f_col2, f_col3, f_col4 = st.columns([2, 1.2, 1.2, 1.2])
    keyword = f_col1.text_input("Search", placeholder="Key (TKT-0001), title, or description")
    status_choice = f_col2.selectbox(
        "Status", options=["All", *[s.value for s in TicketStatus]]
    )
    priority_choice = f_col3.selectbox(
        "Priority", options=["All", *[p.value for p in Priority]]
    )
    sort_choice = f_col4.selectbox(
        "Sort By",
        options=["updated_at", "created_at", "priority", "status", "ticket_key"],
        index=0,
    )

    page_num = int(st.session_state.get("tickets_page_num", 0))
    filters = TicketFilter(
        status=TicketStatus(status_choice) if status_choice != "All" else None,
        priority=Priority(priority_choice) if priority_choice != "All" else None,
        keyword=keyword.strip() or None,
        sort_by=sort_choice,  # type: ignore[arg-type]
        sort_dir="desc",
        limit=PAGE_SIZE,
        offset=page_num * PAGE_SIZE,
    )

    try:
        items, total = ticket_service.list_tickets(conn, actor, filters)
    except AppError as exc:
        st.error(str(exc))
        return

    if not items:
        st.info("No matching tickets found.")
        return

    st.caption(f"Showing {len(items)} of {total} ticket(s) (Page {page_num + 1})")
    for t in items:
        c1, c2, c3, c4, c5 = st.columns([1.2, 3.2, 1.3, 1.3, 1.2])
        c1.write(f"**{t.ticket_key}**")
        c2.write(t.title)
        c3.write(format_status(t.status))
        c4.write(format_priority(t.priority))
        if c5.button("Open", key=f"open_ticket_{t.id}"):
            st.session_state["selected_ticket_id"] = t.id
            st.rerun()

    nav_prev, _, nav_next = st.columns([1, 4, 1])
    if page_num > 0 and nav_prev.button("⬅ Previous"):
        st.session_state["tickets_page_num"] = page_num - 1
        st.rerun()
    if (page_num + 1) * PAGE_SIZE < total and nav_next.button("Next ➡"):
        st.session_state["tickets_page_num"] = page_num + 1
        st.rerun()
