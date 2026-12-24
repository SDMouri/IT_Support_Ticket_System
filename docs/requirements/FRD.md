# Functional Requirements Document (FRD) — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-REQ-003` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 2: FRD Preparation |
| **Authoritative Inputs** | [`BUSINESS_REQUIREMENTS.md`](BUSINESS_REQUIREMENTS.md), [`DECISIONS.md`](../project/DECISIONS.md), [`BRD_ANALYSIS.md`](../analysis/BRD_ANALYSIS.md), [`BRD.md`](BRD.md) |
| **Prepared Role** | Senior Functional Analyst |
| **Date** | `2026-12-23` |

> [!NOTE]
> **Document Path Discrepancy Logged (No Assumptions Made):**
> The Phase 2 prompt referenced `docs/requirements/DECISIONS.md`. In this workspace, the approved decisions log is located at [`docs/project/DECISIONS.md`](../project/DECISIONS.md) (matching the folder structure mandated by [`BRD.md`](BRD.md) Section 3). No file was duplicated or moved. This item is logged under [`PBC-001`](#152-pending-business-clarifications).

> [!IMPORTANT]
> **Scope & Authority Rule:**
> All requirements below derive strictly from approved decisions **`DEC-001`–`DEC-010`**, **`BUSINESS_REQUIREMENTS.md`**, **`BRD_ANALYSIS.md`**, and **`BRD.md`**. No unapproved technologies, inbound REST APIs, invented business rules, or invented numeric performance targets are introduced. Unspecified details are explicitly marked **`Pending Business Clarification`**.

---

## 1. Introduction

### 1.1 Purpose
This Functional Requirements Document (FRD) translates the approved MVP business requirements and project decisions into detailed, testable functional specifications for the **Employee IT Support Ticket Management System**. It serves as the primary input for:
- Phase 3: Use Case Documentation (`docs/requirements/USE_CASES.md`)
- Phase 4: System Architecture (`docs/architecture/SYSTEM_ARCHITECTURE.md`)
- Phase 5: Database Design (`docs/database/DATABASE_DESIGN.md` & `DATA_DICTIONARY.md`)
- Phase 8–10: Backend, Streamlit UI, and Ollama AI implementation
- Phase 11: Automated `pytest` verification and traceability (`docs/testing/TRACEABILITY_MATRIX.md`)

### 1.2 Document Authority Hierarchy
1. [`docs/requirements/BUSINESS_REQUIREMENTS.md`](BUSINESS_REQUIREMENTS.md) & [`docs/project/DECISIONS.md`](../project/DECISIONS.md) — Approved domain MVP baseline and decisions (`DEC-001`–`DEC-010`).
2. [`docs/analysis/BRD_ANALYSIS.md`](../analysis/BRD_ANALYSIS.md) — Source analysis, requirement ID scheme, gaps, and traceability.
3. [`docs/requirements/BRD.md`](BRD.md) — Original master project development instructions (kept unchanged).

### 1.3 Requirement Identification Conventions
| Prefix | Meaning | Source / Scope |
| :--- | :--- | :--- |
| **`FR-xxx`** | Functional Requirement | Introduced in this FRD (`FR-001`–`FR-038`) |
| **`NFR-xxx`** | Non-Functional Requirement | Preserves `NFR-001`–`NFR-010` from `BRD_ANALYSIS.md`; adds `NFR-011`–`NFR-013` |
| **`EXC-xxx`** | Exception Scenario | Detailed in Section 12 (`EXC-001`–`EXC-012`) |
| **`PBC-xxx`** | Pending Business Clarification | Open questions requiring stakeholder confirmation (`PBC-001`–`PBC-012`) |
| **`BR-xxx` / `DOM-BR-xxx` / `RULE-xxx`** | Source / Domain / Governance Rules | Inherited unchanged from approved docs |
| **`DEC-xxx` / `BO-xxx` / `BAC-xxx` / `AC-xxx`** | Decisions / Objectives / Acceptance Criteria | Inherited unchanged from approved docs |

---

## 2. Project Overview

The **Employee IT Support Ticket Management System** is a locally hosted, modular Python web application that enables employees to submit and track IT support tickets, enables IT support agents and admins to triage, investigate, comment on, and resolve tickets with full audit history, and provides **assistive, human-approved local AI capabilities** powered by Ollama and a local Llama model.

### Approved Technology Stack (`BR-004`–`BR-007`, `DEC-008`, `DEC-009`)
| Layer / Concern | Approved Technology | Notes |
| :--- | :--- | :--- |
| Programming Language | Python (target 3.11+) | Environment currently reports `Python 3.15.3`; wheel compatibility to be verified in Phase 7 (`PBC-012`) |
| Frontend / Presentation | Streamlit | Web UI in Python; **no inbound REST API** (`DEC-004`) |
| Schema & Validation | Pydantic v2 | Validates user input, tickets, comments, AI responses, and app config |
| Database | Python built-in `sqlite3` | Normalized schema, `PRAGMA foreign_keys = ON`, parameterized SQL, numbered SQL migrations (`schema_migrations`) |
| Password Hashing | Python stdlib `hashlib.pbkdf2_hmac` (SHA-256) | Salted per-user hashes; zero extra crypto dependency (`DEC-003`) |
| Local AI Engine | Ollama + locally installed Llama model | Outbound local HTTP only; configurable via env vars; zero external paid AI APIs |
| Testing | `pytest` | Unit, integration, DB, Pydantic, mocked AI, and role/permission tests |
| Minimal Supporting Packages | `python-dotenv`, `httpx` (or stdlib `urllib.request`) | Approved per `DEC-008` |

**Explicitly Prohibited (`BR-005`):** FastAPI, Django, PostgreSQL, MongoDB, and external paid AI APIs.

**Architecture Note (`DEC-004`, `BR-010`):** The application exposes **no inbound REST API**. Presentation (Streamlit) calls internal Python **Service Layer** modules, which enforce validation and permissions before calling **Repository** modules (built-in `sqlite3`) or the **Ollama Integration** module.

---

## 3. System Objectives

| System Objective | Linked Business Objective / Source | Functional Modules Supporting Objective |
| :--- | :--- | :--- |
| Provide secure, role-scoped local authentication and account lifecycle control | `BO-002`, `DEC-002`, `DEC-003` | Authentication, User Management |
| Centralize IT ticket creation, triage, updates, comments, and audit history in SQLite | `BO-001`, `DEC-005`, `DEC-006` | Ticket Management, Ticket Classification, Priority Management, Assignment, Comments, Activity History |
| Provide role-scoped visibility into ticket counts | `DEC-006`, `BO-001` | Dashboard *(expanded Reports pending clarification)* |
| Deliver safe, validated, human-approved local AI triage assistance that degrades gracefully offline | `BO-003`, `BR-013`–`BR-016`, `DEC-007` | AI Assistant |
| Enforce modular architecture, traceability, and automated testability | `BO-004`, `BR-010`, `BR-017`–`BR-021` | Cross-cutting (`NFR-001`–`NFR-013`) |

---

## 4. User Roles and Permissions

### 4.1 Approved Roles (`DEC-002`)
1. **`Employee`**: Submits and tracks their own IT support requests and communicates via public comments.
2. **`IT Support Agent`**: Triages, assigns, investigates, adds public replies and internal IT-only notes, updates classification/priority, and resolves tickets.
3. **`Admin`** *(covers IT Managers / System Administrators)*: Holds full operational visibility plus user management, category management, and `Closed → Open` reopen authority.

### 4.2 Authoritative Permission Matrix
Server-side service methods **must** re-check role and ownership on every action (`DOM-BR-004`). Hiding Streamlit UI controls alone is **not** sufficient.

| Capability | `Employee` | `IT Support Agent` | `Admin` | Related `FR` |
| :--- | :---: | :---: | :---: | :--- |
| Log in / log out | Yes | Yes | Yes | `FR-001`, `FR-002` |
| Create new ticket (for self) | Yes | Yes | Yes | `FR-009` |
| View tickets | Own only | All | All | `FR-010` |
| Filter / search / sort tickets | Own only | All | All | `FR-011` |
| Edit ticket title / description | Own while `Open` only | No | Yes | `FR-012` |
| Set initial priority on ticket creation | Yes *(suggest initial)* | Yes | Yes | `FR-019` |
| Change ticket category / priority (existing ticket) | No | Yes | Yes | `FR-017`, `FR-020` |
| Assign / reassign ticket | No | Yes *(self-assign or assign to active Agent/Admin per `FR-022`)* | Yes | `FR-021`, `FR-022` |
| Transition ticket status | Own: `Open → Closed`, `Pending → In Progress`, `Pending → Closed`, `Resolved → Closed`, `Resolved → Open` | All except `Open → Closed` and `Closed → Open` | All (incl. `Closed → Open`) | `FR-013`–`FR-016` |
| View public comments | Own only | All | All | `FR-025` |
| Add public comment | Own only | All | All | `FR-023` |
| View / add **internal (IT-only) notes** | **No** | Yes | Yes | `FR-024`, `FR-025` |
| View ticket audit / status history | Own *(public changes only)* | All | All | `FR-028` |
| View summary dashboard | Own counts only | Team counts | Full team counts | `FR-029` |
| Use AI classification / priority recommendation | Optional on own draft *(suggestion only; cannot override locked fields)* | Yes (all tickets) | Yes (all tickets) | `FR-031`, `FR-032` |
| Use AI ticket summarization | Own *(public content only; internal notes excluded)* | Yes (all tickets) | Yes (all tickets) | `FR-033` |
| Use AI response suggestion | **No** | Yes (all tickets) | Yes (all tickets) | `FR-034` |
| Manage users (create / activate / deactivate / role) | **No** | **No** | Yes | `FR-005`–`FR-008` |
| Manage categories (add / rename / enable / disable) | **No** | **No** | Yes | `FR-018` |

---

## 5. Functional Modules Overview

| # | Module | MVP Scope Status | Functional Requirements | Primary Actors |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Authentication** | In MVP | `FR-001`–`FR-004` | All Roles, System |
| 2 | **User Management** | In MVP | `FR-005`–`FR-008` | Admin |
| 3 | **Ticket Management** | In MVP | `FR-009`–`FR-016` | All Roles |
| 4 | **Ticket Classification** | In MVP | `FR-017`–`FR-018` | Agent, Admin |
| 5 | **Priority Management** | In MVP | `FR-019`–`FR-020` | All Roles (create), Agent/Admin (update) |
| 6 | **Assignment** | In MVP | `FR-021`–`FR-022` | Agent, Admin |
| 7 | **Comments** | In MVP | `FR-023`–`FR-026` | All Roles (public), Agent/Admin (internal) |
| 8 | **Activity History** | In MVP | `FR-027`–`FR-028` | System, All Roles |
| 9 | **Dashboard** | In MVP | `FR-029` | All Roles |
| 10 | **Reports** | **Out of MVP Scope / `Pending Business Clarification`** | `FR-030` | `Pending Business Clarification` |
| 11 | **AI Assistant** | In MVP *(graceful offline fallback)* | `FR-031`–`FR-038` | Role-scoped per Matrix |

---

## 6. Detailed Functional Requirements

### 6.1 Module 1 — Authentication

#### `FR-001`: User Login with Username and Password
- **Requirement ID:** `FR-001`
- **Requirement Description:** The system shall authenticate users via case-insensitive, whitespace-trimmed username and password against salted PBKDF2-HMAC-SHA256 password hashes (`600,000` iterations default, configurable for tests) stored in SQLite, with protection against repeated failed login attempts.
- **Actor:** Unauthenticated User (`Employee`, `IT Support Agent`, `Admin`)
- **Preconditions:** Application database is initialized and contains at least one active user account.
- **Expected Behavior:**
  1. System presents a login form accepting `username` and `password`.
  2. Service layer trims/lowercases `username` and validates non-empty input via Pydantic schema.
  3. System checks whether the username is currently locked out/throttled due to repeated failed attempts (`LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCKOUT_SECONDS`).
  4. System retrieves user record using parameterized SQL and verifies `password` using constant-time comparison against stored salted `hashlib.pbkdf2_hmac("sha256", ...)` hash.
  5. System verifies `is_active = True`.
  6. On success, system resets the failed-attempt counter and populates authenticated session state (user ID, username, role — never password hash).
  7. On failure (unknown user, wrong password, or inactive account), system increments failed-attempt tracking and rejects login with a clear safe error message.
- **Postconditions:** Authenticated user enters role-appropriate application views; failed attempts do not create a session.
- **Acceptance Criteria:**
  - Valid active credentials grant access regardless of username letter casing (`Alice` matches `alice`).
  - Invalid password or unknown username fails login without revealing hashes; repeated failures trigger temporary lockout/throttling.
  - Deactivated user (`is_active = False`) cannot log in (`DOM-BR-003`).
- **Source Trace:** `DEC-003`, `DEC-011`, `DOM-BR-001`, `DOM-BR-002`, `DOM-BR-003`, `BAC-005`, `BAC-008`

#### `FR-002`: User Logout and Session Termination
- **Requirement ID:** `FR-002`
- **Requirement Description:** The system shall allow an authenticated user to log out, clearing all active user identity and role data from session state.
- **Actor:** `Employee`, `IT Support Agent`, `Admin`
- **Preconditions:** User is currently authenticated.
- **Expected Behavior:**
  1. User invokes the Logout action.
  2. System clears authenticated user context and role-scoped cached UI state (including unsaved AI suggestions).
  3. System returns the user to the login screen.
- **Postconditions:** Subsequent attempts to invoke protected service operations without re-authenticating are rejected.
- **Acceptance Criteria:**
  - After logout, the user sees only the login screen and cannot access previous session tickets.
- **Source Trace:** `DEC-003`, `DOM-BR-004`

#### `FR-003`: Unauthenticated Access Gate & Server-Side Authorization Check
- **Requirement ID:** `FR-003`
- **Requirement Description:** The system shall block unauthenticated visitors from all application views beyond login, and enforce authentication, role, and record-ownership checks inside every business service method.
- **Actor:** System / Service Layer
- **Preconditions:** Any user request reaches the UI or service layer.
- **Expected Behavior:**
  1. Unauthenticated UI visits render only the login screen.
  2. Every service method accepts the authenticated caller context (actor ID and role) and validates `is_active` status, role permission per Section 4.2, and ownership rules before executing reads or writes.
  3. Unauthorized calls raise a typed authorization error without mutating the database.
- **Postconditions:** Unauthorized reads and writes are prevented even if UI controls are bypassed (e.g., in direct service tests).
- **Acceptance Criteria:**
  - Direct service calls with missing context, wrong role, or wrong ticket ownership raise authorization errors and leave DB state unchanged.
- **Source Trace:** `DOM-BR-004`, `BR-015`, `BR-017`, `BAC-002`

#### `FR-004`: Explicit Starter Account Seeding
- **Requirement ID:** `FR-004`
- **Requirement Description:** The system shall support explicit, idempotent env-var/CLI seeding of starter accounts (`Employee`, `IT Support Agent`, `Admin`) only when explicitly enabled (`SEED_DEMO_DATA=true`) with non-empty local credentials, storing only salted PBKDF2-HMAC-SHA256 hashes in SQLite.
- **Actor:** System (explicit CLI / configured initialization)
- **Preconditions:** Database migrations have been applied; `SEED_DEMO_DATA=true` and `SEED_*_USERNAME` / `SEED_*_PASSWORD` (15–128 chars) are explicitly configured in local `.env`.
- **Expected Behavior:**
  1. When `SEED_DEMO_DATA=false` or credentials are missing, **no starter accounts are silently created**.
  2. When explicitly invoked with valid configured credentials, creates missing starter accounts idempotently (no duplicates on re-run).
  3. Running seeding a second time leaves existing accounts and passwords unchanged.
- **Postconditions:** Local environment has explicitly configured starter accounts when opted in.
- **Acceptance Criteria:**
  - Re-running seed logic produces no duplicate usernames and preserves hashed passwords.
  - Zero hardcoded passwords exist in source code or `.env.example`.
- **Source Trace:** `DEC-003`, `DEC-011`, `DOM-BR-001`, `DOM-BR-002`

---

### 6.2 Module 2 — User Management

#### `FR-005`: Create User Account
- **Requirement ID:** `FR-005`
- **Requirement Description:** An `Admin` shall be able to create a new user account with a unique username, assigned role (`Employee`, `IT Support Agent`, or `Admin`), initial password, and active status.
- **Actor:** `Admin`
- **Preconditions:** Actor is authenticated as active `Admin`.
- **Expected Behavior:**
  1. Admin submits new user details validated via Pydantic.
  2. System rejects duplicate usernames and invalid roles.
  3. System hashes password with salted PBKDF2-HMAC-SHA256 and inserts the user with `is_active = True`.
  4. Non-Admin callers are rejected at the service layer.
- **Postconditions:** New user record exists in SQLite and can authenticate via `FR-001`.
- **Acceptance Criteria:**
  - Admin creates a unique user (3–32 chars, `^[A-Za-z0-9._-]+$` starting with letter/digit, password 15–128 chars) and that user can log in.
  - Duplicate username (case-insensitive), invalid username/password bounds, or non-Admin caller is rejected safely.
  - Additional optional profile fields (full name, email, department) remain `Pending Business Clarification` (`PBC-002`).
- **Source Trace:** `DEC-002`, `DOM-BR-002`, `BAC-005`

#### `FR-006`: List and View User Accounts
- **Requirement ID:** `FR-006`
- **Requirement Description:** An `Admin` shall be able to view a list of all user accounts (excluding password hashes and salts) showing role and active/inactive status.
- **Actor:** `Admin`
- **Preconditions:** Actor is authenticated as active `Admin`.
- **Expected Behavior:**
  1. System queries users via parameterized SQL returning safe display fields only.
  2. Password hashes and salts are never included in returned DTOs/UI views.
  3. Non-Admin callers are rejected.
- **Postconditions:** Read-only; no state modified.
- **Acceptance Criteria:**
  - Admin sees both active and inactive users without any sensitive hash/salt data.
  - `Employee` and `IT Support Agent` callers are denied.
- **Source Trace:** `DEC-002`, `BAC-005`

#### `FR-007`: Update User Role
- **Requirement ID:** `FR-007`
- **Requirement Description:** An `Admin` shall be able to change an existing user's role among `Employee`, `IT Support Agent`, and `Admin`.
- **Actor:** `Admin`
- **Preconditions:** Actor is authenticated as active `Admin`; target user exists.
- **Expected Behavior:**
  1. System validates the target role against the approved role enum.
  2. System updates the user's role in SQLite.
  3. Non-Admin callers and invalid role values are rejected.
- **Postconditions:** Target user's effective permissions reflect the new role on subsequent service checks.
- **Acceptance Criteria:**
  - Role change persists and alters access permissions immediately on next service check.
  - Demoting the last remaining active `Admin` is blocked (`DEC-011`).
- **Source Trace:** `DEC-002`, `BAC-005`

#### `FR-008`: Activate and Deactivate User Account
- **Requirement ID:** `FR-008`
- **Requirement Description:** An `Admin` shall be able to deactivate or reactivate a user account without deleting historical tickets, comments, or audit entries.
- **Actor:** `Admin`
- **Preconditions:** Actor is authenticated as active `Admin`; target user exists.
- **Expected Behavior:**
  1. System sets `is_active` to `False` (deactivate) or `True` (reactivate).
  2. Deactivated user is blocked from logging in (`FR-001`) and cannot be newly assigned tickets (`FR-021`, `FR-022`).
  3. All historical tickets, comments, and audit history referencing the user remain intact.
- **Postconditions:** User's active flag is updated; no historical records are deleted.
- **Acceptance Criteria:**
  - Deactivated user cannot log in; their past tickets remain viewable to Agents/Admins.
  - Reactivating the user restores login capability.
  - Deactivating the last remaining active `Admin` is blocked (`DEC-011`).
- **Source Trace:** `DEC-002`, `DOM-BR-003`, `BAC-005`

---

### 6.3 Module 3 — Ticket Management

#### `FR-009`: Create New IT Support Ticket
- **Requirement ID:** `FR-009`
- **Requirement Description:** Any authenticated user shall be able to create a new IT support ticket for themselves with required title, description, active category, and priority, receiving a unique `TKT-xxxx` key and initial status `Open`.
- **Actor:** `Employee`, `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated and active; at least one active category exists.
- **Expected Behavior:**
  1. User submits `title` (5–150 chars), `description` (10–5,000 chars), `category`, and optional/initial `priority` (defaults to `Medium` if omitted).
  2. Pydantic schema validates field lengths and enum/format constraints.
  3. Service verifies selected category exists and is active.
  4. System generates unique sequential `ticket_key` (`TKT-0001`, zero-padded), sets `status = Open`, `created_by = actor.id`, `assigned_to = NULL`, and UTC `created_at` / `updated_at`.
  5. System inserts the ticket and appends an initial audit history entry (`FR-027`).
- **Postconditions:** Ticket persists in SQLite in `Open` status with a unique `TKT-xxxx` key and creation audit record.
- **Acceptance Criteria:**
  - Valid submission persists ticket with status `Open`, unique `TKT-xxxx` key, creator ID, and UTC timestamps.
  - Invalid title length, description length, priority, or inactive/unknown category is rejected without creating a record.
  - Note on Employee category/priority selection wording variance logged in `PBC-005`.
- **Source Trace:** `BR-001`, `BR-012`, `DEC-005`, `FRC-002`, `BAC-001`

#### `FR-010`: View Ticket Details
- **Requirement ID:** `FR-010`
- **Requirement Description:** The system shall display complete details for a ticket, strictly scoped by caller role and ticket ownership.
- **Actor:** `Employee` (own tickets only), `IT Support Agent` (all), `Admin` (all)
- **Preconditions:** Actor is authenticated; requested ticket ID/key exists.
- **Expected Behavior:**
  1. Service fetches ticket by ID or `ticket_key`.
  2. If actor is `Employee` and `ticket.created_by != actor.id`, service denies access (`EXC-002`).
  3. Returned view includes `ticket_key`, `title`, `description`, `category`, `priority`, `status`, `created_by`, `assigned_to`, `resolution_note`, UTC timestamps, role-filtered comments (`FR-025`), and role-filtered activity history (`FR-028`).
- **Postconditions:** Read-only; no state modified.
- **Acceptance Criteria:**
  - Employee can view own ticket with zero internal notes exposed.
  - Employee requesting another employee's ticket is denied.
  - Agent and Admin can view any ticket including internal notes.
- **Source Trace:** `DEC-002`, `DEC-005`, `DOM-BR-004`, `DOM-BR-006`, `BAC-002`

#### `FR-011`: List, Search, Filter, and Sort Tickets
- **Requirement ID:** `FR-011`
- **Requirement Description:** The system shall provide a ticket listing with keyword search, filtering, and sorting, strictly scoped to the caller's visibility rights.
- **Actor:** `Employee` (own tickets only), `IT Support Agent` (all), `Admin` (all)
- **Preconditions:** Actor is authenticated.
- **Expected Behavior:**
  1. Service enforces `created_by = actor.id` for `Employee` callers before applying any search/filter criteria.
  2. Supports parameterized SQL filtering by status, priority, category, assignee, and keyword search across ticket key/title/description.
  3. Supports sorting by safe allow-listed fields (never raw interpolated SQL column names).
  4. Returns empty list cleanly when no tickets match.
- **Postconditions:** Read-only; no state modified.
- **Acceptance Criteria:**
  - Employees never see other employees' tickets in search or filter results.
  - Parameterized queries prevent SQL injection (`RULE-004`).
  - Exact default sort order and pagination size are `Pending Business Clarification` (`PBC-006`).
- **Source Trace:** `DEC-006`, `RULE-004`, `BAC-002`, `BAC-003`

#### `FR-012`: Edit Ticket Title and Description
- **Requirement ID:** `FR-012`
- **Requirement Description:** Authorized users shall be able to edit a ticket's `title` and `description`: `Employee` may edit their own ticket only while its status is `Open`; `Admin` may edit any ticket; `IT Support Agent` may not edit title/description.
- **Actor:** `Employee` (own `Open` ticket only), `Admin` (any ticket)
- **Preconditions:** Actor is authenticated; ticket exists; caller meets role/status rule.
- **Expected Behavior:**
  1. Validate updated `title` (5–150 chars) and `description` (10–5,000 chars) via Pydantic.
  2. Reject `Employee` edits if not owner or if `status != Open`.
  3. Reject `IT Support Agent` edits.
  4. Persist changes, update `updated_at` (UTC), and record audit entries (`FR-027`) for modified fields.
- **Postconditions:** Ticket text and `updated_at` are updated; audit entries appended.
- **Acceptance Criteria:**
  - Employee edits own `Open` ticket successfully; edit fails once status moves to `In Progress`, `Pending`, `Resolved`, or `Closed` (or any non-`Open` status).
  - Agent edit attempt is rejected.
  - Admin edit succeeds and logs audit history.
- **Source Trace:** `DEC-002`, `DEC-005`, `FRC-003`, `DOM-BR-008`

#### `FR-013`: Transition Ticket Status
- **Requirement ID:** `FR-013`
- **Requirement Description:** The system shall enforce the approved ticket status lifecycle and allow only valid `(current_status, next_status, role)` transitions while updating lifecycle timestamps and recording audit history.
- **Actor:** `Employee` (own ticket per matrix), `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated; ticket exists.
- **Expected Behavior:**
  1. Service validates requested `next_status` against the approved Status Transition Matrix below:

| Current Status | Next Status | Allowed Roles | Additional Condition |
| :--- | :--- | :--- | :--- |
| `Open` | `In Progress` | Agent, Admin | Ticket should be assigned (or prompt assignee selection) |
| `Open` | `Pending` | Agent, Admin | Requires public comment explaining what is needed |
| `Open` | `Closed` | Employee (own), Admin | Cancels duplicate/no-longer-needed ticket (`FR-016`; `NOT Agent`) |
| `In Progress` | `Pending` | Agent, Admin | Waiting on employee reply/info |
| `In Progress` | `Resolved` | Agent, Admin | Requires non-empty `resolution_note`; sets `resolved_at` (`FR-014`) |
| `In Progress` | `Open` | Agent, Admin | Return to triage/unassigned queue if needed |
| `Pending` | `In Progress` | Employee (own reply), Agent, Admin | Resumes active work *(auto vs. manual trigger: `PBC-007`)* |
| `Pending` | `Resolved` | Agent, Admin | Requires non-empty `resolution_note`; sets `resolved_at` (`FR-014`) |
| `Pending` | `Closed` | Employee (own), Agent, Admin | Closes ticket |
| `Resolved` | `Closed` | Employee (own), Agent, Admin | Sets `closed_at` |
| `Resolved` | `Open` | Employee (own), Agent, Admin | Requires comment explaining why issue persists; clears `resolved_at` (`FR-015`) |
| `Closed` | `Open` | Admin only | Reopens closed ticket (`FR-015`, note `PBC-008`) |

*(Note: `Assigned` and `Reopened` are approved statuses in the 7-status enum, but their transition rules are `Pending Business Clarification` — `PBC-013`.)*

  2. Reject any transition not listed in the matrix or attempted by an unauthorized role.
  3. Update `status`, `updated_at`, and `resolved_at` / `closed_at` as applicable, and write an audit record (`FR-027`).
- **Postconditions:** Ticket status, timestamps, and audit log reflect the transition atomically.
- **Acceptance Criteria:**
  - Every allowed transition succeeds with proper preconditions and logs audit history.
  - Every disallowed transition (e.g., `Open → Resolved` directly) or unauthorized role attempt is rejected.
- **Source Trace:** `DEC-005`, `DOM-BR-008`, `BAC-003`, `BAC-004`

#### `FR-014`: Require Resolution Note on Resolve
- **Requirement ID:** `FR-014`
- **Requirement Description:** Transitioning a ticket to `Resolved` (from `In Progress` or `Pending`) shall require a non-empty `resolution_note` and automatically set `resolved_at` to the current UTC timestamp.
- **Actor:** `IT Support Agent`, `Admin`
- **Preconditions:** Ticket is in `In Progress` or `Pending`.
- **Expected Behavior:**
  1. Pydantic/service checks that `resolution_note` is present and non-blank after trimming whitespace.
  2. If blank or missing, transition is rejected without changing status.
  3. On success, `resolution_note`, `status = Resolved`, `resolved_at`, and `updated_at` are saved, and audit entry recorded.
- **Postconditions:** Ticket is `Resolved` with non-empty `resolution_note` and populated `resolved_at`.
- **Acceptance Criteria:**
  - Attempt to resolve without `resolution_note` fails with validation error (`BAC-003`).
  - `resolution_note` is 1–2,000 characters (`DEC-012`).
- **Source Trace:** `DEC-005`, `BAC-003`

#### `FR-015`: Reopen Resolved or Closed Ticket
- **Requirement ID:** `FR-015`
- **Requirement Description:** A `Resolved` ticket may be reopened to `Open` by its owning `Employee`, any `IT Support Agent`, or `Admin` (requiring a comment explaining why the issue persists and clearing `resolved_at`); a `Closed` ticket may be reopened to `Open` by `Admin` only.
- **Actor:** `Employee` (own `Resolved` only), `IT Support Agent` (`Resolved` only), `Admin` (`Resolved` or `Closed`)
- **Preconditions:** Ticket is in `Resolved` or `Closed`.
- **Expected Behavior:**
  1. For `Resolved → Open`: validate non-empty public comment explaining why the issue persists; save comment, set `status = Open`, clear `resolved_at`, update `updated_at`, and log audit entry.
  2. For `Closed → Open`: allow `Admin` only; reject `Employee` and `IT Support Agent`; set `status = Open`, clear both `closed_at` and `resolved_at` (`DEC-015`), update `updated_at`, and log audit entry in `ticket_history`.
- **Postconditions:** Ticket returns to `Open` with audit record.
- **Acceptance Criteria:**
  - `Resolved → Open` without a comment is rejected.
  - `Closed → Open` by `Employee` or `IT Support Agent` is rejected; by `Admin` succeeds.
- **Source Trace:** `DEC-005`, `BAC-003`, `BAC-004`

#### `FR-016`: Cancel Own Open Ticket
- **Requirement ID:** `FR-016`
- **Requirement Description:** An `Employee` (for their own ticket) or `Admin` shall be able to transition an `Open` ticket directly to `Closed` to cancel a duplicate or no-longer-needed ticket.
- **Actor:** `Employee` (own `Open` ticket), `Admin`
- **Preconditions:** Ticket is in `Open` status.
- **Expected Behavior:**
  1. Service confirms actor is ticket owner (`Employee`) or `Admin`.
  2. Updates `status = Closed`, sets `closed_at` and `updated_at` (UTC), and records audit entry.
  3. Rejects `IT Support Agent` calling `Open → Closed` per approved transition matrix.
- **Postconditions:** Ticket is `Closed` and `closed_at` is set.
- **Acceptance Criteria:**
  - Employee cancels own `Open` ticket; cancelling another employee's ticket or non-`Open` ticket via this path is rejected.
- **Source Trace:** `DEC-005`

---

### 6.4 Module 4 — Ticket Classification

#### `FR-017`: Assign or Update Ticket Category
- **Requirement ID:** `FR-017`
- **Requirement Description:** An `IT Support Agent` or `Admin` shall be able to update an existing ticket's category to any currently active category, recording an audit entry.
- **Actor:** `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated as active Agent or Admin; ticket exists; target category exists and is active.
- **Expected Behavior:**
  1. Service rejects `Employee` callers attempting to change an existing ticket's category.
  2. Service verifies target category exists and is enabled/active.
  3. Updates `category`, `updated_at`, and records audit entry (`FR-027`).
- **Postconditions:** Ticket reflects new active category and audit trail captures old/new values.
- **Acceptance Criteria:**
  - Assigning a disabled or non-existent category is rejected.
  - Employee update attempt is rejected.
- **Source Trace:** `DEC-002`, `DEC-005`, `DOM-BR-008`

#### `FR-018`: Manage Categories (Add, Rename, Enable, Disable)
- **Requirement ID:** `FR-018`
- **Requirement Description:** An `Admin` shall be able to add, rename, enable, or disable ticket categories; the system shall seed the 6 default categories (`Hardware`, `Software`, `Network`, `Access Management`, `Email`, `Other`).
- **Actor:** `Admin`
- **Preconditions:** Actor is authenticated as active `Admin`.
- **Expected Behavior:**
  1. Default 6 categories are seeded idempotently during DB initialization/migration.
  2. Admin can add a unique category name, rename an existing category (rejecting duplicates), enable, or disable a category.
  3. Disabling a category prevents selecting it on **new** tickets or **category updates** while preserving historical tickets referencing it.
  4. Non-Admin callers are rejected.
- **Postconditions:** Category catalog updated; historical tickets keep valid FK references.
- **Acceptance Criteria:**
  - Disabled category cannot be chosen for new tickets, yet old tickets still display it cleanly.
  - Non-Admin callers are rejected.
  - Category names are 2–50 characters with case-insensitive uniqueness (`DEC-012`).
- **Source Trace:** `DEC-002`, `DEC-005`, `BAC-005`

---

### 6.5 Module 5 — Priority Management

#### `FR-019`: Set Initial Ticket Priority on Creation
- **Requirement ID:** `FR-019`
- **Requirement Description:** During ticket creation (`FR-009`), the system shall accept an initial priority from `Low`, `Medium`, `High`, or `Critical`, defaulting to `Medium` when unspecified.
- **Actor:** `Employee`, `IT Support Agent`, `Admin`
- **Preconditions:** Ticket creation request in progress.
- **Expected Behavior:**
  1. Validate provided priority against the approved 4-value enum.
  2. If omitted, assign `Medium`.
  3. Invalid priority strings are rejected by Pydantic validation.
- **Postconditions:** Created ticket carries a valid priority value.
- **Acceptance Criteria:**
  - Omitting priority sets `Medium`; supplying `Urgent` or `P0` is rejected.
- **Source Trace:** `DEC-005`, `BAC-001`

#### `FR-020`: Update Ticket Priority
- **Requirement ID:** `FR-020`
- **Requirement Description:** An `IT Support Agent` or `Admin` shall be able to update an existing ticket's priority among `Low`, `Medium`, `High`, and `Critical`, recording an audit entry.
- **Actor:** `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated as active Agent or Admin; ticket exists.
- **Expected Behavior:**
  1. Service rejects `Employee` callers.
  2. Pydantic validates new priority against the 4-value enum.
  3. Updates `priority`, `updated_at`, and records audit entry (`FR-027`).
- **Postconditions:** Ticket priority updated and change audited.
- **Acceptance Criteria:**
  - Change persists and appears in activity history with old value, new value, actor, and timestamp.
  - Employee attempt to update priority on an existing ticket is rejected.
- **Source Trace:** `DEC-002`, `DEC-005`, `DOM-BR-008`

---

### 6.6 Module 6 — Assignment

#### `FR-021`: Self-Assign Ticket
- **Requirement ID:** `FR-021`
- **Requirement Description:** An active `IT Support Agent` or `Admin` shall be able to assign a ticket to themselves, updating `updated_at` and recording an audit entry.
- **Actor:** `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated as active Agent or Admin; ticket exists.
- **Expected Behavior:**
  1. Service verifies actor role is `IT Support Agent` or `Admin` and actor is active.
  2. Sets `assigned_to = actor.id`, updates `updated_at`, and logs audit entry (`FR-027`).
  3. Rejects `Employee` callers.
- **Postconditions:** Ticket is assigned to the calling Agent/Admin.
- **Acceptance Criteria:**
  - Self-assignment persists and logs old/new assignee in activity history (`BAC-003`, `BAC-004`).
- **Source Trace:** `DEC-002`, `DEC-005`, `DOM-BR-008`, `BAC-003`

#### `FR-022`: Assign or Reassign Ticket
- **Requirement ID:** `FR-022`
- **Requirement Description:** An `IT Support Agent` or `Admin` shall be able to assign or reassign a ticket to any active `IT Support Agent` or `Admin` (or clear assignee to unassigned if returning to triage).
- **Actor:** `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated as active Agent or Admin; ticket exists; target assignee (if non-null) exists.
- **Expected Behavior:**
  1. Reject `Employee` callers.
  2. Validate target assignee is active (`is_active = True`) and holds role `IT Support Agent` or `Admin`.
  3. Reject assignment to an `Employee` or deactivated user.
  4. Persist `assigned_to`, update `updated_at`, and record audit entry (`FR-027`).
- **Postconditions:** Ticket assignee updated and audited.
- **Acceptance Criteria:**
  - Assigning to an `Employee` or deactivated user fails with validation/business error.
  - Reassigning between active Agents logs the change in activity history.
- **Source Trace:** `DEC-002`, `DEC-005`, `DOM-BR-008`, `BAC-004`

---

### 6.7 Module 7 — Comments

#### `FR-023`: Add Public Comment to Ticket
- **Requirement ID:** `FR-023`
- **Requirement Description:** Authorized users shall be able to add a public comment (`is_internal = False`, body 1–3,000 characters) to a ticket.
- **Actor:** `Employee` (own tickets only), `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated; ticket exists; caller has access per Section 4.2.
- **Expected Behavior:**
  1. Validate `body` (1–3,000 characters, non-blank) via Pydantic.
  2. Reject `Employee` posting to another employee's ticket.
  3. Insert comment with `is_internal = False`, `author_id = actor.id`, UTC `created_at`.
  4. Update ticket `updated_at`.
- **Postconditions:** Public comment persists immutably on the ticket.
- **Acceptance Criteria:**
  - Empty or >3,000-character comments are rejected.
  - Employee commenting on another employee's ticket is rejected.
- **Source Trace:** `BR-012`, `DEC-006`, `DOM-BR-005`, `DOM-BR-006`, `FRC-004`

#### `FR-024`: Add Internal (IT-Only) Note to Ticket
- **Requirement ID:** `FR-024`
- **Requirement Description:** An `IT Support Agent` or `Admin` shall be able to add an internal note (`is_internal = True`, body 1–3,000 characters) visible only to Agents and Admins.
- **Actor:** `IT Support Agent`, `Admin`
- **Preconditions:** Actor is authenticated as active Agent or Admin; ticket exists.
- **Expected Behavior:**
  1. Service strictly rejects any `Employee` attempt to create a comment with `is_internal = True` (`EXC-003`).
  2. Validate `body` (1–3,000 characters, non-blank) via Pydantic.
  3. Persist comment with `is_internal = True`, `author_id = actor.id`, UTC `created_at`.
  4. Update ticket `updated_at`.
- **Postconditions:** Internal note persists immutably and is hidden from Employees and Employee-initiated AI calls.
- **Acceptance Criteria:**
  - `Employee` calling service with `is_internal = True` is rejected at the service layer (`BAC-002`).
  - Agents and Admins can create and view internal notes (`BAC-003`).
- **Source Trace:** `DEC-006`, `DOM-BR-005`, `DOM-BR-006`, `BAC-002`, `BAC-003`

#### `FR-025`: View Comments with Role-Based Visibility Filtering
- **Requirement ID:** `FR-025`
- **Requirement Description:** The system shall return ticket comments filtered at the service/repository layer according to the caller's role, strictly excluding internal notes (`is_internal = True`) for `Employee` callers.
- **Actor:** `Employee` (own tickets, public only), `IT Support Agent` (all), `Admin` (all)
- **Preconditions:** Actor is authenticated; ticket exists; caller has ticket view access.
- **Expected Behavior:**
  1. For `Employee`, enforce ownership and filter `is_internal = False` in backend query/service before returning data.
  2. For `IT Support Agent` and `Admin`, return both public replies and internal notes clearly labeled.
  3. Order comments deterministically by `created_at` (ascending/descending exact UI order is `Pending Business Clarification`, `PBC-006`).
- **Postconditions:** Read-only; internal notes never leak to `Employee` callers.
- **Acceptance Criteria:**
  - Zero `is_internal = True` records appear in service responses or UI for `Employee` users (`BAC-002`).
- **Source Trace:** `DEC-006`, `DOM-BR-006`, `BAC-002`

#### `FR-026`: Enforce Comment Immutability
- **Requirement ID:** `FR-026`
- **Requirement Description:** Existing comments (both public and internal) shall be immutable in the MVP; no edit or delete operation shall be provided or permitted.
- **Actor:** System (all roles restricted)
- **Preconditions:** Comment exists in SQLite.
- **Expected Behavior:**
  1. No service method or UI action exposes comment editing or deletion.
  2. Comments remain permanently linked to their original author and UTC creation timestamp.
- **Postconditions:** Audit trail of ticket conversation remains intact.
- **Acceptance Criteria:**
  - No edit/delete capability exists in UI or service layer.
- **Source Trace:** `DOM-BR-007`

---

### 6.8 Module 8 — Activity History

#### `FR-027`: Record Append-Only Audit Entry
- **Requirement ID:** `FR-027`
- **Requirement Description:** The system shall append an immutable audit history record on every ticket creation, status change, priority change, category change, assignment change, and title/description edit.
- **Actor:** System (triggered automatically by Ticket/Classification/Priority/Assignment services)
- **Preconditions:** A tracked ticket mutation succeeds.
- **Expected Behavior:**
  1. Within the same database transaction as the ticket mutation (where supported), insert an audit record containing `ticket_id`, `changed_by`, `field_name`, `old_value`, `new_value`, and UTC `changed_at`.
  2. Audit records cannot be edited or deleted in MVP.
- **Postconditions:** Every tracked change is permanently recorded with actor and UTC timestamp.
- **Acceptance Criteria:**
  - Changing status, priority, category, or assignee creates a corresponding audit row with accurate `old_value`, `new_value`, `changed_by`, and UTC `changed_at` (`BAC-004`).
  - Failed/rejected mutations do not write false audit entries.
- **Source Trace:** `DOM-BR-008`, `BAC-004`

#### `FR-028`: View Ticket Activity History with Role-Based Filtering
- **Requirement ID:** `FR-028`
- **Requirement Description:** Authorized users shall be able to view a ticket's append-only activity history, excluding any internal-note metadata/references when viewed by an `Employee`.
- **Actor:** `Employee` (own tickets, public field changes only), `IT Support Agent` (all), `Admin` (all)
- **Preconditions:** Actor is authenticated; ticket exists; caller has ticket view access.
- **Expected Behavior:**
  1. Enforce ticket ownership for `Employee`.
  2. Return chronological audit entries with actor display identifier, field name, old value, new value, and UTC timestamp.
  3. Never expose internal-note content or metadata to `Employee` callers.
- **Postconditions:** Read-only.
- **Acceptance Criteria:**
  - Employee sees history for own tickets only, with zero internal-note details exposed.
  - Agents/Admins see complete ticket audit history.
- **Source Trace:** `DEC-002`, `DOM-BR-006`, `DOM-BR-008`, `BAC-004`

---

### 6.9 Module 9 — Dashboard

#### `FR-029`: View Role-Scoped Summary Dashboard
- **Requirement ID:** `FR-029`
- **Requirement Description:** The system shall display a simple summary dashboard showing ticket counts grouped by **status** and **priority**, strictly scoped to the caller's role.
- **Actor:** `Employee` (own ticket counts only), `IT Support Agent` (team/all ticket counts), `Admin` (full team/all ticket counts)
- **Preconditions:** Actor is authenticated.
- **Expected Behavior:**
  1. Service aggregates counts directly from SQLite using parameterized queries scoped by `created_by = actor.id` for `Employee` and all tickets for `IT Support Agent` / `Admin`.
  2. Displays counts for all 7 statuses (`Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened`) and all 4 priorities (`Low`, `Medium`, `High`, `Critical`), showing `0` when no tickets match.
- **Postconditions:** Read-only.
- **Acceptance Criteria:**
  - Employee dashboard counts reflect only their own tickets.
  - Agent/Admin dashboard counts reflect all tickets in the system.
  - Counts match database state accurately after ticket creation or updates.
- **Source Trace:** `DEC-002`, `DEC-006`

---

### 6.10 Module 10 — Reports

#### `FR-030`: Reporting Module Scope Boundary
- **Requirement ID:** `FR-030`
- **Requirement Description:** Beyond the basic status and priority summary counts provided by Dashboard (`FR-029`), dedicated reporting features (such as trend reports, SLA compliance reports, agent workload reports, custom date-range analytics, or printable/downloadable reports) are **not defined in the approved MVP baseline**. **CSV and PDF exports are explicitly Out-of-Scope for MVP** per `DEC-006`.
- **Actor:** `Pending Business Clarification`
- **Preconditions:** N/A (not implemented in MVP unless approved via change control).
- **Expected Behavior:**
  - No CSV/PDF export or custom report builders shall be implemented during MVP.
  - Any future reporting requirements must be formally proposed, approved in `DECISIONS.md`, and added via change control (`BR-021`).
- **Postconditions:** Scope remains lean and faithful to `DEC-006`.
- **Acceptance Criteria:**
  - No unapproved CSV/PDF export or SLA report code is added without a new approved decision.
  - Clarification tracked under `PBC-009`.
- **Source Trace:** `DEC-006`, `BR-021`

---

### 6.11 Module 11 — AI Assistant

> [!NOTE]
> All AI requirements (`FR-031`–`FR-038`) execute **locally** via Ollama and the configured Llama model (`BR-004`, `BR-005`). **No external paid AI APIs** are permitted. Every AI capability is **assistive / human-in-the-loop only** (`DOM-BR-009`).

#### `FR-031`: AI Ticket Classification Suggestion
- **Requirement ID:** `FR-031`
- **Requirement Description:** The system shall invoke local Ollama + Llama to suggest a ticket category from the list of currently active categories; the suggestion requires explicit human approval and never auto-modifies the ticket.
- **Actor:** `Employee` (optional on own ticket draft only; cannot override locked fields), `IT Support Agent` (all tickets), `Admin` (all tickets)
- **Preconditions:** `AI_ENABLED = true`; caller is authorized; at least one active category exists.
- **Expected Behavior:**
  1. Service passes ticket title, description, and active category list to Ollama integration layer.
  2. Response is parsed and validated by Pydantic (`FR-035`) ensuring suggested category matches an **active** category.
  3. UI displays the validated suggestion as a recommendation only.
  4. Ticket record changes **only** if an authorized user explicitly accepts/applies it through standard validated ticket creation/update services (`FR-009` / `FR-017`).
- **Postconditions:** No database mutation occurs automatically from the AI call.
- **Acceptance Criteria:**
  - Suggested category outside the active category list is rejected.
  - Employee cannot apply AI output to alter a locked existing ticket's category.
  - Ticket remains unchanged until explicit user confirmation (`BAC-006`).
- **Source Trace:** `BR-013`–`BR-015`, `DEC-007`, `DOM-BR-009`–`DOM-BR-011`, `FRC-005`, `BAC-006`

#### `FR-032`: AI Priority Recommendation
- **Requirement ID:** `FR-032`
- **Requirement Description:** The system shall invoke local Ollama + Llama to recommend a priority level (`Low`, `Medium`, `High`, `Critical`); the recommendation requires explicit human approval and never auto-modifies the ticket.
- **Actor:** `Employee` (optional on own ticket draft only; cannot override locked fields), `IT Support Agent` (all tickets), `Admin` (all tickets)
- **Preconditions:** `AI_ENABLED = true`; caller is authorized.
- **Expected Behavior:**
  1. Service sends permitted ticket text (title + description) to Ollama integration layer.
  2. Response is parsed and validated by Pydantic (`FR-035`) against the exact 4-value priority enum.
  3. UI displays recommendation (and brief rationale if included in schema).
  4. Ticket priority updates **only** when an authorized user explicitly accepts and submits via `FR-009` or `FR-020`.
- **Postconditions:** No automatic ticket mutation occurs.
- **Acceptance Criteria:**
  - Invalid priority outputs (e.g., `"Urgent"`) are rejected safely.
  - Employee cannot override priority on an existing ticket using AI output.
- **Source Trace:** `BR-013`–`BR-015`, `DEC-007`, `DOM-BR-009`–`DOM-BR-011`, `FRC-006`, `BAC-006`

#### `FR-033`: AI Ticket Summarization
- **Requirement ID:** `FR-033`
- **Requirement Description:** The system shall invoke local Ollama + Llama to generate a validated summary of a ticket using **only data the requesting user is authorized to see** (strictly excluding internal notes for `Employee` callers).
- **Actor:** `Employee` (own tickets, **public content only**), `IT Support Agent` (all tickets), `Admin` (all tickets)
- **Preconditions:** `AI_ENABLED = true`; actor has view permission on target ticket.
- **Expected Behavior:**
  1. Service checks ticket access permissions (`FR-010`).
  2. Service fetches role-filtered comments (`FR-025`) — when caller is `Employee`, **all `is_internal = True` notes are strictly excluded before constructing the prompt**.
  3. Ollama returns summary, which Pydantic validates for structure and length limits (`FR-035`).
  4. UI renders summary clearly marked as AI-generated; no ticket fields are modified.
- **Postconditions:** No ticket mutation occurs; internal notes are never leaked via AI prompt or output.
- **Acceptance Criteria:**
  - Mocked AI integration test verifies the prompt built for an `Employee` contains **zero** internal note text (`DOM-BR-011`, `BAC-002`).
  - Summary exceeding `2,000` characters is rejected safely (`DEC-016`).
- **Source Trace:** `BR-013`–`BR-015`, `DEC-007`, `DOM-BR-010`, `DOM-BR-011`, `FRC-007`, `BAC-002`, `BAC-006`

#### `FR-034`: AI Response Suggestion
- **Requirement ID:** `FR-034`
- **Requirement Description:** The system shall allow `IT Support Agent` and `Admin` users to request a draft reply suggestion generated by local Ollama + Llama; `Employee` access is strictly prohibited, and no comment is ever posted automatically.
- **Actor:** `IT Support Agent`, `Admin` *(strictly prohibited for `Employee`)*
- **Preconditions:** `AI_ENABLED = true`; actor is active `IT Support Agent` or `Admin`; ticket exists.
- **Expected Behavior:**
  1. Service rejects any `Employee` caller (`EXC-003`).
  2. Service builds prompt from ticket details and comments (including internal IT notes as private context for Agent/Admin, instructing a public-safe draft).
  3. Response is parsed and validated by Pydantic (`FR-035`) respecting comment length bounds (1–3,000 chars).
  4. UI displays draft reply allowing the Agent/Admin to edit, discard, or explicitly submit via `FR-023` / `FR-024`.
- **Postconditions:** No comment is persisted unless the Agent/Admin explicitly submits it.
- **Acceptance Criteria:**
  - `Employee` invocation raises authorization error at the service layer (`BAC-002`).
  - Valid draft does not appear in ticket comments until explicitly posted (`BAC-006`).
- **Source Trace:** `BR-013`–`BR-015`, `DEC-007`, `DOM-BR-009`, `FRC-008`, `BAC-002`, `BAC-006`

#### `FR-035`: AI Output Validation and Rejection
- **Requirement ID:** `FR-035`
- **Requirement Description:** Every response received from Ollama shall be parsed and validated against strict Pydantic v2 response models before being returned to the UI or used anywhere in the application.
- **Actor:** System / AI Integration & Service Layers
- **Preconditions:** An AI call receives a raw response from Ollama.
- **Expected Behavior:**
  1. Attempt structured JSON parsing of the LLM output.
  2. Validate against the corresponding Pydantic model (active category membership, priority enum membership, non-empty text, max length bounds).
  3. If parsing or validation fails, discard the raw output, log the failure safely (without exposing secrets), and return a clean user-friendly error message.
- **Postconditions:** Invalid or malformed AI outputs never reach ticket persistence or corrupt UI state.
- **Acceptance Criteria:**
  - Malformed JSON, wrong enum values, unknown/disabled category names, and oversized text are all rejected safely and verified via mocked `pytest` tests (`BAC-008`).
- **Source Trace:** `BR-012`, `BR-014`, `RULE-005`, `DOM-BR-010`, `BAC-008`

#### `FR-036`: AI Graceful Degradation and Feature Toggle
- **Requirement ID:** `FR-036`
- **Requirement Description:** When `AI_ENABLED = false`, or when Ollama is stopped, unreachable, times out, or returns an error, the system shall present a non-blocking warning while 100% of core non-AI ticket operations remain fully functional.
- **Actor:** System (all roles affected gracefully)
- **Preconditions:** Core application is running; AI toggle is off or Ollama call fails.
- **Expected Behavior:**
  1. Check `AI_ENABLED` before attempting outbound HTTP calls.
  2. Catch connection errors, HTTP errors, and timeouts bounded by `OLLAMA_TIMEOUT_SECONDS`.
  3. Return structured unavailable/error status to Streamlit UI to display a clear, non-blocking warning.
  4. Never block startup, login, ticket CRUD, comments, assignment, status transitions, dashboard, or admin flows.
- **Postconditions:** Core database and ticket workflows remain completely unaffected.
- **Acceptance Criteria:**
  - With Ollama stopped/mocked unreachable, creating, viewing, updating, commenting, filtering, and closing tickets all succeed without errors or crashes (`BAC-007`).
- **Source Trace:** `BR-016`, `RULE-007`, `DOM-BR-012`, `FRC-009`, `BAC-007`

#### `FR-037`: Environment Variable & Configuration Validation
- **Requirement ID:** `FR-037`
- **Requirement Description:** The system shall load application configuration from environment variables and validate settings via Pydantic where appropriate.
- **Actor:** System (startup / config module)
- **Preconditions:** Environment variables (or optional `.env` file via `python-dotenv`) are present or defaults apply.
- **Expected Behavior:**
  1. Load baseline variables: `APP_ENV`, `DB_PATH`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`, `AI_ENABLED`, `LOG_LEVEL`, `SEED_DEMO_DATA`.
  2. Validate types and safe bounds (e.g., `OLLAMA_TIMEOUT_SECONDS > 0`, valid URL scheme for `OLLAMA_BASE_URL`).
  3. Fail fast with clear message on invalid configuration values.
- **Postconditions:** Validated immutable config object supplied to DB, AI, and logging layers.
- **Acceptance Criteria:**
  - Changing `OLLAMA_MODEL` or `DB_PATH` via env vars redirects behavior without code edits (`AC-002`).
  - Finalized env var list confirmed in Phase 4 (`SYSTEM_ARCHITECTURE.md`).
- **Source Trace:** `BR-007`, `BR-012`, `DEC-007`, `DEC-008`, `AC-002`

#### `FR-038`: AI Suggestion Metadata Persistence
- **Requirement ID:** `FR-038`
- **Requirement Description:** Per `DEC-017`, the system shall persist lightweight, append-only AI suggestion metadata (`id`, `ticket_id`, `requested_by`, `capability`, `model_name`, `status`, `created_at`) in `ai_suggestions` (`003_ai_suggestions.sql`) without storing raw prompts, internal notes, or complete generated text.
- **Actor:** System (recorded by `AIAssistantService`; viewed per RBAC)
- **Preconditions:** AI suggestion requested (`FR-031`–`FR-034`).
- **Expected Behavior:**
  1. Record append-only metadata row on AI invocation (`generated`, `unavailable`, `validation_failed`) or explicit user feedback (`accepted`, `rejected`).
  2. Never persist raw prompts, internal notes, or full generated text.
  3. Enforce RBAC on reads (`Employee`: own tickets' non-internal capabilities only, never `reply_draft`; `Agent`/`Admin`: all).
- **Postconditions:** Append-only AI audit metadata stored in SQLite.
- **Acceptance Criteria:**
  - Metadata persists cleanly; `Employee` cannot retrieve `reply_draft` metadata or another user's ticket metadata (`DEC-017`).
- **Source Trace:** `DOM-BR-013`

---

## 7. Input Requirements

All inputs are validated via Pydantic v2 models (`BR-012`) before reaching business services or SQLite.

| Input Group | Field | Type | Required | Approved Constraints / Notes | Source |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Login (`FR-001`)** | `username` | string | Yes | Trimmed, case-insensitive, 3–32 chars (`^[A-Za-z0-9._-]+$` starting with letter/digit) | `DEC-003`, `DEC-011` |
| | `password` | string | Yes | Non-blank; never logged or echoed | `DEC-003` |
| **User Create (`FR-005`)** | `username` | string | Yes | Unique (case-insensitive), trimmed, 3–32 chars, `^[A-Za-z0-9._-]+$` starting with letter/digit | `DEC-002`, `DEC-011` |
| | `role` | enum | Yes | `Employee`, `IT Support Agent`, `Admin` | `DEC-002` |
| | `password` | string | Yes | 15–128 characters (no mandatory composition rules) | `DEC-011`, `DOM-BR-002` |
| **Ticket Create (`FR-009`)** | `title` | string | Yes | 5–150 characters | `BUSINESS_REQUIREMENTS.md` Sec. 4 |
| | `description` | string | Yes | 10–5,000 characters | `BUSINESS_REQUIREMENTS.md` Sec. 4 |
| | `category` | string/ID | Yes | Must match an active category | `DEC-005`, `FR-018` |
| | `priority` | enum | No | `Low`, `Medium`, `High`, `Critical` (default `Medium`) | `DEC-005` |
| **Ticket Edit (`FR-012`)** | `title`, `description` | string | At least 1 / both | Same bounds as creation (5–150; 10–5,000) | `BUSINESS_REQUIREMENTS.md` Sec. 4 |
| **Status Transition (`FR-013`–`FR-016`)** | `next_status` | enum | Yes | `Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened` | `DEC-005` |
| | `resolution_note` | string | Conditional | Required non-blank when moving to `Resolved` (max len: `PBC-002`) | `FR-014` |
| | `comment_body` | string | Conditional | Required for `Open → Pending` and `Resolved → Open` (1–3,000 chars) | `FR-013`, `FR-015` |
| **Category Mgmt (`FR-018`)** | `name` | string | Yes | Unique, non-blank (max len: `PBC-002`) | `DEC-005` |
| | `is_active` | bool | Yes | Enable/disable flag | `DEC-005` |
| **Assignment (`FR-021`, `FR-022`)** | `assigned_to` | int/ID | Optional (nullable) | Must be active `IT Support Agent` or `Admin` | `DEC-005` |
| **Comment (`FR-023`, `FR-024`)** | `body` | string | Yes | 1–3,000 characters, non-blank | `DOM-BR-005` |
| | `is_internal` | bool | Yes | Default `False`; `True` forbidden for `Employee` | `DOM-BR-006` |
| **Search/Filter (`FR-011`)** | `status`, `priority`, `category`, `assigned_to`, `keyword`, `sort_by` | optional | No | Must validate against enums/allow-lists; parameterized SQL | `DEC-006`, `RULE-004` |
| **Env Config (`FR-037`)** | `APP_ENV`, `DB_PATH`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`, `AI_ENABLED`, `LOG_LEVEL`, `SEED_DEMO_DATA` | env vars | No (defaults exist) | Validated via Pydantic config model | `BUSINESS_REQUIREMENTS.md` Sec. 7 |

---

## 8. Output Requirements

| Output Area | Expected Output | Format / Channel | Role Restrictions |
| :--- | :--- | :--- | :--- |
| **Authentication** | Authenticated workspace session or safe error message (never exposes hash/salt) | Streamlit UI / Service DTO | All |
| **User Management** | User list table showing safe fields (no hashes/salts) | Streamlit UI / Service DTO | `Admin` only |
| **Ticket Detail & List** | Ticket key (`TKT-xxxx`), fields, status badge, priority, assignee, UTC timestamps | Streamlit UI / Service DTO | `Employee`: own only; Agent/Admin: all |
| **Comments** | Chronological list of comments clearly distinguishing public replies vs. internal IT notes | Streamlit UI / Service DTO | Internal notes hidden from `Employee` |
| **Activity History** | Append-only audit entries (`field_name`, `old_value`, `new_value`, `changed_by`, `changed_at`) | Streamlit UI / Service DTO | Internal-note references hidden from `Employee` |
| **Dashboard** | Counts grouped by all 7 statuses and all 4 priorities | Streamlit UI / Service DTO | `Employee`: own counts; Agent/Admin: team counts |
| **AI Suggestions** | Structured, Pydantic-validated suggestion clearly labeled **AI-generated / requires approval** (or non-blocking unavailable warning) | Streamlit UI / Service DTO | Per Section 4.2 |
| **Outbound Ollama Calls** | Local HTTP request payload to `OLLAMA_BASE_URL` for model `OLLAMA_MODEL` | Outbound HTTP (internal module only) | **No inbound REST API** (`DEC-004`) |

---

## 9. Validation Requirements

1. **Schema Validation (`BR-012`, `RULE-005`):** Use Pydantic v2 models at service boundaries for login, user creation/updates, ticket creation/updates, comments, AI responses, and app configuration.
2. **Domain Enum Validation:** Enforce exact approved values for:
   - Roles: `Employee`, `IT Support Agent`, `Admin`
   - Priorities: `Low`, `Medium`, `High`, `Critical`
   - Statuses: `Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened`
3. **Reference Integrity Validation:** Verify referenced `category`, `created_by`, and `assigned_to` exist and satisfy active/role constraints (`PRAGMA foreign_keys = ON` + service checks).
4. **String & Whitespace Validation:** Trim/reject whitespace-only values for required fields (`title`, `description`, `comment.body`, `resolution_note`, `username`, `category.name`).
5. **Transition Matrix Validation:** Validate `(current_status, next_status, role)` plus conditional preconditions (`resolution_note` for `Resolved`; comment for `Open → Pending` and `Resolved → Open`).
6. **AI Output Validation (`FR-035`):** Strict JSON + Pydantic validation checking active category membership, priority enum membership, non-empty output, and length bounds.
7. **SQL Injection Prevention (`RULE-004`):** All DB queries use parameterized SQL (`?` placeholders); sort fields come strictly from an explicit allow-list.

---

## 10. Business Rules Summary

All applicable rules from approved project documents are consolidated below without alteration:

| Source Rule Group | IDs | Summary |
| :--- | :--- | :--- |
| **Governance & Delivery Rules** | `RULE-001`–`RULE-003`, `RULE-008`–`RULE-013` | No invented requirements; document ambiguities/assumptions; approved stack only; mocked AI tests; honest test reporting; modular architecture (not all in `app.py`); 8-step feature workflow; no silent requirement changes; phase-gate approval before coding. |
| **Data & Security Rules** | `RULE-004`, `DOM-BR-001`–`DOM-BR-004` | Parameterized SQL via built-in `sqlite3`; pre-seeded accounts with salted PBKDF2-HMAC-SHA256 hashes; deactivated users blocked while preserving history; server-side auth & permission checks on every service call. |
| **Comments & Audit Rules** | `DOM-BR-005`–`DOM-BR-008` | Comment body 1–3,000 chars with `is_internal` flag; Employees blocked from viewing/creating internal notes and internal notes stripped from Employee AI context; comments immutable; append-only audit history on every tracked change. |
| **AI Safety & Resilience Rules** | `RULE-005`–`RULE-007`, `DOM-BR-009`–`DOM-BR-013` | AI strictly assistive / human-in-the-loop; Pydantic-validate every AI output before use; AI never bypasses business rules or permissions; AI prompts contain only caller-permitted data; core app remains fully usable when Ollama is unavailable. |

---

## 11. Error Handling Strategy

| Error Category | Handling Behavior | User-Facing Message Principle | Technical Logging |
| :--- | :--- | :--- | :--- |
| **Validation Error** | Reject via Pydantic/service before DB write | Clear field-specific explanation | `INFO`/`DEBUG` (no passwords/secrets) |
| **Authentication Error** | Deny login; do not create session | Generic safe message (avoid leaking whether username or password failed where appropriate) | `WARNING` (username only, never password) |
| **Authorization Error** | Raise typed permission exception; abort operation | Clear "not permitted" message without exposing hidden record existence/details | `WARNING` |
| **Not Found Error** | Raise typed not-found exception | Clear "record not found" message | `INFO` |
| **Business Rule / Workflow Error** | Reject transition/assignment; keep prior DB state intact | Explain rule violated (e.g., resolution note required) | `INFO` |
| **Database Error** | Roll back transaction; never swallow silently | Safe generic error ("Unable to save changes; please try again") | `ERROR` with context (no secrets) |
| **Ollama Unavailable / Timeout** | Catch network/HTTP/timeout errors gracefully (`FR-036`) | Non-blocking warning; keep non-AI features active | `WARNING` |
| **Invalid AI Response** | Discard invalid output (`FR-035`); never apply | Friendly notice that AI response could not be validated | `WARNING` |

*No raw Python stack traces, SQL queries, password hashes, or salts may be displayed to end users in Streamlit UI.*

---

## 12. Exception Scenarios

| ID | Scenario | Trigger | Expected System Behavior | Related `FR` |
| :--- | :--- | :--- | :--- | :--- |
| **EXC-001** | Deactivated user attempts login | `is_active = False` submits valid password | Login rejected; no session created; clear deactivated-account message | `FR-001`, `FR-008` |
| **EXC-002** | Employee tries to view/comment/edit/summarize another employee's ticket | `created_by != actor.id` | Service raises authorization error; zero ticket/comment data returned | `FR-010`, `FR-012`, `FR-023`, `FR-033` |
| **EXC-003** | Employee attempts internal note or AI response suggestion | `Employee` passes `is_internal=True` or invokes `FR-034` | Service rejects immediately with authorization error; DB untouched; Ollama not called | `FR-024`, `FR-034` |
| **EXC-004** | Resolve without `resolution_note` | Agent moves `In Progress` → `Resolved` with blank note | Transition rejected; status remains `In Progress`; `resolved_at` remains empty | `FR-014` |
| **EXC-005** | Non-Admin attempts `Closed → Open` | `Employee` or `IT Support Agent` tries reopening a `Closed` ticket | Transition rejected; status remains `Closed` | `FR-015` |
| **EXC-006** | Invalid status jump | e.g., `Open → Resolved` directly | Transition rejected per matrix; no audit row created | `FR-013` |
| **EXC-007** | Assign ticket to `Employee` or inactive user | Invalid target `assigned_to` | Assignment rejected; previous assignee unchanged | `FR-022` |
| **EXC-008** | Disable category referenced by existing tickets | Admin disables `Network` | `Network` blocked for new tickets/updates; historical `Network` tickets still display cleanly | `FR-018` |
| **EXC-009** | Duplicate username or category name | Admin inserts existing unique key | SQLite/service rejects cleanly with duplicate-entry validation message | `FR-005`, `FR-018` |
| **EXC-010** | Ollama service stopped or times out | Local HTTP connection refused or exceeds `OLLAMA_TIMEOUT_SECONDS` | Non-blocking warning shown; user can continue all core ticket actions normally | `FR-036` |
| **EXC-011** | Ollama returns malformed JSON or invalid category/priority | e.g., non-JSON text or `"Urgent"` priority | Pydantic validation rejects output; safe error displayed; ticket untouched | `FR-035` |
| **EXC-012** | SQLite write/lock/constraint failure | Unexpected DB exception during write | Transaction rolled back atomically; safe error shown; error logged | `FR-009`–`FR-027` |

---

## 13. Non-Functional Requirements

*(IDs `NFR-001`–`NFR-010` are preserved unchanged from `BRD_ANALYSIS.md`; `NFR-011`–`NFR-013` reflect newly approved baseline requirements.)*

| NFR ID | Category | Requirement | Source Trace | Numeric Target |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-001** | Modularity / Architecture | Codebase must separate Streamlit presentation, Pydantic schemas, business services, database repositories, SQLite config, Ollama integration, and utilities (not all logic in `app.py`). | `BR-010`, `BRD_ANALYSIS.md` | None stated |
| **NFR-002** | Configurability | Settings must be externalized via environment variables and validated with Pydantic where appropriate. | `BR-007`, `FR-037` | None stated |
| **NFR-003** | Data Integrity & SQL Security | Normalized SQLite database with PK/FK/constraints, `PRAGMA foreign_keys = ON`, and parameterized SQL across all queries. | `BR-011`, `RULE-004`, `DEC-009` | None stated |
| **NFR-004** | Reliability / Validation | All structured inputs and AI outputs must pass Pydantic v2 schema validation before use. | `BR-012`, `BR-014`, `FR-035` | None stated |
| **NFR-005** | Resilience / Fault Tolerance | 100% of core non-AI ticket operations must remain operational when Ollama is unavailable or disabled. | `BR-016`, `DOM-BR-012`, `FR-036` | 100% core ops *(qualitative)* |
| **NFR-006** | Privacy / Cost / Local AI | AI runs locally via Ollama + Llama model; zero external paid AI APIs or cloud transmission of ticket data. | `BR-004`, `BR-005` | 0 external paid APIs |
| **NFR-007** | AI Safety / Authorization | AI outputs must never bypass business rules, role permissions, or human approval; Employee prompts never include internal notes. | `BR-015`, `DOM-BR-009`, `DOM-BR-011` | Zero bypasses |
| **NFR-008** | Maintainability & Traceability | Requirements, code, DB schema, tests, and docs must stay consistent; automated tests must map to FRD IDs. | `BR-018`, `BR-021` | None stated |
| **NFR-009** | Testability | Automated `pytest` suite covering unit, integration, DB, Pydantic, mocked AI (no live Ollama required), and role/permission tests. | `BR-017`, `RULE-008` | Coverage %: `PBC-012` |
| **NFR-010** | Context / Token Efficiency | Antigravity persistent context (`AGENTS.md`, rules, skills) must remain concise using progressive disclosure. | `BR-009` | None stated |
| **NFR-011** | Credential Security | Passwords stored strictly as salted `hashlib.pbkdf2_hmac("sha256", ...)` hashes (`600,000` default iterations, configurable for tests); never plaintext in DB, logs, or UI responses. | `DEC-003`, `DEC-011`, `DOM-BR-002` | `600,000` iterations |
| **NFR-012** | Schema Versioning | SQLite schema managed via numbered, idempotent SQL migration scripts tracked in `schema_migrations`. | `DEC-009`, `BR-011` | None stated |
| **NFR-013** | Auditability | Append-only audit history records for tracked ticket changes and immutable comments preserve traceability. | `DOM-BR-007`, `DOM-BR-008` | Retention: `PBC-012` |

**Non-Functional Targets Explicitly `Pending Business Clarification` (`PBC-012`):**
Page/query latency targets, concurrent user count / SQLite busy-timeout expectations, backup/recovery objectives, accessibility standards (e.g., WCAG), log rotation/retention policy, and minimum `pytest` code coverage percentage. *(No targets invented.)*

---

## 14. Acceptance Criteria

Individual functional acceptance criteria are specified inside every requirement block (`FR-001`–`FR-038`). At the system level, Phase 2–12 acceptance maps directly to the approved criteria:

| Approved Criterion | Summary | Covered By `FR` / `NFR` |
| :--- | :--- | :--- |
| **`BAC-001`** | Authenticated Employee creates ticket with `TKT-xxxx` key and initial status `Open` | `FR-001`, `FR-009`, `FR-019` |
| **`BAC-002`** | Employee isolation (own tickets only, no internal notes, no assign, no AI reply suggestion; Employee AI summary excludes internal notes) | `FR-003`, `FR-010`, `FR-011`, `FR-021`–`FR-025`, `FR-033`, `FR-034` |
| **`BAC-003`** | Agent filters, self-assigns, adds public/internal comments, transitions `Open → In Progress → Resolved` (blocked without `resolution_note`) | `FR-011`, `FR-013`, `FR-014`, `FR-021`, `FR-023`, `FR-024` |
| **`BAC-004`** | Status, priority, category, and assignment changes recorded in append-only audit history with actor & UTC timestamp | `FR-027`, `FR-028`, `NFR-013` |
| **`BAC-005`** | Admin manages users/roles/active state and categories; deactivated users cannot log in | `FR-005`–`FR-008`, `FR-018` |
| **`BAC-006`** | All 4 AI features return Pydantic-validated suggestions requiring explicit human acceptance | `FR-031`–`FR-035`, `NFR-004`, `NFR-007` |
| **`BAC-007`** | Core non-AI ticket workflows continue cleanly when Ollama is stopped/unreachable | `FR-036`, `NFR-005` |
| **`BAC-008`** | Invalid passwords, deactivated accounts, invalid transitions, and malformed AI JSON rejected safely & tested with `pytest` | `FR-001`, `FR-013`, `FR-035`, `NFR-009`, `NFR-011` |
| **`AC-001`–`AC-010`** | Delivery, stack, env var, modularity, DB, validation, resilience, `pytest`, and phase-reporting criteria | `NFR-001`–`NFR-012`, `FR-037` |

---

## 15. Requirement Traceability

### 15.1 Functional Requirement Traceability Matrix

| `FR` ID | Module | Source `BR` / `DOM-BR` / `RULE` | Decision(s) | Analysis `FRC` / `BAC` |
| :--- | :--- | :--- | :--- | :--- |
| `FR-001` | Authentication | `DOM-BR-001`, `DOM-BR-002`, `DOM-BR-003` | `DEC-003` | `FRC-001`, `BAC-005`, `BAC-008` |
| `FR-002` | Authentication | `DOM-BR-004` | `DEC-003` | — |
| `FR-003` | Authentication | `DOM-BR-004`, `BR-015`, `BR-017` | `DEC-002`, `DEC-003` | `FRC-010`, `BAC-002` |
| `FR-004` | Authentication | `DOM-BR-001`, `DOM-BR-002` | `DEC-003` | — |
| `FR-005` | User Management | `DOM-BR-002`, `BR-012` | `DEC-002` | `BAC-005` |
| `FR-006` | User Management | `DOM-BR-002`, `DOM-BR-004` | `DEC-002` | `BAC-005` |
| `FR-007` | User Management | `DOM-BR-004` | `DEC-002` | `BAC-005` |
| `FR-008` | User Management | `DOM-BR-003` | `DEC-002` | `BAC-005`, `BAC-008` |
| `FR-009` | Ticket Management | `BR-001`, `BR-012`, `DOM-BR-008` | `DEC-005` | `FRC-002`, `BAC-001` |
| `FR-010` | Ticket Management | `DOM-BR-004`, `DOM-BR-006` | `DEC-002`, `DEC-005` | `BAC-002` |
| `FR-011` | Ticket Management | `RULE-004`, `DOM-BR-004` | `DEC-006` | `BAC-002`, `BAC-003` |
| `FR-012` | Ticket Management | `BR-012`, `DOM-BR-008` | `DEC-002`, `DEC-005` | `FRC-003` |
| `FR-013` | Ticket Management | `DOM-BR-008` | `DEC-005` | `FRC-003`, `BAC-003`, `BAC-004`, `BAC-008` |
| `FR-014` | Ticket Management | `BR-012` | `DEC-005` | `BAC-003` |
| `FR-015` | Ticket Management | `DOM-BR-008` | `DEC-005` | `BAC-003`, `BAC-004` |
| `FR-016` | Ticket Management | `DOM-BR-008` | `DEC-005` | — |
| `FR-017` | Ticket Classification | `DOM-BR-008` | `DEC-002`, `DEC-005` | `BAC-004` |
| `FR-018` | Ticket Classification | `BR-011` | `DEC-002`, `DEC-005` | `BAC-005` |
| `FR-019` | Priority Management | `BR-012` | `DEC-005` | `BAC-001` |
| `FR-020` | Priority Management | `DOM-BR-008` | `DEC-002`, `DEC-005` | `BAC-004` |
| `FR-021` | Assignment | `DOM-BR-008` | `DEC-002`, `DEC-005` | `BAC-003`, `BAC-004` |
| `FR-022` | Assignment | `DOM-BR-008` | `DEC-002`, `DEC-005` | `BAC-004` |
| `FR-023` | Comments | `BR-012`, `DOM-BR-005`, `DOM-BR-006` | `DEC-006` | `FRC-004`, `BAC-002`, `BAC-003` |
| `FR-024` | Comments | `BR-012`, `DOM-BR-005`, `DOM-BR-006` | `DEC-006` | `FRC-004`, `BAC-002`, `BAC-003` |
| `FR-025` | Comments | `DOM-BR-006` | `DEC-006` | `BAC-002` |
| `FR-026` | Comments | `DOM-BR-007` | `DEC-006` | — |
| `FR-027` | Activity History | `DOM-BR-008` | `DEC-006` | `BAC-004` |
| `FR-028` | Activity History | `DOM-BR-006`, `DOM-BR-008` | `DEC-002`, `DEC-006` | `BAC-004` |
| `FR-029` | Dashboard | `RULE-004`, `DOM-BR-004` | `DEC-002`, `DEC-006` | — |
| `FR-030` | Reports | `BR-021` | `DEC-006` | *(Out of MVP Scope / `PBC-009`)* |
| `FR-031` | AI Assistant | `BR-013`–`BR-015`, `DOM-BR-009`–`DOM-BR-011` | `DEC-007` | `FRC-005`, `BAC-006` |
| `FR-032` | AI Assistant | `BR-013`–`BR-015`, `DOM-BR-009`–`DOM-BR-011` | `DEC-007` | `FRC-006`, `BAC-006` |
| `FR-033` | AI Assistant | `BR-013`–`BR-015`, `DOM-BR-010`, `DOM-BR-011` | `DEC-007` | `FRC-007`, `BAC-002`, `BAC-006` |
| `FR-034` | AI Assistant | `BR-013`–`BR-015`, `DOM-BR-009` | `DEC-007` | `FRC-008`, `BAC-002`, `BAC-006` |
| `FR-035` | AI Assistant | `BR-012`, `BR-014`, `RULE-005`, `DOM-BR-010` | `DEC-007` | `BAC-006`, `BAC-008` |
| `FR-036` | AI Assistant | `BR-016`, `RULE-007`, `DOM-BR-012` | `DEC-007` | `FRC-009`, `BAC-007` |
| `FR-037` | AI Assistant | `BR-007`, `BR-012` | `DEC-007`, `DEC-008` | `AC-002` |
| `FR-038` | AI Assistant | `DOM-BR-013` | `DEC-007` | *(`PBC-011` — Phase 5)* |

### 15.2 Pending Business Clarifications

| ID | Topic | Exact Gap / Ambiguity Found | Related `FR` / `NFR` | Recommended Resolution Point |
| :--- | :--- | :--- | :--- | :--- |
| **PBC-001** | `DECISIONS.md` Path Discrepancy | Prompt 02 referenced `docs/requirements/DECISIONS.md`, whereas the file resides at `docs/project/DECISIONS.md` per `BRD.md` Sec. 3. | Document metadata | Confirm `docs/project/DECISIONS.md` as canonical path. |
| **PBC-002** | Missing Field Bounds & Profile Fields | **Resolved (`DEC-011`, `DEC-012`):** Username rules (`DEC-011`); no extra `users` profile fields; category names 2–50 chars (case-insensitive unique); `resolution_note` 1–2,000 chars (`DEC-012`). | `FR-001`, `FR-005`, `FR-014`, `FR-018` | Approved (`2026-12-23`). |
| **PBC-003** | Starter Credentials, Password Policy & PBKDF2 Iterations | **Resolved (`DEC-011`):** Explicit env/CLI seeding (`A1`), 15–128 char password policy (`C4`), `600,000` PBKDF2 iterations configurable for tests (`D1`), and failed-login protection. | `FR-001`, `FR-004`, `FR-005`, `NFR-011` | Approved (`2026-12-23`). |
| **PBC-004** | Last Active Admin Safeguard | **Resolved (`DEC-011`):** Prevent deactivating or demoting the last remaining active `Admin`. | `FR-007`, `FR-008` | Approved (`2026-12-23`). |
| **PBC-005** | Employee Initial Category/Priority Nuance | `BUSINESS_REQUIREMENTS.md` Sec. 2 says *"can suggest initial priority on create"*, while `BAC-001` says *"create a ticket with title, description, category, and priority"*. Confirm Employees select both `category` and `priority` at creation time (then locked from Employee edits afterward). | `FR-009`, `FR-017`, `FR-019` | Confirm before Phase 3/4. |
| **PBC-006** | Default Sort, Pagination & Comment Order | **Resolved (`DEC-013`):** Default sort `updated_at DESC`; pagination `20` per page (`limit`/`offset`); comments & history chronological (`created_at ASC` / `changed_at ASC`). | `FR-011`, `FR-025`, `FR-028` | Approved (`2026-12-23`). |
| **PBC-007** | `Pending → In Progress` Trigger | **Resolved (`DEC-014`):** Explicit action only; posting a public comment does not auto-transition status. | `FR-013`, `FR-023` | Approved (`2026-12-23`). |
| **PBC-008** | `Closed → Open` Reopen Policy Note | **Resolved (`DEC-015`):** `Admin` only; clears both `closed_at` and `resolved_at` while preserving `ticket_history`. | `FR-015` | Approved (`2026-12-23`). |
| **PBC-009** | Expanded Reports Scope | Prompt 02 lists a `Reports` module, whereas `DEC-006` excludes CSV/PDF exports and defines only Dashboard counts. Confirm whether any additional non-export reports are desired in a future phase. | `FR-030` | Confirm MVP keeps `FR-029` only. |
| **PBC-010** | AI Summary Max Length & Internal Note Inclusion for Agents | **Resolved (`DEC-016`):** Summary max `2,000` chars; Agent/Admin `suggest_response` uses internal notes as private context for public-safe drafts; `Employee` blocked from `suggest_response` and `Employee` summaries strip internal notes. | `FR-033`, `FR-034` | Approved (`2026-12-23`). |
| **PBC-011** | AI Suggestion Metadata Persistence | **Resolved (`DEC-017`):** Persist lightweight append-only metadata in `ai_suggestions` (`003_ai_suggestions.sql`); no raw prompts, internal notes, or full text; RBAC enforced on reads. | `FR-038` | Approved (`2026-12-23`). |
| **PBC-012** | Numeric NFRs & Python 3.15 Compatibility | Missing latency targets, concurrent user expectations, `pytest` coverage %, audit retention, and verification of `pydantic`/`streamlit` wheel availability on installed `Python 3.15.3` vs. a 3.12/3.13 venv. | `NFR-001`–`NFR-013`, Sec. 2 | Confirm Python venv in Phase 7; NFR targets if required. |
| **PBC-013** | Transition Rules for `Assigned` and `Reopened` Statuses | **Confirmed Unresolved (`DEC-018`):** Keep `PBC-013` unresolved and unimplemented; preserve strictly the 12 approved transitions. | `FR-013`, `FR-015`, `FR-021`, `FR-022` | Deferred. |
