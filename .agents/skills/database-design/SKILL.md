---
name: database-design
description: Use this skill when creating or updating SQLite migrations, seed scripts, or repository queries to preserve foreign keys, parameterized SQL, and audit integrity.
---

# Database & Migration Workflow

1. **Built-in `sqlite3` only:** Never introduce PostgreSQL, MongoDB, or unapproved ORMs.
2. **Connection Hygiene:** Always execute `PRAGMA foreign_keys = ON;` on every new SQLite connection.
3. **Migrations:** Add sequential `.sql` files under `database/migrations/` and track applied versions in `schema_migrations`.
4. **Parameterized SQL:** Use `?` placeholders for all values; allow-list dynamic `ORDER BY` columns.
5. **Atomic Audit Writes:** Wrap ticket mutations and `ticket_history` inserts in a single transaction with rollback on error.
6. **Immutability & Soft Deactivation:** Keep `comments` immutable and `ticket_history` append-only; use `is_active = 0` on `users` and `categories` instead of `DELETE`.
