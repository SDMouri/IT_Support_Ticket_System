"""Streamlit Login page (presentation layer only)."""

from __future__ import annotations

import sqlite3

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from config.settings import AppConfig
from schemas.auth import LoginRequest
from services.auth_service import AuthService
from ui.session import set_actor
from utils.exceptions import AppError


def render_login_page(conn: sqlite3.Connection, config: AppConfig) -> None:
    """Render the login form and authenticate via AuthService."""
    st.subheader("Sign In")
    st.caption("Use your local IT Support account credentials to continue.")

    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username", placeholder="e.g. alice.smith")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In", type="primary")

    if not submitted:
        return

    try:
        payload = LoginRequest(username=username, password=password)
        actor = AuthService().login(conn, payload, config)
        set_actor(st.session_state, actor)
        st.rerun()
    except PydanticValidationError as exc:
        st.error(exc.errors()[0]["msg"])
    except AppError as exc:
        st.error(str(exc))
