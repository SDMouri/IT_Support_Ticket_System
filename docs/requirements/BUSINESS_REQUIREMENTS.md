# Business Requirements Baseline (MVP) — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-REQ-002` |
| **Version** | `1.0` |
| **Status** | Approved Baseline (`DEC-001`–`DEC-010`, `2026-12-23`) |
| **Companion Source** | [`docs/requirements/BRD.md`](BRD.md) (Master Project Development Prompt — kept unchanged) |
| **Analysis Trace** | [`docs/analysis/BRD_ANALYSIS.md`](../analysis/BRD_ANALYSIS.md) |
| **Decisions Log** | [`docs/project/DECISIONS.md`](../project/DECISIONS.md) |

> [!NOTE]
> Per `DEC-001`, [`docs/requirements/BRD.md`](BRD.md) remains untouched as the technical/delivery master prompt. **This document** supplies the approved domain-specific MVP business requirements, roles, rules, and acceptance criteria needed to execute Phases 2–12 without inventing requirements on the fly. You may request adjustments to any item below before Phase 2 (`FRD.md`) starts.

---

## 1. Business Problem & Objectives

### Business Problem
Employees encountering IT issues (hardware, software, network, access, email) lack a structured, auditable local ticket system to submit requests, track progress, and communicate with IT support. IT staff also spend manual effort reading, categorizing, prioritizing, summarizing, and drafting replies for incoming tickets.

### Business Objectives & MVP Success Criteria
| ID | Objective | Measurable MVP Target |
| :--- | :--- | :--- |
| **BO-001** | Centralize IT support request tracking | 100% of tickets persist in SQLite with unique keys (`TKT-0001`...), status history, and audit timestamps. |
| **BO-002** | Enforce role-based access control | Employees can access only their own tickets and public comments; Agents/Admins obey the permission matrix in Section 2. |
| **BO-003** | Assist IT triage with safe, local AI | All 4 AI capabilities (classification, priority recommendation, summarization, response suggestion) return Pydantic-validated suggestions without bypassing permissions or crashing when Ollama is offline. |
| **BO-004** | Demonstrate professional AI-assisted software development | All 12 phases completed sequentially with consistent docs, modular code, and passing `pytest` tests mapped to FRD requirements. |

---

## 2. Stakeholders & User Roles

### Stakeholders
- **Project Owner / Learner**: Reviews phase deliverables, approves decisions, learns engineering workflow.
- **Employees**: Submit IT support requests and track resolution.
- **IT Support Agents**: Triage, investigate, comment, and resolve assigned or unassigned tickets.
- **Admins (IT Managers / System Administrators)**: Manage users, categories, oversight, and all tickets.

### User Roles & Permission Matrix (`DEC-002`)

| Capability | `Employee` | `IT Support Agent` | `Admin` |
| :--- | :---: | :---: | :---: |
| Log in / log out | Yes | Yes | Yes |
| Create new ticket (for self) | Yes | Yes | Yes |
| View tickets | Own tickets only | All tickets | All tickets |
| Filter / search tickets | Own tickets only | All tickets | All tickets |
| Edit ticket title/description | Own ticket while `Open` only | No | Yes |
| Change ticket category / priority | No *(can suggest initial priority on create)* | Yes | Yes |
| Assign / reassign ticket | No | Yes (self-assign or assign to Agent) | Yes |
| Transition ticket status | `Resolved` → `Closed` or `Reopened` (own ticket); `Open` → `Closed` (cancel own ticket) | Full workflow transitions (Sec. 4) | Full workflow transitions (Sec. 4) |
| View public comments | Own tickets only | All tickets | All tickets |
| Add public comment | Own tickets only | All tickets | All tickets |
| View / add **internal (IT-only) notes** | **No** | Yes | Yes |
| View ticket audit / status history | Own tickets (public field changes only, excluding internal notes) | All tickets | All tickets |
| Use AI classification / priority recommendation | Optional on own ticket draft (suggestion only; cannot override locked fields) | Yes (all tickets) | Yes (all tickets) |
| Use AI ticket summarization | Own tickets (public content only — **must exclude internal notes**) | Yes (all tickets) | Yes (all tickets) |
| Use AI response suggestion | **No** | Yes (all tickets) | Yes (all tickets) |
| View summary dashboard | Own ticket counts only | Team ticket counts | Full team ticket counts |
| Manage users (create / activate / deactivate / set role) | **No** | **No** | Yes |
| Manage categories (add / rename / enable / disable) | **No** | **No** | Yes |

---

## 3. Authentication & Account Rules (`DEC-003`, `DEC-011`)

- **DOM-BR-001**: Users authenticate via case-insensitive, whitespace-trimmed username (3–32 chars, `^[A-Za-z0-9._-]+$` starting with a letter or digit) and password. Starter accounts are created **only** via explicit env-var/CLI seeding (`SEED_DEMO_DATA=true` and non-empty `.env` credentials) — never hardcoded or silently created.
- **DOM-BR-002**: Passwords must never be stored in plaintext; store salted `hashlib.pbkdf2_hmac("sha256", ...)` hashes using `600,000` iterations (configurable for tests) and a unique cryptographically random salt per password. New passwords must be **15–128 characters** (no mandatory character-composition rules).
- **DOM-BR-003**: Deactivated users (`is_active = False`) cannot log in, and their historical tickets/comments remain intact. The last remaining active `Admin` cannot be deactivated or demoted.
- **DOM-BR-004**: Unauthenticated visitors can only access the login screen; repeated failed login attempts are throttled/temporarily locked out; all services re-check the active user's role and ownership server-side.

---

## 4. Ticket Data Model, Taxonomies & Lifecycle (`DEC-005`)

### Core Ticket Fields
- `ticket_key`: System-generated unique human-readable ID (e.g., `TKT-0001`, zero-padded sequence).
- `title`: Required short summary (5–150 characters).
- `description`: Required detailed issue description (10–5,000 characters).
- `category`: Required FK to active Category (default seeds below).
- `priority`: Required enum (`Low`, `Medium`, `High`, `Critical`).
- `status`: System-managed enum starting at `Open`.
- `created_by`: Required FK to authenticated User.
- `assigned_to`: Optional FK to an active `IT Support Agent` or `Admin`.
- `resolution_note`: Optional text (required when transitioning to `Resolved`).
- `created_at`, `updated_at`, `resolved_at`, `closed_at`: UTC ISO-8601 timestamps.

### Default Categories (Admin-manageable)
1. `Hardware`
2. `Software`
3. `Network`
4. `Access Management`
5. `Email`
6. `Other`

### Priority Levels
- `Low`: Minor inconvenience; workaround exists; single user.
- `Medium`: Standard issue affecting productivity; default initial value if unspecified.
- `High`: Significant disruption to key work or multiple users impacted.
- `Critical`: Complete outage, security concern, or urgent blocker.

### Ticket Statuses & Allowed Transitions
Initial status on creation: **`Open`**. Approved statuses (7): `Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened`.

> [!NOTE]
> Only the 12 transitions below are currently approved. Transition rules involving `Assigned` and `Reopened` are **`Pending Business Clarification`** (`PBC-013` in `FRD.md`) and must not be implemented until explicitly approved.

| Current Status | Allowed Next Status | Allowed Roles | Additional Rule |
| :--- | :--- | :--- | :--- |
| `Open` | `In Progress` | Agent, Admin | Ticket should be assigned (or auto-prompt assignee selection). |
| `Open` | `Pending` | Agent, Admin | Requires a public comment explaining what is needed. |
| `Open` | `Closed` | Employee (own), Admin | Allows cancelling a duplicate/no-longer-needed ticket (`NOT Agent`). |
| `In Progress` | `Pending` | Agent, Admin | Waiting on employee reply/info. |
| `In Progress` | `Resolved` | Agent, Admin | Requires non-empty `resolution_note`. Sets `resolved_at`. |
| `In Progress` | `Open` | Agent, Admin | Return to unassigned/triage queue if needed. |
| `Pending` | `In Progress` | Employee (own reply), Agent, Admin | Resumes active work. |
| `Pending` | `Resolved` | Agent, Admin | Requires `resolution_note`. Sets `resolved_at`. |
| `Pending` | `Closed` | Employee (own), Agent, Admin | Closes if no longer needed. |
| `Resolved` | `Closed` | Employee (own), Agent, Admin | Sets `closed_at`. |
| `Resolved` | `Open` *(Reopen)* | Employee (own), Agent, Admin | Requires comment explaining why issue persists; clears `resolved_at`. |
| `Closed` | `Open` *(Reopen)* | Admin (or Employee within MVP? See note) | MVP rule: **Admin only** (keeps closed tickets final for auditability). |

---

## 5. Comments, Audit History & MVP Scope (`DEC-006`)

### Comments Rules
- **DOM-BR-005**: Every comment belongs to one ticket and one author, with `body` (1–3,000 chars), `is_internal` boolean flag, and `created_at` UTC timestamp.
- **DOM-BR-006**: `Employee` role can only create/view comments where `is_internal = False`. Services **must** filter out internal notes before returning data to an `Employee` or sending ticket context to AI on behalf of an `Employee`.
- **DOM-BR-007**: Comments are immutable in MVP (no edit/delete) to preserve a clean audit trail.

### Audit / Status History Rules
- **DOM-BR-008**: Every ticket creation, status change, priority change, category change, and assignment change records an append-only audit entry (`ticket_id`, `changed_by`, `field_name`, `old_value`, `new_value`, `changed_at`).

### Lean MVP In-Scope vs. Out-of-Scope
- **In-Scope**: Login/logout, ticket CRUD (create/view/update per matrix), comments (public + internal notes), status workflow & audit history, search/filter/sort, basic dashboard counts (by status & priority), Admin user & category management, 4 assistive local AI tools (Ollama + Llama) with graceful offline fallback.
- **Out-of-Scope (MVP)**: File attachments, email/Slack/Teams notifications, SLA timers/breach escalation engine, SSO/OAuth/Active Directory, user self-registration, CSV/PDF exports, multi-tenant organizations, external paid AI APIs.

---

## 6. Assistive AI Business Rules (`DEC-007`)

- **DOM-BR-009**: All 4 AI capabilities are **assistive only (human-in-the-loop)**. AI **never** modifies a ticket, changes status, assigns an owner, or posts a comment automatically.
- **DOM-BR-010**: Every AI response is parsed and validated against strict Pydantic schemas (category must match an active category; priority must match the 4-level enum; summary and suggested reply must obey length limits). Invalid responses are rejected cleanly with a user-friendly message.
- **DOM-BR-011**: AI prompts receive **only data the requesting user is permitted to see** (e.g., never include `is_internal = True` notes when an `Employee` invokes summarization).
- **DOM-BR-012**: When Ollama is stopped, unreachable, times out, or returns invalid output, the UI displays a non-blocking warning and **100% of core non-AI ticket operations remain fully usable**.
- **DOM-BR-013**: Optionally store the latest AI suggestion metadata (or log AI interaction metadata) so users understand whether a suggestion was produced and accepted/dismissed — exact persistence tables to be finalized in Phase 5 (`DATABASE_DESIGN.md`).

---

## 7. Environment Variable Configuration Baseline (`DEC-007`, `DEC-008`)

| Variable | Required | Default (Example) | Purpose |
| :--- | :---: | :--- | :--- |
| `APP_ENV` | No | `development` | Runtime environment (`development`, `testing`, `production`) |
| `DB_PATH` | No | `data/it_support.db` | SQLite database file path |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Local Ollama HTTP server base URL |
| `OLLAMA_MODEL` | No | `llama3.2:3b` | Local Llama model tag installed in Ollama |
| `OLLAMA_TIMEOUT_SECONDS` | No | `30` | HTTP request timeout for Ollama calls |
| `AI_ENABLED` | No | `true` | Feature toggle allowing AI features to be disabled cleanly |
| `LOG_LEVEL` | No | `INFO` | Application logging level |
| `SEED_DEMO_DATA` | No | `false` | Optional flag to seed sample tickets for local learning |

*(Finalized list and Pydantic config model will be confirmed in Phase 4 `SYSTEM_ARCHITECTURE.md`.)*

---

## 8. End-User Business Acceptance Criteria (`BAC`)

| ID | Acceptance Criterion | Related Rules / Decisions |
| :--- | :--- | :--- |
| **BAC-001** | An authenticated `Employee` can create a ticket with title, description, category, and priority, receives a unique `TKT-xxxx` key, and sees initial status `Open`. | `DEC-005`, Sec. 4 |
| **BAC-002** | An `Employee` cannot view another employee's ticket, cannot view internal notes, cannot assign tickets, and cannot invoke Agent/Admin-only AI response suggestions (enforced in service layer, not just UI). | `DEC-002`, `DOM-BR-004`, `DOM-BR-006` |
| **BAC-003** | An `IT Support Agent` can filter tickets, self-assign, add both public replies and internal notes, move a ticket from `Open` → `In Progress` → `Resolved` (blocked without `resolution_note`). | `DEC-005`, Sec. 4–5 |
| **BAC-004** | Every status, priority, category, and assignment change is recorded in the ticket's append-only audit history with actor and UTC timestamp. | `DOM-BR-008` |
| **BAC-005** | An `Admin` can create/deactivate users, change roles, and add/disable categories; deactivated users cannot log in. | `DEC-002`, `DOM-BR-003` |
| **BAC-006** | All 4 AI features return Pydantic-validated suggestions that require explicit user acceptance before changing any ticket field or posting any comment. | `DEC-007`, `DOM-BR-009`–`DOM-BR-011` |
| **BAC-007** | With Ollama stopped/unreachable, creating, viewing, updating, commenting, filtering, and closing tickets all continue to work without errors or crashes. | `BR-016`, `DOM-BR-012` |
| **BAC-008** | Invalid passwords, deactivated accounts, invalid status transitions, and malformed AI JSON outputs are all rejected safely with clear feedback and covered by passing `pytest` tests. | `BR-014`, `BR-017`, `DOM-BR-002` |
