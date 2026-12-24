"""Thin Streamlit entry point for the Employee IT Support Ticket Management System.

Contains only application bootstrap, authentication gate, and page routing;
business logic, RBAC, and SQL live strictly in services/ and repositories/.
"""

from __future__ import annotations

import streamlit as st

from config.settings import get_settings
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from schemas.enums import Role
from services.auth_service import AuthService
from ui.pages.admin_categories import render_admin_categories_page
from ui.pages.admin_users import render_admin_users_page
from ui.pages.dashboard import render_dashboard_page
from ui.pages.login import render_login_page
from ui.pages.ticket_detail import render_ticket_detail_page
from ui.pages.tickets import render_tickets_page
from ui.session import get_actor
from utils.exceptions import AuthenticationError
from utils.logging_config import configure_logging


def bootstrap_application() -> None:
    """Load config, configure logging, apply SQLite migrations, and run explicit seeding."""
    settings = get_settings()
    configure_logging(settings.log_level)
    conn = get_connection(settings.db_path)
    try:
        apply_migrations(conn)
        seed_default_categories(conn)
        AuthService().seed_starter_accounts(conn, settings)
    finally:
        conn.close()


def main() -> None:
    """Render the thin Streamlit entry shell."""
    st.set_page_config(
        page_title="IT Support Ticket System",
        page_icon="🎫",
        layout="wide",
    )
    bootstrap_application()
    settings = get_settings()
    conn = get_connection(settings.db_path)
    auth_service = AuthService()

    try:
        st.title("Employee IT Support Ticket Management System")
        actor = get_actor(st.session_state)

        if actor is not None:
            try:
                actor = auth_service.verify_active_actor(conn, actor)
            except AuthenticationError:
                auth_service.logout(st.session_state)
                actor = None

        if actor is None:
            render_login_page(conn, settings)
            return

        with st.sidebar:
            st.markdown(f"**Signed in:** `{actor.username}`")
            st.markdown(f"**Role:** `{actor.role.value}`")
            nav_options = ["Dashboard", "Tickets"]
            if actor.role == Role.ADMIN:
                nav_options.extend(["User Management", "Category Management"])
            selected_page = st.radio("Navigation", options=nav_options)
            if st.button("Logout", use_container_width=True):
                auth_service.logout(st.session_state)
                st.rerun()

        if selected_page == "User Management":
            render_admin_users_page(conn, actor, settings)
        elif selected_page == "Category Management":
            render_admin_categories_page(conn, actor)
        elif selected_page == "Dashboard":
            render_dashboard_page(conn, actor)
        else:
            selected_ticket_id = st.session_state.get("selected_ticket_id")
            if selected_ticket_id is not None:
                render_ticket_detail_page(conn, actor, int(selected_ticket_id))
            else:
                render_tickets_page(conn, actor)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
