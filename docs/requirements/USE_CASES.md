# Use Case Specification — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-REQ-004` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 3: Use Case Documentation |
| **Authoritative Inputs** | [`BUSINESS_REQUIREMENTS.md`](BUSINESS_REQUIREMENTS.md), [`FRD.md`](FRD.md), [`DECISIONS.md`](../project/DECISIONS.md), [`PROJECT_STATUS.md`](../project/PROJECT_STATUS.md) |
| **Date** | `2026-12-23` |

---

## 1. Use Case Overview

This document captures end-to-end actor interactions for the MVP **Employee IT Support Ticket Management System** (`UC-001`–`UC-020`), covering authentication, user management, ticket lifecycle, classification, priority, assignment, public/internal comments, activity history, dashboard/reports boundaries, and assistive local AI (Ollama + Llama).

- **Role Model (`DEC-002`):** Strictly 3 approved roles — `Employee`, `IT Support Agent`, `Admin` *(covers IT Managers / System Administrators)*.
- **Architecture Boundary (`DEC-004`):** Streamlit UI invokes internal Python services directly; **no inbound REST API**.
- **AI Safety (`DEC-007`):** AI provides validated suggestions only; human approval is required; core operations work when Ollama is unavailable.
- **Unresolved Details:** Marked explicitly as `Pending Business Clarification` (`PBC-002`–`PBC-012` in [`FRD.md`](FRD.md) Sec. 15.2).

---

## 2. Actors and Responsibilities

| Actor | Type | Responsibilities |
| :--- | :--- | :--- |
| **`Employee`** | Human (Primary) | Logs in/out; creates, views, searches, and edits own `Open` tickets; cancels own `Open` tickets (`Open → Closed`); replies/closes/reopens own `Resolved` tickets; adds/views public comments & public history; views own dashboard counts; optionally requests AI classification/priority on own draft and AI summary of own tickets (**public content only**). |
| **`IT Support Agent`** | Human (Primary) | Logs in/out; views/searches all tickets; updates category, priority, and assignment; performs workflow transitions (**excluding `Open → Closed` and `Closed → Open`**); adds/views public comments and internal IT-only notes; views full history and team dashboard; uses all 4 assistive AI capabilities. |
| **`Admin`** *(incl. IT Managers / System Administrators)* | Human (Primary) | Holds all operational ticket capabilities plus user account management, category management, title/description editing on any ticket, `Open → Closed` cancellation, and **`Closed → Open`** reopening. |
| **`System`** | Internal Software | Enforces server-side RBAC, Pydantic v2 validation, salted PBKDF2-HMAC-SHA256 hashing, parameterized SQLite persistence, and append-only audit logging. |
| **`Ollama Local AI Service`** | External Local Service (Secondary) | Processes local Llama inference requests for classification, priority recommendation, summarization, and response suggestion over local HTTP (`OLLAMA_BASE_URL`). Optional/non-blocking if offline. |

---

## 3. Use Case Diagram

```mermaid
flowchart LR
    EMP["Employee"]
    AGT["IT Support Agent"]
    ADM["Admin (incl. IT Manager)"]
    OLL["Ollama Local AI Service"]

    subgraph SYS["Employee IT Support Ticket Management System (Streamlit + SQLite3)"]
        subgraph AUTH["Auth & Admin"]
            UC01["UC-001: Log In"]
            UC02["UC-002: Log Out"]
            UC03["UC-003: Manage Users"]
            UC10["UC-010: Manage Categories"]
        end

        subgraph TKT["Tickets & Workflow"]
            UC04["UC-004: Create Ticket"]
            UC05["UC-005: List / Search / Filter Tickets"]
            UC06["UC-006: View Ticket Details"]
            UC07["UC-007: Edit Title & Description"]
            UC08["UC-008: Transition Ticket Status"]
            UC09["UC-009: Update Category"]
            UC11["UC-011: Update Priority"]
            UC12["UC-012: Assign / Reassign Ticket"]
        end

        subgraph COL["Comments, Audit & Analytics"]
            UC13["UC-013: Add Public Comment"]
            UC14["UC-014: Manage Internal Notes"]
            UC15["UC-015: View Activity History"]
            UC16["UC-016: View Summary Dashboard"]
            UC17["UC-017: Reports Scope Boundary (Out of MVP)"]
        end

        subgraph AI["Assistive Local AI"]
            UC18["UC-018: AI Classification & Priority"]
            UC19["UC-019: AI Ticket Summary"]
            UC20["UC-020: AI Response Suggestion"]
        end
    end

    EMP --> UC01 & UC02 & UC04 & UC05 & UC06 & UC07 & UC08 & UC13 & UC15 & UC16
    EMP --> UC18 & UC19

    AGT --> UC01 & UC02 & UC04 & UC05 & UC06 & UC08 & UC09 & UC11 & UC12 & UC13 & UC14 & UC15 & UC16
    AGT --> UC18 & UC19 & UC20

    ADM --> UC01 & UC02 & UC03 & UC04 & UC05 & UC06 & UC07 & UC08 & UC09 & UC10 & UC11 & UC12 & UC13 & UC14 & UC15 & UC16
    ADM --> UC18 & UC19 & UC20

    UC18 & UC19 & UC20 -.-> OLL
```

---

## 4. Detailed Use Cases

### 4.1 Authentication & User Management

#### `UC-001`: Log In
- **Actors:** Primary: Unauthenticated User (`Employee`, `IT Support Agent`, `Admin`). Secondary: `System`.
- **FRD / Rules:** `FR-001`, `FR-003`, `FR-004` | `DEC-003`, `DOM-BR-001`–`DOM-BR-004`.
- **Preconditions:** SQLite DB initialized with migrations and seeded starter accounts (idempotent, hashed via salted `pbkdf2_hmac`).
- **Postconditions:** Authenticated session holds user ID, username, and role (no password hash/salt); unauthenticated access blocked elsewhere.
- **Main Flow:**
  1. User opens app and sees only the login screen.
  2. User submits `username` and `password`.
  3. System trims/lowercases `username` (3–32 chars, `^[A-Za-z0-9._-]+$`), checks failed-login lockout/throttling, fetches user via parameterized SQL, verifies salted PBKDF2-HMAC-SHA256 hash (`600,000` default iterations, configurable for tests) in constant time, and confirms `is_active = True`.
  4. System resets failed-login count, creates authenticated session, and loads role-scoped home view.
- **Alternative Flow:** *A1 (Explicit Starter Seeding):* When `SEED_DEMO_DATA=true` and `.env` credentials are provided, CLI/startup seeding creates missing starter accounts idempotently (never silently created).
- **Exception Flows:**
  - *E1 (Invalid Credentials / Repeated Failures):* Rejects login with generic safe message; triggers temporary lockout after repeated failures; no session created.
  - *E2 (`EXC-001` — Deactivated Account):* Rejects login with deactivated-account notice.
- **Business Rules:** Passwords never stored/logged plaintext; server-side auth checked on every service call.

#### `UC-002`: Log Out
- **Actors:** Primary: Any Authenticated User. Secondary: `System`.
- **FRD / Rules:** `FR-002` | `DEC-003`, `DOM-BR-004`.
- **Preconditions:** User has an active authenticated session.
- **Postconditions:** Session identity, role, and cached UI/AI state cleared; user returned to login screen.
- **Main Flow:**
  1. User clicks **Logout**.
  2. System clears authenticated user context and temporary AI suggestions from session state.
  3. System redirects to login view.
- **Alternative Flow:** None.
- **Exception Flows:** *E1 (Expired/Missing Session):* Protected service call rejects and forces login view.
- **Business Rules:** Logging out clears all role-scoped state so subsequent calls cannot reuse prior identity.

#### `UC-003`: Manage User Accounts
- **Actors:** Primary: `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-005`–`FR-008` | `DEC-002`, `DOM-BR-002`, `DOM-BR-003`.
- **Preconditions:** Actor is authenticated as active `Admin`.
- **Postconditions:** User list viewed, or account created/role updated/active flag toggled without deleting historical records.
- **Main Flow:**
  1. Admin opens User Management and views all accounts (safe display fields only — no hashes/salts).
  2. Admin chooses one action:
     - **Create:** Submits unique `username`, `role` (`Employee` / `IT Support Agent` / `Admin`), and initial `password` → hashed and stored `is_active = True`.
     - **Update Role:** Selects target user and new role → updated immediately for subsequent checks.
     - **Activate / Deactivate:** Toggles `is_active` → deactivated users blocked from login & new assignments; history preserved.
- **Alternative Flow:** *A1 (Reactivate):* Admin sets `is_active = True`, restoring user login capability.
- **Exception Flows:**
  - *E1 (Unauthorized Role):* `Employee` or `IT Support Agent` calling service is denied.
  - *E2 (`EXC-009` — Duplicate Username):* Rejected with validation message (case-insensitive).
  - *E3 (Invalid Role / Bounds):* Rejected by Pydantic validation (username 3–32 chars `^[A-Za-z0-9._-]+$`, password 15–128 chars).
  - *E4 (Last Active Admin):* Deactivating or demoting the last active `Admin` is blocked (`DEC-011`).
- **Business Rules:** Extra profile fields (`PBC-002`) remain `Pending Business Clarification`.

---

### 4.2 Tickets, Classification, Priority & Assignment

#### `UC-004`: Create IT Support Ticket
- **Actors:** Primary: `Employee`, `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-009`, `FR-019`, `FR-027` | `DEC-005`, `DOM-BR-008`, `BAC-001`.
- **Preconditions:** Actor is authenticated and active; at least one active category exists.
- **Postconditions:** Ticket saved with unique `TKT-xxxx` key, status `Open`, `created_by = actor.id`, `assigned_to = NULL`, UTC timestamps, and creation audit entry.
- **Main Flow:**
  1. User enters `title` (5–150 chars), `description` (10–5,000 chars), active `category`, and optional `priority` (`Low`/`Medium`/`High`/`Critical`; default `Medium`).
  2. System validates inputs with Pydantic and verifies category is active.
  3. System generates sequential `TKT-xxxx` key, persists ticket with status `Open`, and appends creation audit entry in the same transaction.
  4. System displays confirmation with generated `TKT-xxxx` key.
- **Alternative Flow:** *A1 (AI Draft Assist):* User optionally runs `UC-018` on draft text, reviews suggestion, and explicitly accepts/edits before submitting.
- **Exception Flows:**
  - *E1 (Validation Error):* Blank/out-of-range title or description, or invalid priority rejected.
  - *E2 (Inactive/Unknown Category):* Rejected without creating ticket.
  - *E3 (`EXC-012` — DB Failure):* Transaction rolled back; safe error shown.
- **Business Rules:** Initial status is always `Open`. Category/priority selection nuance for Employees noted in `PBC-005`.

#### `UC-005`: List, Search, Filter & Sort Tickets
- **Actors:** Primary: `Employee`, `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-011` | `DEC-006`, `RULE-004`, `DOM-BR-004`.
- **Preconditions:** Actor is authenticated.
- **Postconditions:** Read-only; matching role-scoped tickets returned.
- **Main Flow:**
  1. User views ticket list and optionally supplies filters (`status`, `priority`, `category`, `assigned_to`), keyword search (`ticket_key`/title/description), and allow-listed `sort_by`.
  2. System forces `created_by = actor.id` for `Employee` callers before applying filters.
  3. System runs parameterized SQL query and renders matching rows.
- **Alternative Flow:** *A1 (No Matches):* Returns clean empty state.
- **Exception Flows:** *E1 (Invalid Filter/Sort Field):* Rejected against enums/allow-list.
- **Business Rules:** Default sort `updated_at DESC`, page size `20` via `limit`/`offset` (`DEC-013`).

#### `UC-006`: View Ticket Details
- **Actors:** Primary: `Employee` (own only), `IT Support Agent` (all), `Admin` (all). Secondary: `System`.
- **FRD / Rules:** `FR-010`, `FR-025`, `FR-028` | `DEC-002`, `DOM-BR-004`, `DOM-BR-006`.
- **Preconditions:** Actor is authenticated; ticket exists.
- **Postconditions:** Read-only; role-appropriate ticket, comments, and history shown.
- **Main Flow:**
  1. User selects a ticket by ID or `TKT-xxxx`.
  2. System checks ownership if caller is `Employee`.
  3. System loads ticket fields, role-filtered comments (`is_internal = False` only for `Employee`), and role-filtered activity history.
  4. UI renders ticket details and permitted actions.
- **Alternative Flow:** None.
- **Exception Flows:**
  - *E1 (`EXC-002` — Cross-Ticket Access):* `Employee` requesting another employee's ticket is denied.
  - *E2 (Not Found):* Safe not-found message displayed.
- **Business Rules:** Internal notes never leave the service layer for `Employee` callers.

#### `UC-007`: Edit Ticket Title & Description
- **Actors:** Primary: `Employee` (own `Open` ticket only), `Admin` (any ticket). Secondary: `System`.
- **FRD / Rules:** `FR-012`, `FR-027` | `DEC-002`, `DEC-005`, `DOM-BR-008`.
- **Preconditions:** Actor is authenticated; ticket exists.
- **Postconditions:** Updated `title`/`description` and `updated_at` saved; audit entry appended per changed field.
- **Main Flow:**
  1. Authorized user submits updated `title` (5–150 chars) and/or `description` (10–5,000 chars).
  2. System verifies `Employee` owns the ticket and `status == Open` (or actor is `Admin`).
  3. System validates bounds via Pydantic, saves updates, updates `updated_at`, and appends audit rows.
- **Alternative Flow:** None.
- **Exception Flows:**
  - *E1 (`EXC-002` / Non-`Open` / Agent Attempt):* Rejected at service layer; `IT Support Agent` cannot edit title/description.
  - *E2 (Validation Error):* Invalid lengths/blank text rejected.
- **Business Rules:** Employees lose edit rights once status leaves `Open`.

#### `UC-008`: Transition Ticket Status
- **Actors:** Primary: `Employee` (own ticket per matrix), `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-013`–`FR-016`, `FR-027` | `DEC-005`, `DOM-BR-008`, `BAC-003`, `BAC-004`.
- **Preconditions:** Actor is authenticated; ticket exists.
- **Postconditions:** Ticket status, relevant timestamps (`resolved_at`, `closed_at`, `updated_at`), conditional note/comment, and audit entry saved atomically.
- **Main Flow:**
  1. User selects a target `next_status` and provides required note/comment if applicable.
  2. System validates `(current_status, next_status, actor.role)` against the approved matrix (Section 5).
  3. System validates conditional preconditions (`resolution_note` non-blank for `Resolved`; public comment for `Open → Pending` and `Resolved → Open`).
  4. System updates status/timestamps and writes append-only audit entry in one transaction.
- **Alternative Flows:**
  - *A1 (Cancel Own Open Ticket — `FR-016`):* `Employee` (own) or `Admin` moves `Open → Closed`, setting `closed_at`.
  - *A2 (Reopen Resolved — `FR-015`):* `Employee` (own), `IT Support Agent`, or `Admin` moves `Resolved → Open` with comment; clears `resolved_at`.
  - *A3 (Reopen Closed — `FR-015`):* `Admin` only moves `Closed → Open`; clears both `closed_at` and `resolved_at` while preserving `ticket_history` (`DEC-015`).
- **Exception Flows:**
  - *E1 (Agent `Open → Closed` Denied):* `IT Support Agent` attempting `Open → Closed` is rejected per approved matrix.
  - *E2 (`EXC-004` — Missing Resolution Note):* Moving to `Resolved` without non-blank `resolution_note` rejected.
  - *E3 (`EXC-005` — Non-Admin `Closed → Open`):* Rejected for `Employee` and `IT Support Agent`.
  - *E4 (`EXC-006` — Invalid Jump):* Disallowed transitions (e.g., `Open → Resolved`) rejected; no audit row created.
  - *E5 (Missing Required Comment):* `Open → Pending` or `Resolved → Open` without a non-blank public comment is rejected; status remains unchanged and no audit row is created.
- **Business Rules:** `Pending → In Progress` requires an explicit action (`DEC-014`; commenting alone does not auto-transition); `resolution_note` is 1–2,000 chars (`DEC-012`).

#### `UC-009`: Update Ticket Category
- **Actors:** Primary: `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-017`, `FR-027` | `DEC-002`, `DEC-005`, `DOM-BR-008`.
- **Preconditions:** Actor is active Agent/Admin; ticket and active target category exist.
- **Postconditions:** Ticket category updated, `updated_at` refreshed, audit row appended.
- **Main Flow:**
  1. Agent/Admin selects a new active category and saves.
  2. System checks role, verifies target category is active, updates ticket, and logs audit entry.
- **Alternative Flow:** *A1 (AI Suggestion):* User runs `UC-018` first and explicitly applies suggestion here.
- **Exception Flows:**
  - *E1 (Unauthorized Role):* `Employee` denied.
  - *E2 (Disabled/Missing Category):* Rejected.
- **Business Rules:** Only active categories may be assigned.

#### `UC-010`: Manage Ticket Categories
- **Actors:** Primary: `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-018` | `DEC-002`, `DEC-005`, `BAC-005`.
- **Preconditions:** Actor is active `Admin`; 6 default categories seeded (`Hardware`, `Software`, `Network`, `Access Management`, `Email`, `Other`).
- **Postconditions:** Category added, renamed, enabled, or disabled; historical ticket FKs preserved.
- **Main Flow:**
  1. Admin adds a unique category, renames an existing one, or toggles `is_active`.
  2. System validates uniqueness and persists change.
- **Alternative Flow:** *A1 (Disable In-Use Category — `EXC-008`):* Disabled category disappears from new/update choices while old tickets still display it cleanly.
- **Exception Flows:**
  - *E1 (Unauthorized Role):* `Employee`/`IT Support Agent` denied.
  - *E2 (`EXC-009` — Duplicate Name):* Rejected safely.
- **Business Rules:** Category names are 2–50 chars with case-insensitive uniqueness (`DEC-012`).

#### `UC-011`: Update Ticket Priority
- **Actors:** Primary: `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-020`, `FR-027` | `DEC-002`, `DEC-005`, `DOM-BR-008`.
- **Preconditions:** Actor is active Agent/Admin; ticket exists.
- **Postconditions:** Ticket priority updated, `updated_at` refreshed, audit row appended.
- **Main Flow:**
  1. Agent/Admin selects new priority (`Low`, `Medium`, `High`, `Critical`) and saves.
  2. System checks role, validates enum, updates ticket, and logs audit entry.
- **Alternative Flow:** *A1 (AI Suggestion):* User runs `UC-018` first and explicitly accepts suggestion here.
- **Exception Flows:**
  - *E1 (Unauthorized Role):* `Employee` denied.
  - *E2 (Invalid Priority):* Rejected by Pydantic enum check.
- **Business Rules:** Priority values limited to approved 4-level enum.

#### `UC-012`: Self-Assign or Assign / Reassign Ticket
- **Actors:** Primary: `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-021`, `FR-022`, `FR-027` | `DEC-002`, `DEC-005`, `DOM-BR-008`, `BAC-003`.
- **Preconditions:** Actor is active Agent/Admin; ticket exists.
- **Postconditions:** `assigned_to` updated (to self, active Agent/Admin, or `NULL` unassigned); `updated_at` refreshed; audit row appended.
- **Main Flow:**
  1. Agent/Admin selects **Assign to Me** (`FR-021`) or picks an active `IT Support Agent` / `Admin` (or unassigned) (`FR-022`).
  2. System checks caller role, verifies target user is active and holds `IT Support Agent` or `Admin` role, saves assignment, and appends audit entry.
- **Alternative Flow:** *A1 (Unassign):* Sets `assigned_to = NULL` when returning ticket to queue.
- **Exception Flows:**
  - *E1 (Unauthorized Role):* `Employee` denied.
  - *E2 (`EXC-007` — Invalid Assignee):* Assigning to an `Employee` or inactive user is rejected.
- **Business Rules:** Only active `IT Support Agent` or `Admin` accounts may own tickets.

---

### 4.3 Comments, History, Dashboard & Reports

#### `UC-013`: Add Public Comment
- **Actors:** Primary: `Employee` (own tickets), `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-023`, `FR-025`, `FR-026` | `DEC-006`, `DOM-BR-005`–`DOM-BR-007`.
- **Preconditions:** Actor is authenticated; ticket exists; caller permitted to access ticket.
- **Postconditions:** Public comment (`is_internal = False`) persisted immutably; ticket `updated_at` refreshed.
- **Main Flow:**
  1. User writes reply (1–3,000 chars, non-blank) and submits as public comment.
  2. System checks ticket access (ownership if `Employee`), validates body via Pydantic, inserts immutable row (`is_internal = False`), and updates `updated_at`.
- **Alternative Flow:** *A1 (From AI Draft):* Agent/Admin edits and submits a draft produced by `UC-020`.
- **Exception Flows:**
  - *E1 (`EXC-002` — Cross-Ticket Comment):* `Employee` denied on another employee's ticket.
  - *E2 (Validation Error):* Blank or >3,000-character body rejected.
- **Business Rules:** Comments cannot be edited or deleted in MVP (`FR-026`). Comments display chronologically (`created_at ASC`, `DEC-013`), and posting a comment does not auto-transition status (`DEC-014`).

#### `UC-014`: Add & View Internal (IT-Only) Notes
- **Actors:** Primary: `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-024`, `FR-025`, `FR-026` | `DEC-006`, `DOM-BR-005`–`DOM-BR-007`, `BAC-002`, `BAC-003`.
- **Preconditions:** Actor is active `IT Support Agent` or `Admin`; ticket exists.
- **Postconditions:** Internal note (`is_internal = True`) stored immutably and hidden from all `Employee` views and `Employee` AI prompts.
- **Main Flow:**
  1. Agent/Admin submits note (1–3,000 chars) marked as **Internal (IT-only)**.
  2. System validates role (`!= Employee`) and body bounds, saves row with `is_internal = True`, and updates `updated_at`.
  3. Agent/Admin views internal notes clearly labeled alongside public replies.
- **Alternative Flow:** None.
- **Exception Flows:**
  - *E1 (`EXC-003` — Employee Attempt):* Service rejects `Employee` creating or querying `is_internal = True` comments.
  - *E2 (Validation Error):* Blank or >3,000-character body rejected.
- **Business Rules:** Notes are immutable; `is_internal = True` rows are stripped server-side for `Employee` callers.

#### `UC-015`: View Ticket Activity History
- **Actors:** Primary: `Employee` (own tickets, public changes only), `IT Support Agent` (all), `Admin` (all). Secondary: `System`.
- **FRD / Rules:** `FR-027`, `FR-028` | `DEC-002`, `DOM-BR-006`, `DOM-BR-008`, `BAC-004`.
- **Preconditions:** Actor is authenticated; ticket exists; caller has ticket view access.
- **Postconditions:** Read-only chronological audit trail displayed.
- **Main Flow:**
  1. User opens ticket activity history.
  2. System enforces ownership if caller is `Employee` and excludes any internal-note metadata.
  3. System returns append-only entries (`field_name`, `old_value`, `new_value`, `changed_by`, UTC `changed_at`).
- **Alternative Flow:** None.
- **Exception Flows:** *E1 (`EXC-002`):* `Employee` denied access to another employee's ticket history.
- **Business Rules:** Audit rows are append-only; failed mutations never create audit rows.

#### `UC-016`: View Role-Scoped Summary Dashboard
- **Actors:** Primary: `Employee`, `IT Support Agent`, `Admin`. Secondary: `System`.
- **FRD / Rules:** `FR-029` | `DEC-002`, `DEC-006`.
- **Preconditions:** Actor is authenticated.
- **Postconditions:** Read-only aggregated counts displayed.
- **Main Flow:**
  1. User opens Dashboard.
  2. System aggregates ticket counts via parameterized SQL: own tickets only for `Employee`; all tickets for `IT Support Agent` / `Admin`.
  3. UI displays counts for all 7 statuses and all 4 priorities (`0` if none).
- **Alternative Flow:** *A1 (No Tickets):* Displays `0` across all metrics cleanly.
- **Exception Flows:** *E1 (DB Error):* Safe generic error without stack trace.
- **Business Rules:** Counts always enforce server-side role scoping.

#### `UC-017`: Reports Scope Boundary *(Out of MVP Scope)*
- **Actors:** `Pending Business Clarification`.
- **FRD / Rules:** `FR-030` | `DEC-006`, `BR-021`.
- **Preconditions / Postconditions:** N/A — not implemented in MVP.
- **Main Flow:** Not applicable in MVP; users rely on Dashboard (`UC-016`) for basic status and priority counts.
- **Alternative / Exception Flows:** Any request for **CSV/PDF exports**, SLA reports, trend analytics, or custom date-range reports requires formal change control in `docs/project/DECISIONS.md` (`PBC-009`).
- **Business Rules:** **CSV/PDF exports are explicitly Out-of-Scope per `DEC-006`.**

---

### 4.4 Assistive Local AI (Ollama + Llama)

#### `UC-018`: Request AI Ticket Classification & Priority Recommendations
- **Actors:** Primary: `Employee` (own draft only; cannot override locked fields), `IT Support Agent`, `Admin`. Secondary: `System`, `Ollama Local AI Service`.
- **FRD / Rules:** `FR-031`, `FR-032`, `FR-035`–`FR-038` | `DEC-007`, `DOM-BR-009`–`DOM-BR-011`, `BAC-006`, `BAC-007`.
- **Preconditions:** `AI_ENABLED = true`; caller authorized; ticket draft or existing ticket text available.
- **Postconditions:** Validated suggestion displayed for human review; **no ticket fields mutated automatically**.
- **Main Flow:**
  1. User requests AI classification and/or priority recommendation.
  2. System checks caller permission and `AI_ENABLED` flag, then calls local Ollama (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`) with title, description, and active category list.
  3. System parses JSON and validates via Pydantic v2 (category must be active; priority must match 4-level enum).
  4. UI shows suggestion clearly marked **AI-generated / requires approval**.
  5. User discards or explicitly applies via standard validated services (`UC-004`, `UC-009`, `UC-011`).
- **Alternative Flow:** *A1 (Employee Draft):* Suggestion assists draft creation only; existing ticket category/priority remain locked for `Employee`.
- **Exception Flows:**
  - *E1 (`EXC-010` — Ollama Offline / Timeout / `AI_ENABLED=false`):* Non-blocking warning shown; user proceeds manually (`FR-036`).
  - *E2 (`EXC-011` — Malformed JSON / Invalid Value):* Pydantic rejects output; raw output discarded; ticket untouched.
- **Business Rules:** Local Ollama only; human approval mandatory; lightweight append-only metadata persisted in `ai_suggestions` (`DEC-017`).

#### `UC-019`: Request AI Ticket Summarization
- **Actors:** Primary: `Employee` (own tickets, **public content only**), `IT Support Agent` (all), `Admin` (all). Secondary: `System`, `Ollama Local AI Service`.
- **FRD / Rules:** `FR-033`, `FR-035`–`FR-038` | `DEC-007`, `DOM-BR-010`, `DOM-BR-011`, `BAC-002`, `BAC-006`, `BAC-007`.
- **Preconditions:** `AI_ENABLED = true`; caller has ticket view access.
- **Postconditions:** Validated AI summary displayed; no DB mutation.
- **Main Flow:**
  1. User requests ticket summary.
  2. System checks access (`UC-006`) and fetches role-filtered comments — **stripping all `is_internal = True` notes before prompt construction for `Employee` callers**.
  3. System invokes local Ollama and validates summary structure/length with Pydantic v2.
  4. UI displays summary clearly marked **AI-generated**.
- **Alternative Flow:** None.
- **Exception Flows:**
  - *E1 (`EXC-002`):* `Employee` denied summary for another employee's ticket.
  - *E2 (`EXC-010` — Ollama Offline / Timeout):* Non-blocking warning; ticket viewing unaffected.
  - *E3 (`EXC-011` — Invalid Output):* Rejected cleanly.
- **Business Rules:** Internal notes must never enter an `Employee` prompt; max summary length is `2,000` characters (`DEC-016`).

#### `UC-020`: Request AI Response Suggestion
- **Actors:** Primary: `IT Support Agent`, `Admin` *(strictly prohibited for `Employee`)*. Secondary: `System`, `Ollama Local AI Service`.
- **FRD / Rules:** `FR-034`, `FR-035`–`FR-038` | `DEC-007`, `DOM-BR-009`, `BAC-002`, `BAC-006`, `BAC-007`.
- **Preconditions:** `AI_ENABLED = true`; actor is active `IT Support Agent` or `Admin`; ticket exists.
- **Postconditions:** Validated draft reply displayed; **no comment posted automatically**.
- **Main Flow:**
  1. Agent/Admin requests draft reply suggestion.
  2. System verifies actor role (`!= Employee`), builds prompt, calls local Ollama, and validates draft against comment bounds (1–3,000 chars) via Pydantic v2.
  3. UI presents draft clearly marked **AI-generated / requires approval**.
  4. Agent/Admin edits, discards, or explicitly submits via `UC-013` / `UC-014`.
- **Alternative Flow:** None.
- **Exception Flows:**
  - *E1 (`EXC-003` — Employee Attempt):* Service rejects immediately without calling Ollama.
  - *E2 (`EXC-010` — Ollama Offline / Timeout):* Non-blocking warning; manual commenting works normally.
  - *E3 (`EXC-011` — Invalid Output):* Rejected safely.
- **Business Rules:** Agent/Admin response suggestions use internal notes as private prompt context to draft public-safe replies (`DEC-016`); `Employee` access is prohibited.

---

## 5. Consolidated Business Rules & Transition Reference

- **Authorization (`DEC-002`, `DOM-BR-004`):** Server-side RBAC + ownership checks run on every service call; `Admin` includes IT Managers / System Administrators.
- **Authentication & Data Safety (`DEC-003`, `RULE-004`):** Salted PBKDF2-HMAC-SHA256 hashes; deactivated accounts blocked; parameterized SQL only; `PRAGMA foreign_keys = ON`.
- **Audit & Immutability (`DOM-BR-007`, `DOM-BR-008`):** Comments immutable; audit history append-only.
- **AI Safety (`DEC-007`, `DOM-BR-009`–`DOM-BR-012`):** Local Ollama only; human approval mandatory; Pydantic-validate every output; strip internal notes for `Employee`; offline Ollama never blocks core flows.
- **Approved Status Transition Quick Reference (`DEC-005`):**

| Transition | Allowed Roles | Condition |
| :--- | :--- | :--- |
| `Open → In Progress` | Agent, Admin | Assignee recommended/prompted |
| `Open → Pending` | Agent, Admin | Public comment required |
| `Open → Closed` | `Employee` (own), `Admin` *(**NOT Agent**)* | Cancel duplicate/unneeded ticket |
| `In Progress → Pending` / `Open` | Agent, Admin | Return to waiting/queue |
| `In Progress` / `Pending → Resolved` | Agent, Admin | Non-blank `resolution_note`; sets `resolved_at` |
| `Pending → In Progress` | `Employee` (own reply*), Agent, Admin | *Trigger: `PBC-007`* |
| `Pending → Closed` | `Employee` (own), Agent, Admin | Close ticket |
| `Resolved → Closed` | `Employee` (own), Agent, Admin | Sets `closed_at` |
| `Resolved → Open` | `Employee` (own), Agent, Admin | Comment required; clears `resolved_at` |
| `Closed → Open` | **`Admin` only** | *Timestamp reset: `PBC-008`* |

*(Transitions involving `Assigned` and `Reopened` are `Pending Business Clarification` — `PBC-013`.)*

---

## 6. FRD Traceability Matrix (`FR-001`–`FR-038`)

| `FR` ID(s) | Module | Mapped Use Case(s) |
| :--- | :--- | :--- |
| `FR-001`, `FR-003`, `FR-004` | Authentication | `UC-001` *(auth check `FR-003` cross-cutting across all UCs)* |
| `FR-002` | Authentication | `UC-002` |
| `FR-005`–`FR-008` | User Management | `UC-003` |
| `FR-009`, `FR-019` | Ticket Create / Initial Priority | `UC-004` |
| `FR-010` | Ticket Details | `UC-006` |
| `FR-011` | List / Search / Filter / Sort | `UC-005` |
| `FR-012` | Edit Title & Description | `UC-007` |
| `FR-013`–`FR-016` | Status Transitions / Resolve / Reopen / Cancel | `UC-008` |
| `FR-017` | Update Category | `UC-009` |
| `FR-018` | Manage Categories | `UC-010` |
| `FR-020` | Update Priority | `UC-011` |
| `FR-021`, `FR-022` | Assignment | `UC-012` |
| `FR-023` | Public Comments | `UC-013` |
| `FR-024` | Internal Notes | `UC-014` |
| `FR-025`, `FR-026` | Comment Visibility & Immutability | `UC-006`, `UC-013`, `UC-014` |
| `FR-027` | Record Audit History | `UC-004`, `UC-007`, `UC-008`, `UC-009`, `UC-011`, `UC-012`, `UC-015` |
| `FR-028` | View Activity History | `UC-006`, `UC-015` |
| `FR-029` | Dashboard | `UC-016` |
| `FR-030` | Reports Boundary (Out of MVP) | `UC-017` |
| `FR-031`, `FR-032` | AI Classification & Priority | `UC-018` |
| `FR-033` | AI Summarization | `UC-019` |
| `FR-034` | AI Response Suggestion | `UC-020` |
| `FR-035`–`FR-038` | AI Validation, Offline Fallback, Config, Metadata (`DEC-017`) | `UC-018`, `UC-019`, `UC-020` |

**Coverage:** **38 / 38 Functional Requirements (`100%`)** mapped to `UC-001`–`UC-020`.
