"""Streamlit Admin User Management page (presentation layer only)."""

from __future__ import annotations

import sqlite3

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from config.settings import AppConfig
from schemas.auth import ActorContext
from schemas.enums import Role
from schemas.user import UserActiveUpdate, UserCreate, UserRoleUpdate
from services.user_service import UserService
from utils.exceptions import AppError


def render_admin_users_page(
    conn: sqlite3.Connection,
    actor: ActorContext,
    config: AppConfig,
) -> None:
    """Render Admin-only user creation, listing, role update, and activation controls."""
    st.subheader("User Management")
    user_service = UserService()

    try:
        users = user_service.list_users(conn, actor)
    except AppError as exc:
        st.error(str(exc))
        return

    st.markdown("### Existing Accounts")
    if not users:
        st.info("No user accounts found.")
    else:
        for u in users:
            col1, col2, col3, col4 = st.columns([2.5, 2, 1.5, 2.5])
            col1.write(f"**{u.username}**")
            col2.write(u.role.value)
            col3.write("Active" if u.is_active else "Inactive")

            with col4:
                new_role = st.selectbox(
                    "Role",
                    options=[r.value for r in Role],
                    index=[r.value for r in Role].index(u.role.value),
                    key=f"role_select_{u.id}",
                    label_visibility="collapsed",
                )
                btn_col1, btn_col2 = st.columns(2)
                if btn_col1.button("Save Role", key=f"save_role_{u.id}"):
                    try:
                        user_service.update_user_role(
                            conn, actor, u.id, UserRoleUpdate(role=Role(new_role))
                        )
                        st.success(f"Updated role for {u.username}.")
                        st.rerun()
                    except AppError as exc:
                        st.error(str(exc))

                toggle_label = "Deactivate" if u.is_active else "Activate"
                if btn_col2.button(toggle_label, key=f"toggle_active_{u.id}"):
                    try:
                        user_service.set_user_active(
                            conn, actor, u.id, UserActiveUpdate(is_active=not u.is_active)
                        )
                        st.success(f"Updated status for {u.username}.")
                        st.rerun()
                    except AppError as exc:
                        st.error(str(exc))

    st.divider()
    st.markdown("### Create New User")
    with st.form("create_user_form", clear_on_submit=True):
        new_username = st.text_input(
            "Username",
            help="3–32 chars, starts with letter or digit, allowed: letters, digits, '.', '_', '-'.",
        )
        new_role_str = st.selectbox("Role", options=[r.value for r in Role])
        new_password = st.text_input(
            "Password",
            type="password",
            help="15–128 characters (passphrase supported).",
        )
        submitted = st.form_submit_button("Create User", type="primary")

    if submitted:
        try:
            payload = UserCreate(
                username=new_username,
                role=Role(new_role_str),
                password=new_password,
            )
            created = user_service.create_user(conn, actor, payload, config)
            st.success(f"Created user '{created.username}' ({created.role.value}).")
            st.rerun()
        except PydanticValidationError as exc:
            st.error(exc.errors()[0]["msg"])
        except AppError as exc:
            st.error(str(exc))
