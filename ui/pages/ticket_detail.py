
"""Streamlit Ticket Detail page (edit, classification, priority, assignment, transitions, comments, history)."""

from __future__ import annotations

import sqlite3

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from schemas.ai import AICapability
from schemas.auth import ActorContext
from schemas.comment import CommentCreate
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import TicketEdit, TransitionRequest
from services.ai_service import AIAssistantService
from services.category_service import CategoryService
from services.comment_service import CommentService
from services.ticket_service import TicketService, _APPROVED_TRANSITIONS
from ui.components import format_priority, format_status
from utils.exceptions import AIUnavailableError, AIValidationError, AppError


def render_ticket_detail_page(
    conn: sqlite3.Connection,
    actor: ActorContext,
    ticket_id: int,
) -> None:
    """Render full ticket details and role-appropriate actions."""

    ticket_service = TicketService()
    category_service = CategoryService()
    comment_service = CommentService()

    if st.button("⬅ Back to Tickets"):
        st.session_state.pop("selected_ticket_id", None)
        st.rerun()

    try:
        detail = ticket_service.get_ticket(conn, actor, ticket_id)
    except AppError as exc:
        st.error(str(exc))
        return

    t = detail.ticket

    st.subheader(f"{t.ticket_key}: {t.title}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Status", format_status(t.status))
    m2.metric("Priority", format_priority(t.priority))
    m3.metric("Category", t.category_name)
    m4.metric("Assignee", t.assigned_to_username or "Unassigned")

    st.caption(
        f"Created by **{t.created_by_username}** at `{t.created_at}` | "
        f"Updated `{t.updated_at}`"
        + (f" | Resolved `{t.resolved_at}`" if t.resolved_at else "")
        + (f" | Closed `{t.closed_at}`" if t.closed_at else "")
    )

    st.markdown("**Description**")
    st.write(t.description)

    if t.resolution_note:
        st.success(f"**Resolution Note:** {t.resolution_note}")

    # ---------------------------------------------------------
    # Edit Ticket
    # Employee: own Open tickets only
    # Admin: all permitted tickets
    # ---------------------------------------------------------

    if actor.role == Role.ADMIN or (
        actor.role == Role.EMPLOYEE
        and t.created_by == actor.id
        and t.status == TicketStatus.OPEN
    ):
        with st.expander("✏️ Edit Title / Description"):
            with st.form(f"edit_ticket_{t.id}"):

                new_title = st.text_input("Title", value=t.title)
                new_desc = st.text_area("Description", value=t.description)

                if st.form_submit_button("Save Changes"):
                    try:
                        ticket_service.edit_ticket_text(
                            conn,
                            actor,
                            t.id,
                            TicketEdit(
                                title=new_title,
                                description=new_desc,
                            ),
                        )

                        st.success("Ticket updated.")
                        st.rerun()

                    except (PydanticValidationError, AppError) as exc:
                        st.error(str(exc))

    # ---------------------------------------------------------
    # Agent / Admin Triage and Assignment
    # ---------------------------------------------------------

    if actor.role in (Role.AGENT, Role.ADMIN):

        st.divider()
        st.markdown("### Triage & Assignment")

        col_a, col_b, col_c = st.columns(3)

        active_cats = category_service.list_categories(
            conn,
            actor,
            active_only=True,
        )

        cat_map = {c.name: c.id for c in active_cats}

        if t.category_name in cat_map:

            chosen_cat = col_a.selectbox(
                "Category",
                options=list(cat_map.keys()),
                index=list(cat_map.keys()).index(t.category_name),
                key=f"t_cat_{t.id}",
            )

            if col_a.button("Update Category", key=f"btn_cat_{t.id}"):

                try:
                    ticket_service.update_category(
                        conn,
                        actor,
                        t.id,
                        cat_map[chosen_cat],
                    )
                    st.rerun()

                except AppError as exc:
                    col_a.error(str(exc))

        chosen_pri = col_b.selectbox(
            "Priority",
            options=[p.value for p in Priority],
            index=[p.value for p in Priority].index(t.priority.value),
            key=f"t_pri_{t.id}",
        )

        if col_b.button("Update Priority", key=f"btn_pri_{t.id}"):

            try:
                ticket_service.update_priority(
                    conn,
                    actor,
                    t.id,
                    Priority(chosen_pri),
                )
                st.rerun()

            except AppError as exc:
                col_b.error(str(exc))

        assignable = ticket_service.list_assignable_users(conn, actor)

        assignee_options = {
            "Unassigned": None,
            **{u.username: u.id for u in assignable},
        }

        current_label = (
            t.assigned_to_username
            if t.assigned_to_username in assignee_options
            else "Unassigned"
        )

        chosen_assignee = col_c.selectbox(
            "Assignee",
            options=list(assignee_options.keys()),
            index=list(assignee_options.keys()).index(current_label),
            key=f"t_assign_{t.id}",
        )

        b1, b2 = col_c.columns(2)

        if b1.button("Assign", key=f"btn_assign_{t.id}"):

            try:
                ticket_service.assign_ticket(
                    conn,
                    actor,
                    t.id,
                    assignee_options[chosen_assignee],
                )
                st.rerun()

            except AppError as exc:
                col_c.error(str(exc))

        if b2.button("Assign to Me", key=f"btn_self_assign_{t.id}"):

            try:
                ticket_service.self_assign_ticket(
                    conn,
                    actor,
                    t.id,
                )
                st.rerun()

            except AppError as exc:
                col_c.error(str(exc))

    # ---------------------------------------------------------
    # Status Transitions
    # Strictly the 12 approved transitions
    # ---------------------------------------------------------

    available_next = [
        next_st.value
        for (cur_st, next_st), roles in _APPROVED_TRANSITIONS.items()
        if cur_st == t.status and actor.role in roles
    ]

    if available_next:

        st.divider()
        st.markdown("### Update Status")

        with st.form(f"transition_form_{t.id}"):

            target_status = st.selectbox(
                "Next Status",
                options=available_next,
            )

            res_note = st.text_area(
                "Resolution Note (required when moving to Resolved; 1–2,000 chars)",
                height=80,
            )

            trans_comment = st.text_area(
                "Public Comment (required for Open → Pending and Resolved → Open)",
                height=80,
            )

            if st.form_submit_button(
                "Apply Status Transition",
                type="primary",
            ):

                try:
                    ticket_service.transition_status(
                        conn,
                        actor,
                        t.id,
                        TransitionRequest(
                            next_status=TicketStatus(target_status),
                            resolution_note=res_note.strip() or None,
                            comment_body=trans_comment.strip() or None,
                        ),
                    )

                    st.success(f"Status updated to {target_status}.")
                    st.rerun()

                except (PydanticValidationError, AppError) as exc:
                    st.error(str(exc))

    # ---------------------------------------------------------
    # Local AI Assistant
    # Human Review Required
    # ---------------------------------------------------------

    st.divider()
    st.markdown("### Local AI Assistant (Human Review Required)")

    ai_service = AIAssistantService()

    ai_col1, ai_col2, ai_col3 = st.columns(3)

    # AI Summary
    if ai_col1.button(
        "📝 AI Summarize Ticket",
        key=f"ai_sum_{t.id}",
    ):

        try:
            summary_out = ai_service.summarize_ticket(
                conn,
                actor,
                t.id,
            )

            st.session_state[f"ai_summary_{t.id}"] = summary_out.summary

        except (AIUnavailableError, AIValidationError) as exc:
            st.warning(str(exc))

        except AppError as exc:
            st.error(str(exc))

    # AI Classification and Priority
    if actor.role in (Role.AGENT, Role.ADMIN):

        # FIX: Button key and suggestion storage key are different.
        if ai_col2.button(
            "🏷️ AI Classify & Priority",
            key=f"ai_triage_btn_{t.id}",
        ):

            try:
                cls_sugg = ai_service.suggest_classification(
                    conn,
                    actor,
                    t.title,
                    t.description,
                    ticket_id=t.id,
                )

                pri_sugg = ai_service.recommend_priority(
                    conn,
                    actor,
                    t.title,
                    t.description,
                    ticket_id=t.id,
                )

                # Store four suggestion values.
                st.session_state[f"ai_triage_{t.id}"] = (
                    cls_sugg.category,
                    cls_sugg.rationale,
                    pri_sugg.priority.value,
                    pri_sugg.rationale,
                )

            except (AIUnavailableError, AIValidationError) as exc:
                st.warning(str(exc))

            except AppError as exc:
                st.error(str(exc))

        # AI Draft Reply
        if ai_col3.button(
            "💬 AI Draft Reply",
            key=f"ai_reply_{t.id}",
        ):

            try:
                draft = ai_service.suggest_response(
                    conn,
                    actor,
                    t.id,
                )

                st.session_state[f"ai_reply_draft_{t.id}"] = (
                    draft.suggested_reply
                )

            except (AIUnavailableError, AIValidationError) as exc:
                st.warning(str(exc))

            except AppError as exc:
                st.error(str(exc))

    # Display AI Summary
    summary_key = f"ai_summary_{t.id}"

    if summary_key in st.session_state:

        st.info(
            f"**AI-generated Summary (review only):**\n\n"
            f"{st.session_state[summary_key]}"
        )

    # Display AI Classification and Priority
    triage_key = f"ai_triage_{t.id}"

    # Remove invalid old values caused by the previous key collision.
    if triage_key in st.session_state:

        triage_value = st.session_state[triage_key]

        if (
            not isinstance(triage_value, tuple)
            or len(triage_value) != 4
        ):
            st.session_state.pop(triage_key, None)

    if (
        actor.role in (Role.AGENT, Role.ADMIN)
        and triage_key in st.session_state
    ):

        c_sugg, c_rat, p_sugg, p_rat = st.session_state[triage_key]

        st.info(
            "**AI-generated Triage Suggestion (requires explicit apply):**\n"
            f"- Category: `{c_sugg}` ({c_rat})\n"
            f"- Priority: `{p_sugg}` ({p_rat})"
        )

    # Display AI Draft Reply
    reply_key = f"ai_reply_draft_{t.id}"

    if (
        actor.role in (Role.AGENT, Role.ADMIN)
        and reply_key in st.session_state
    ):

        st.warning(
            "**AI-generated Draft Reply (review & edit before posting):**"
        )

        edited_reply = st.text_area(
            "Review Draft Reply",
            value=st.session_state[reply_key],
            key=f"ai_reply_edit_{t.id}",
        )

        r_b1, r_b2 = st.columns(2)

        # Approve and post public reply
        if r_b1.button(
            "Approve & Post Public Reply",
            key=f"ai_post_reply_{t.id}",
            type="primary",
        ):

            try:
                comment_service.add_comment(
                    conn,
                    actor,
                    t.id,
                    CommentCreate(
                        body=edited_reply,
                        is_internal=False,
                    ),
                )

                ai_service.record_user_decision(
                    conn,
                    actor,
                    ticket_id=t.id,
                    capability=AICapability.REPLY_DRAFT,
                    accepted=True,
                )

                st.session_state.pop(reply_key, None)

                st.success("Reply posted.")
                st.rerun()

            except (PydanticValidationError, AppError) as exc:
                st.error(str(exc))

        # Discard AI draft
        if r_b2.button(
            "Discard Draft",
            key=f"ai_discard_reply_{t.id}",
        ):

            try:
                ai_service.record_user_decision(
                    conn,
                    actor,
                    ticket_id=t.id,
                    capability=AICapability.REPLY_DRAFT,
                    accepted=False,
                )

                st.session_state.pop(reply_key, None)
                st.rerun()

            except AppError as exc:
                st.error(str(exc))

    # ---------------------------------------------------------
    # Comments
    # Internal notes are hidden from Employees
    # ---------------------------------------------------------

    st.divider()
    st.markdown("### Comments")

    if not detail.comments:
        st.info("No comments yet.")

    else:
        for c in detail.comments:

            tag = (
                "🔒 Internal Note"
                if c.is_internal
                else "💬 Public"
            )

            st.markdown(
                f"**{c.author_username}** · {tag} · `{c.created_at}`"
            )

            st.write(c.body)

    with st.form(
        f"add_comment_{t.id}",
        clear_on_submit=True,
    ):

        body = st.text_area("Add Comment (1–3,000 characters)")

        is_internal = False

        if actor.role in (Role.AGENT, Role.ADMIN):
            is_internal = st.checkbox(
                "Internal IT-only note (hidden from Employees)"
            )

        if st.form_submit_button("Post Comment"):

            try:
                comment_service.add_comment(
                    conn,
                    actor,
                    t.id,
                    CommentCreate(
                        body=body,
                        is_internal=is_internal,
                    ),
                )

                st.success("Comment posted.")
                st.rerun()

            except (PydanticValidationError, AppError) as exc:
                st.error(str(exc))

    # ---------------------------------------------------------
    # Activity History
    # Chronological changed_at ASC
    # ---------------------------------------------------------

    st.divider()
    st.markdown("### Activity History")

    if not detail.history:
        st.info("No activity recorded.")

    else:
        for h in detail.history:

            st.caption(
                f"`{h.changed_at}` — **{h.changed_by_username}** changed "
                f"`{h.field_name}`: `{h.old_value}` → `{h.new_value}`"
            )
