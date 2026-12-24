# SQL Schema Specification — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-DB-003` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 5: Database Design *(14-Phase Roadmap)* |
| **Target Engine** | SQLite 3 (Python built-in `sqlite3`) |
| **Companion Docs** | [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md), [`ER_DIAGRAM.md`](ER_DIAGRAM.md) |
| **Date** | `2026-12-23` |

> [!NOTE]
> This document defines the **planned** SQLite DDL (`001_initial_schema.sql`) and seed SQL for review prior to Phase 7/8 implementation. No `.sql` or `.db` files have been generated yet.

---

## 1. Connection & Migration Bootstrap

Every SQLite connection opened by `database/connection.py` must run:

```sql
PRAGMA foreign_keys = ON;
```

Migration tracking table:

```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version    TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);
```

---

## 2. Planned Migration `001_initial_schema.sql`

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE CHECK (length(trim(username)) > 0),
    role          TEXT    NOT NULL CHECK (role IN ('Employee', 'IT Support Agent', 'Admin')),
    password_hash TEXT    NOT NULL CHECK (length(password_hash) > 0),
    password_salt TEXT    NOT NULL CHECK (length(password_salt) > 0),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL,
    updated_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL UNIQUE CHECK (length(trim(name)) > 0),
    is_active  INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_key      TEXT    NOT NULL UNIQUE CHECK (ticket_key LIKE 'TKT-%'),
    title           TEXT    NOT NULL CHECK (length(trim(title)) BETWEEN 5 AND 150),
    description     TEXT    NOT NULL CHECK (length(trim(description)) BETWEEN 10 AND 5000),
    category_id     INTEGER NOT NULL,
    priority        TEXT    NOT NULL DEFAULT 'Medium'
                            CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
    status          TEXT    NOT NULL DEFAULT 'Open'
                            CHECK (status IN (
                                'Open',
                                'Assigned',
                                'In Progress',
                                'Pending',
                                'Resolved',
                                'Closed',
                                'Reopened'
                            )),
    created_by      INTEGER NOT NULL,
    assigned_to     INTEGER NULL,
    resolution_note TEXT    NULL,
    created_at      TEXT    NOT NULL,
    updated_at      TEXT    NOT NULL,
    resolved_at     TEXT    NULL,
    closed_at       TEXT    NULL,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (created_by)  REFERENCES users(id)      ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (assigned_to) REFERENCES users(id)      ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS comments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id   INTEGER NOT NULL,
    author_id   INTEGER NOT NULL,
    body        TEXT    NOT NULL CHECK (length(trim(body)) BETWEEN 1 AND 3000),
    is_internal INTEGER NOT NULL DEFAULT 0 CHECK (is_internal IN (0, 1)),
    created_at  TEXT    NOT NULL,
    FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (author_id) REFERENCES users(id)   ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS ticket_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id  INTEGER NOT NULL,
    changed_by INTEGER NOT NULL,
    field_name TEXT    NOT NULL CHECK (length(trim(field_name)) > 0),
    old_value  TEXT    NULL,
    new_value  TEXT    NULL,
    changed_at TEXT    NOT NULL,
    FOREIGN KEY (ticket_id)  REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY (changed_by) REFERENCES users(id)   ON UPDATE RESTRICT ON DELETE RESTRICT
);

-- Indexes for role-scoped queries, search/filter, comments, history, and dashboard counts
CREATE INDEX IF NOT EXISTS idx_tickets_created_by
    ON tickets (created_by);

CREATE INDEX IF NOT EXISTS idx_tickets_assigned_to
    ON tickets (assigned_to);

CREATE INDEX IF NOT EXISTS idx_tickets_status_priority
    ON tickets (status, priority);

CREATE INDEX IF NOT EXISTS idx_tickets_category_id
    ON tickets (category_id);

CREATE INDEX IF NOT EXISTS idx_comments_ticket_internal
    ON comments (ticket_id, is_internal, created_at);

CREATE INDEX IF NOT EXISTS idx_history_ticket_changed_at
    ON ticket_history (ticket_id, changed_at);
```

---

## 3. Idempotent Category Seed SQL

Seeds the **6 approved default categories** (`DEC-005`) without duplicating on re-run:

```sql
INSERT OR IGNORE INTO categories (name, is_active, created_at, updated_at)
VALUES
    ('Hardware',          1, ?, ?),
    ('Software',          1, ?, ?),
    ('Network',           1, ?, ?),
    ('Access Management', 1, ?, ?),
    ('Email',             1, ?, ?),
    ('Other',             1, ?, ?);
```

*(Starter user accounts are seeded by `database/seed.py` using parameterized SQL and salted `hashlib.pbkdf2_hmac("sha256", ...)` hashes — never plaintext SQL literals.)*

---

## 4. `ticket_key` Generation Note

Because `SQLite` `AUTOINCREMENT` assigns `id` on `INSERT`, `ticket_repo.py` can generate `ticket_key` cleanly inside a single transaction using either:
1. A dedicated `ticket_sequence` or `MAX(id) + 1` inside an `IMMEDIATE` transaction, or
2. Inserting with a temporary unique placeholder and immediately updating `ticket_key = f"TKT-{row_id:04d}"` within the same uncommitted transaction.

Both approaches guarantee `TKT-0001`, `TKT-0002`, ... uniqueness with zero duplicate-key races.

---

## 5. Planned Migration `002_login_lockout.sql` (`DEC-011`)

Supports persistent failed-login tracking and temporary lockout (`LOGIN_MAX_ATTEMPTS=5`, `LOGIN_LOCKOUT_SECONDS=300`) across restarts:

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS login_lockouts (
    username        TEXT    PRIMARY KEY CHECK (length(trim(username)) > 0),
    failed_attempts INTEGER NOT NULL DEFAULT 0 CHECK (failed_attempts >= 0),
    locked_until    TEXT    NULL,
    updated_at      TEXT    NOT NULL
);
```

---

## 6. Planned Migration `003_ai_suggestions.sql` (`DEC-017`)

Append-only lightweight AI suggestion audit metadata (never stores raw prompts, internal notes, or full generated text):

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS ai_suggestions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id    INTEGER NULL REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    requested_by INTEGER NOT NULL REFERENCES users(id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    capability   TEXT    NOT NULL CHECK (capability IN ('classification', 'priority', 'summary', 'reply_draft')),
    model_name   TEXT    NOT NULL CHECK (length(trim(model_name)) > 0),
    status       TEXT    NOT NULL CHECK (status IN ('generated', 'accepted', 'rejected', 'unavailable', 'validation_failed')),
    created_at   TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ai_suggestions_ticket_created
    ON ai_suggestions (ticket_id, created_at);
```
