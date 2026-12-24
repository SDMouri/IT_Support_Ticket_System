---
description: SQLite3 database rules covering parameterized SQL, foreign keys, migrations, and audit integrity.
trigger: model_decision
---

# Database Rules (SQLite3)

- Use **Python's built-in `sqlite3` module only** — no PostgreSQL, MongoDB, or unapproved ORMs.
- Enable `PRAGMA foreign_keys = ON;` on every database connection.
- Use **parameterized SQL (`?` placeholders)** for every value in every query. Allow-list any dynamic `ORDER BY` column names.
- Manage schema changes with **numbered, idempotent SQL migration files** tracked in a `schema_migrations` table (`DEC-009`).
- Wrap multi-step writes (e.g., ticket update + append-only audit entry) in explicit transactions with rollback on error.
- Keep comments immutable (`DOM-BR-007`) and audit history append-only (`DOM-BR-008`). Deactivate users/categories instead of deleting historical records.
- Isolate all SQL inside `repositories/` modules; UI and services must not execute raw SQL directly.
