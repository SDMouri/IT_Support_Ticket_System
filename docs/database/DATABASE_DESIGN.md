# Database Design — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-DB-001` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 5: Database Design *(14-Phase Roadmap)* |
| **Authoritative Inputs** | [`BUSINESS_REQUIREMENTS.md`](../requirements/BUSINESS_REQUIREMENTS.md), [`FRD.md`](../requirements/FRD.md), [`SYSTEM_ARCHITECTURE.md`](../architecture/SYSTEM_ARCHITECTURE.md), [`DECISIONS.md`](../project/DECISIONS.md) |
| **Companion Docs** | [`ER_DIAGRAM.md`](ER_DIAGRAM.md), [`SQL_SCHEMA.md`](SQL_SCHEMA.md) |
| **Date** | `2026-12-23` |

---

## 1. Design Principles & Constraints

- **Engine (`BR-006`, `DEC-008`):** Python's built-in `sqlite3` module only (no PostgreSQL, MongoDB, or external ORMs).
- **Referential Integrity (`RULE-004`, `DEC-009`):** Execute `PRAGMA foreign_keys = ON;` on every SQLite connection.
- **SQL Injection Defense (`RULE-004`):** 100% parameterized queries (`?` placeholders) in `repositories/`; dynamic `ORDER BY` columns strictly allow-listed.
- **Normalization:** Third Normal Form (3NF) — categories are normalized into `categories` (enabling Admin add/rename/disable without breaking historical tickets); users, tickets, comments, and audit history are cleanly separated.
- **Soft Deactivation (`DOM-BR-003`, `FR-018`):** Users and categories use `is_active` flags instead of `DELETE`, preserving foreign-key integrity for historical tickets, comments, and audit logs.
- **Immutability & Auditability (`DOM-BR-007`, `DOM-BR-008`):** `comments` are immutable (no edit/delete); `ticket_history` is append-only and written inside the same transaction as ticket mutations.
- **No Silent Resolution of Open PBCs:** `PBC-002`, `PBC-003`, `PBC-007`, `PBC-008`, `PBC-011`, and `PBC-013` remain explicitly tracked in Section 6 without inventing business rules.

---

## 2. Logical Tables Overview

| Table | Purpose | Primary Key | Key Foreign Keys | `FR` Trace |
| :--- | :--- | :--- | :--- | :--- |
| **`schema_migrations`** | Tracks applied numbered SQL migrations (`DEC-009`) | `version` (`TEXT`) | — | `NFR-012` |
| **`users`** | Stores user accounts, roles, active flag, and salted PBKDF2-HMAC-SHA256 credentials | `id` (`INTEGER`) | — | `FR-001`–`FR-008`, `NFR-011` |
| **`categories`** | Stores ticket categories (`6` default seeds + Admin-managed) | `id` (`INTEGER`) | — | `FR-009`, `FR-017`, `FR-018` |
| **`tickets`** | Core IT support tickets (`TKT-xxxx`, 7 statuses, 4 priorities, UTC timestamps) | `id` (`INTEGER`) | `category_id → categories.id`, `created_by → users.id`, `assigned_to → users.id` | `FR-009`–`FR-017`, `FR-019`–`FR-022` |
| **`comments`** | Immutable public replies (`is_internal = 0`) and IT-only internal notes (`is_internal = 1`) | `id` (`INTEGER`) | `ticket_id → tickets.id`, `author_id → users.id` | `FR-023`–`FR-026` |
| **`ticket_history`** | Append-only audit trail for ticket creation and field/status/assignment changes | `id` (`INTEGER`) | `ticket_id → tickets.id`, `changed_by → users.id` | `FR-027`, `FR-028`, `NFR-013` |
| **`login_lockouts`** | Persistent failed-login attempt counter & temporary lockout timestamp (`002_login_lockout.sql`) | `username` (`TEXT`) | — *(keyed by normalized username)* | `FR-001`, `DEC-011` |
| **`ai_suggestions`** | Append-only AI suggestion audit metadata (`003_ai_suggestions.sql`, no raw prompts/text) | `id` (`INTEGER`) | `ticket_id → tickets.id` (nullable), `requested_by → users.id` | `FR-038`, `DEC-017` |

*(Optional `ai_suggestions` metadata table is **deferred** pending `PBC-011` decision — see Section 6.)*

---

## 3. Detailed Table Specifications & Constraints

### 3.1 `schema_migrations`
Tracks executed `.sql` migration files so migrations are idempotent and never re-applied.
- `version TEXT PRIMARY KEY` (e.g., `'001_initial'`)
- `applied_at TEXT NOT NULL` (UTC ISO-8601)

### 3.2 `users`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `username TEXT NOT NULL UNIQUE` (trimmed non-empty; exact max length/charset: `PBC-002`)
- `role TEXT NOT NULL CHECK (role IN ('Employee', 'IT Support Agent', 'Admin'))` (`DEC-002`)
- `password_hash TEXT NOT NULL` (hex/encoded `pbkdf2_hmac("sha256", ...)` digest)
- `password_salt TEXT NOT NULL` (unique per-user cryptographic salt)
- `is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))`
- `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL` (UTC ISO-8601)
- **Security Rule:** `password_hash` and `password_salt` are queried only in `AuthService` verification and **never** returned in `UserPublicDTO` or `ActorContext`.

### 3.3 `categories`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `name TEXT NOT NULL UNIQUE` *(case-insensitive uniqueness check in service/collation: `PBC-002`)*
- `is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))`
- `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL`

### 3.4 `tickets`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `ticket_key TEXT NOT NULL UNIQUE` (e.g., `'TKT-0001'`; generated deterministically from `id` or sequence within transaction)
- `title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 5 AND 150)`
- `description TEXT NOT NULL CHECK (length(trim(description)) BETWEEN 10 AND 5000)`
- `category_id INTEGER NOT NULL REFERENCES categories(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `priority TEXT NOT NULL DEFAULT 'Medium' CHECK (priority IN ('Low', 'Medium', 'High', 'Critical'))`
- `status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Assigned', 'In Progress', 'Pending', 'Resolved', 'Closed', 'Reopened'))`
- `created_by INTEGER NOT NULL REFERENCES users(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `assigned_to INTEGER NULL REFERENCES users(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `resolution_note TEXT NULL` *(required non-blank in service layer when `status = 'Resolved'`; max length: `PBC-002`)*
- `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL`, `resolved_at TEXT NULL`, `closed_at TEXT NULL`

### 3.5 `comments`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `author_id INTEGER NOT NULL REFERENCES users(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `body TEXT NOT NULL CHECK (length(trim(body)) BETWEEN 1 AND 3000)`
- `is_internal INTEGER NOT NULL DEFAULT 0 CHECK (is_internal IN (0, 1))`
- `created_at TEXT NOT NULL` (UTC ISO-8601)

### 3.6 `ticket_history`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `changed_by INTEGER NOT NULL REFERENCES users(id) ON UPDATE RESTRICT ON DELETE RESTRICT`
- `field_name TEXT NOT NULL` (e.g., `'created'`, `'status'`, `'priority'`, `'category_id'`, `'assigned_to'`, `'title'`, `'description'`)
- `old_value TEXT NULL`
- `new_value TEXT NULL`
- `changed_at TEXT NOT NULL` (UTC ISO-8601)

---

## 4. Indexing Strategy

Indexes target the primary query patterns in `FR-001`, `FR-010`, `FR-011`, `FR-025`, `FR-028`, and `FR-029`:

| Index Name | Table & Column(s) | Purpose |
| :--- | :--- | :--- |
| `idx_tickets_created_by` | `tickets(created_by)` | `Employee` own-ticket listing & dashboard counts (`FR-011`, `FR-029`) |
| `idx_tickets_assigned_to` | `tickets(assigned_to)` | Agent/Admin filter by assignee (`FR-011`) |
| `idx_tickets_status_priority` | `tickets(status, priority)` | Dashboard aggregations & status/priority filtering (`FR-011`, `FR-029`) |
| `idx_tickets_category_id` | `tickets(category_id)` | Category filtering (`FR-011`) |
| `idx_comments_ticket_internal` | `comments(ticket_id, is_internal, created_at)` | Fast role-scoped comment retrieval (`FR-025`) |
| `idx_history_ticket_changed_at` | `ticket_history(ticket_id, changed_at)` | Chronological ticket audit history (`FR-028`) |

*(Note: `users.username`, `categories.name`, and `tickets.ticket_key` already receive automatic unique indexes from `UNIQUE` constraints.)*

---

## 5. Schema Migration & Seeding Strategy (`DEC-009`)

1. **Numbered SQL Scripts:** Store migrations under `database/migrations/` as sequential `.sql` files (e.g., `001_initial_schema.sql`).
2. **Idempotent Runner (`database/migrator.py`):**
   - Connect to `DB_PATH` with `PRAGMA foreign_keys = ON;`.
   - Ensure `schema_migrations` exists (`CREATE TABLE IF NOT EXISTS ...`).
   - Read `schema_migrations` to determine already-applied versions.
   - Execute each pending migration in filename order inside an explicit transaction, then insert its version into `schema_migrations`.
3. **Idempotent Seeding (`database/seed.py`):**
   - Seed the **6 approved default categories** (`Hardware`, `Software`, `Network`, `Access Management`, `Email`, `Other`) using `INSERT OR IGNORE` so re-runs never duplicate rows.
   - Seed **one starter account per approved role** (`Employee`, `IT Support Agent`, `Admin`) using salted PBKDF2-HMAC-SHA256 hashes (`FR-004`), skipping if the username already exists.
4. **Concurrency / Connection Hygiene:**
   - Set SQLite `timeout` (e.g., busy timeout) on connections and wrap multi-table writes (`tickets` + `ticket_history`) in atomic transactions with rollback on failure (`EXC-012`).

---

## 6. Unresolved Database-Related Clarifications (`PBC`)

Per strict governance (`RULE-002`, `BR-021`), the following open items are **not** silently decided:

| `PBC` ID | Topic | Current Design Handling | Approval Needed Before Implementation |
| :--- | :--- | :--- | :--- |
| **`PBC-002`** | Field Bounds & Extra User Profile Columns | **Resolved (`DEC-011`, `DEC-012`):** Username rules (`DEC-011`); no extra `users` profile columns; category names 2–50 chars (case-insensitive unique via `lower(name)`); `resolution_note` 1–2,000 chars. No DB migration needed. | Approved (`2026-12-23`). |
| **`PBC-003`** | Starter Account Defaults, Password Policy & PBKDF2 Iterations | **Resolved (`DEC-011`):** Explicit env/CLI seeding (`A1`), 15–128 char password policy (`C4`), `600,000` PBKDF2 iterations configurable for tests (`D1`), and failed-login lockout. | Approved (`2026-12-23`). |
| **`PBC-007`** | `Pending → In Progress` Trigger | **Resolved (`DEC-014`):** Explicit action only; comments do not auto-transition status. | Approved (`2026-12-23`). |
| **`PBC-008`** | `Closed → Open` Timestamp Reset | **Resolved (`DEC-015`):** Clears both `closed_at` and `resolved_at`, preserving `ticket_history`. No DB migration needed. | Approved (`2026-12-23`). |
| **`PBC-011`** | AI Suggestion Metadata Persistence (`FR-038`) | **Resolved (`DEC-017`):** Persist lightweight append-only metadata in `ai_suggestions` (`003_ai_suggestions.sql`); no raw prompts, internal notes, or full text stored. | Approved (`2026-12-23`). |
| **`PBC-013`** | Transitions for `Assigned` and `Reopened` | **Confirmed Unresolved (`DEC-018`):** Both statuses remain in `tickets.status` `CHECK` constraint (`DEC-005`), while service layer enforces strictly the **12 approved transitions**. | Deferred (`DEC-018`). |
