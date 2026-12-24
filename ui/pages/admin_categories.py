"""Streamlit Admin Category Management page (FR-018, DEC-012)."""

from __future__ import annotations

import sqlite3

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from schemas.auth import ActorContext
from schemas.category import CategoryCreate, CategoryRename
from services.category_service import CategoryService
from utils.exceptions import AppError


def render_admin_categories_page(conn: sqlite3.Connection, actor: ActorContext) -> None:
    """Render Admin-only category creation, rename, and enable/disable controls."""
    st.subheader("Category Management")
    service = CategoryService()

    try:
        categories = service.list_categories(conn, actor, active_only=False)
    except AppError as exc:
        st.error(str(exc))
        return

    for cat in categories:
        c1, c2, c3, c4 = st.columns([2.5, 1.5, 2.5, 1.5])
        c1.write(f"**{cat.name}**")
        c2.write("Active" if cat.is_active else "Disabled")
        new_name = c3.text_input(
            "Rename",
            value=cat.name,
            key=f"cat_rename_{cat.id}",
            label_visibility="collapsed",
        )
        b_ren, b_tog = c4.columns(2)
        if b_ren.button("Rename", key=f"btn_rename_{cat.id}"):
            try:
                service.rename_category(conn, actor, cat.id, CategoryRename(name=new_name))
                st.rerun()
            except (PydanticValidationError, AppError) as exc:
                st.error(str(exc))
        label = "Disable" if cat.is_active else "Enable"
        if b_tog.button(label, key=f"btn_toggle_{cat.id}"):
            try:
                service.set_category_active(conn, actor, cat.id, not cat.is_active)
                st.rerun()
            except AppError as exc:
                st.error(str(exc))

    st.divider()
    st.markdown("### Add Category")
    with st.form("add_category_form", clear_on_submit=True):
        name = st.text_input("Category Name (2–50 characters, case-insensitive unique)")
        if st.form_submit_button("Add Category", type="primary"):
            try:
                created = service.create_category(conn, actor, CategoryCreate(name=name))
                st.success(f"Added category '{created.name}'.")
                st.rerun()
            except (PydanticValidationError, AppError) as exc:
                st.error(str(exc))
