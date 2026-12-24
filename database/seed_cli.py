"""Explicit CLI script to apply migrations, seed default categories, and optionally seed configured accounts."""

from __future__ import annotations

from config.settings import get_settings
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from services.auth_service import AuthService


def main() -> None:
    """Run migrations and explicit env-configured seeding."""
    settings = get_settings()
    conn = get_connection(settings.db_path)
    try:
        apply_migrations(conn)
        seed_default_categories(conn)
        created = AuthService().seed_starter_accounts(conn, settings)
        print(f"Database ready. Starter accounts created: {created}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
