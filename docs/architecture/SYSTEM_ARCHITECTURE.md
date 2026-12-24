# System Architecture — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-ARC-001` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 4: System Architecture Design *(14-Phase Roadmap)* |
| **Authoritative Inputs** | [`BUSINESS_REQUIREMENTS.md`](../requirements/BUSINESS_REQUIREMENTS.md), [`FRD.md`](../requirements/FRD.md), [`USE_CASES.md`](../requirements/USE_CASES.md), [`DECISIONS.md`](../project/DECISIONS.md) |
| **Companion Doc** | [`docs/api/API_ENDPOINTS.md`](../api/API_ENDPOINTS.md) |
| **Date** | `2026-12-23` |

> [!NOTE]
> All previously approved project decisions (`DEC-001`–`DEC-010`) remain unchanged: **3 roles** (`Employee`, `IT Support Agent`, `Admin` incl. IT Managers), **6 categories** (`Hardware`, `Software`, `Network`, `Access Management`, `Email`, `Other`), **4 priorities** (`Low`, `Medium`, `High`, `Critical`), **7 statuses** (`Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened`), default Ollama model **`llama3.2:3b`**, and **CSV/PDF exports out of MVP scope**.

---

## 1. Overall Architecture

The system is a **locally hosted, single-process modular Python application** using **Streamlit** for presentation, **Pydantic v2** for validation, **built-in `sqlite3`** for persistence, and **Ollama + local Llama** (`llama3.2:3b` default) for optional assistive AI.

- **No Inbound REST API (`DEC-004`):** Streamlit UI invokes internal Python service classes/functions directly in-process.
- **No Prohibited Tech (`BR-005`):** No FastAPI, Django, PostgreSQL, MongoDB, or external paid AI APIs.
- **Graceful AI Decoupling (`BR-016`):** Core ticketing works identically when `AI_ENABLED=false` or Ollama is unreachable.
- **Server-Side Security (`DOM-BR-004`):** Every service method verifies caller identity, active status, role, and ownership — UI hiding is convenience only.

```mermaid
flowchart TB
    USR["User Browser (Localhost)"] --> UI["Presentation Layer (Streamlit UI)"]

    subgraph APP["Python Modular Application (In-Process)"]
        UI --> SCH["Schemas Layer (Pydantic v2 DTOs & Enums)"]
        UI --> SVC["Services Layer (Business Rules, RBAC, Workflows)"]
        SVC --> SCH
        SVC --> REPO["Repositories Layer (Parameterized SQLite3)"]
        SVC --> AIC["AI Integration Layer (Ollama HTTP Client & Prompt Guard)"]
        REPO --> DB["Database / Config Layer (Connection, Migrations, AppConfig)"]
        AIC --> CFG["AppConfig (Env Vars + Pydantic)"]
        SVC --> UTL["Utilities & Exceptions (PBKDF2, UTC Time, Logging)"]
        REPO --> UTL
        AIC --> UTL
    end

    DB --> SQLITE["SQLite File (data/it_support.db)"]
    AIC -. "Outbound Local HTTP only" .-> OLL["Ollama Server (localhost:11434 / llama3.2:3b)"]
```

---

## 2. Application Layers & Dependency Rules

Strict **top-down layering** prevents tangled code and monolithic `app.py` logic (`BR-010`):

| Layer | Responsibility | Allowed Imports / Calls | Forbidden |
| :--- | :--- | :--- | :--- |
| **1. Presentation (`ui/`, `app.py`)** | Login gate, navigation, Streamlit forms/tables, rendering DTOs, session state (`ActorContext`), friendly error/AI banners | `services/`, `schemas/`, `utils/exceptions` | Raw SQL, `sqlite3`, business transitions, Ollama HTTP calls |
| **2. Schemas (`schemas/`)** | Pydantic v2 models, enums (`Role`, `Status`, `Priority`), field bounds, AI output validation schemas | Stdlib, `pydantic` | DB access, RBAC logic, HTTP calls |
| **3. Services (`services/`)** | Business rules, RBAC + ownership checks, status transition matrix, transactions, audit emission, AI prompt data filtering | `repositories/`, `schemas/`, `ai/`, `utils/` | Streamlit (`st.*`), raw SQL strings |
| **4. Repositories (`repositories/`)** | Parameterized SQL (`?`), allow-listed `ORDER BY`, mapping rows ↔ plain dicts/models | `database/`, `utils/exceptions` | Streamlit, RBAC decisions, Ollama calls |
| **5. Database & Config (`database/`, `config/`)** | `AppConfig` env loader (`python-dotenv` + Pydantic), SQLite connection factory (`PRAGMA foreign_keys = ON`), numbered SQL migrations (`schema_migrations`), starter seeding | Stdlib `sqlite3`, `pydantic`, `dotenv` | Business workflows, Streamlit |
| **6. AI Integration (`ai/`)** | Prompt templates, outbound local HTTP (`urllib.request` or `httpx`) to Ollama, JSON parsing, timeout/error mapping, Pydantic validation | `config/`, `schemas/`, `utils/` | DB access, bypassing service RBAC, external APIs |
| **7. Utilities (`utils/`)** | Password hashing (`pbkdf2_hmac` + `compare_digest`), UTC ISO-8601 clock, typed domain exceptions, safe logging | Stdlib only | Streamlit, `repositories/`, `services/` |

---

## 3. Target Project Folder Blueprint *(Not Yet Created — Phase 7)*

```text
IT_Support_Ticket_System/
├── app.py                      # Thin Streamlit entry point (auth gate + page routing only)
├── requirements.txt
├── .env.example                # Safe defaults; never commit .env
├── .gitignore
├── config/
│   └── settings.py             # Pydantic AppConfig loaded from env vars
├── database/
│   ├── connection.py           # sqlite3 connection factory + PRAGMA foreign_keys = ON
│   ├── migrations/             # Numbered idempotent .sql files (001_initial.sql, ...)
│   ├── migrator.py             # Applies migrations & tracks schema_migrations
│   └── seed.py                 # Idempotent starter users & 6 default categories
├── schemas/
│   ├── auth.py                 # LoginRequest, ActorContext
│   ├── user.py                 # UserCreate, UserRoleUpdate, UserPublicDTO
│   ├── ticket.py               # TicketCreate, TicketEdit, TransitionRequest, TicketFilter, TicketDTO
│   ├── category.py             # CategoryCreate, CategoryRename, CategoryDTO
│   ├── comment.py              # CommentCreate, CommentDTO
│   ├── history.py              # AuditEntryDTO
│   ├── dashboard.py            # DashboardSummaryDTO
│   └── ai.py                   # ClassificationSuggestion, PrioritySuggestion, SummaryOutput, ReplyDraft
├── repositories/
│   ├── user_repo.py
│   ├── category_repo.py
│   ├── ticket_repo.py
│   ├── comment_repo.py
│   └── history_repo.py
├── services/
│   ├── auth_service.py
│   ├── user_service.py
│   ├── category_service.py
│   ├── ticket_service.py       # Owns transition matrix & audit coordination
│   ├── comment_service.py
│   ├── history_service.py
│   ├── dashboard_service.py
│   └── ai_service.py           # RBAC + strips internal notes for Employee prompts
├── ai/
│   ├── ollama_client.py        # Local HTTP client, timeout, offline handling
│   └── prompts.py              # Structured JSON prompts for 4 capabilities
├── ui/
│   ├── session.py              # Session state helpers (never stores hashes)
│   ├── components.py           # Shared status/priority badges, AI notice banner
│   └── pages/                  # Login, Dashboard, Tickets, Ticket Detail, Admin
├── utils/
│   ├── security.py             # PBKDF2-HMAC-SHA256 hash/verify helpers
│   ├── exceptions.py           # Typed domain exceptions
│   ├── logging_config.py       # Safe structured logging (redacts secrets)
│   └── time_utils.py           # UTC ISO-8601 timestamp helper
├── tests/                      # pytest unit, integration, DB, Pydantic, RBAC, mocked AI
└── docs/                       # Project documentation
```

---

## 4. Component Responsibilities & FRD Mapping

| Component | Key Responsibility | Primary `FR` Coverage |
| :--- | :--- | :--- |
| `config/settings.py` | Load & validate env vars (`APP_ENV`, `DB_PATH`, `OLLAMA_*`, `AI_ENABLED`, `LOG_LEVEL`, `SEED_DEMO_DATA`) | `FR-037`, `NFR-002` |
| `database/*` | Connection lifecycle, `PRAGMA foreign_keys = ON`, migrations, idempotent seeding | `FR-004`, `FR-018`, `NFR-003`, `NFR-012` |
| `AuthService` + `user_repo` + `security.py` | Login, salted PBKDF2 check, active check, logout session clear | `FR-001`–`FR-004`, `NFR-011` |
| `UserService` + `user_repo` | Admin-only user create/list/role change/activate/deactivate (no hashes returned) | `FR-005`–`FR-008` |
| `CategoryService` + `category_repo` | List active/all categories; Admin add/rename/enable/disable | `FR-018` |
| `TicketService` + `ticket_repo` | Ticket create (`TKT-xxxx`), scoped view/search/filter/sort, edit rules, status transition matrix, classification, priority, assignment | `FR-009`–`FR-017`, `FR-019`–`FR-022` |
| `CommentService` + `comment_repo` | Public comments & IT-only internal notes; immutable; server-side visibility filter | `FR-023`–`FR-026` |
| `HistoryService` + `history_repo` | Append-only audit writes inside transactions; role-filtered history reads | `FR-027`, `FR-028`, `NFR-013` |
| `DashboardService` | Role-scoped ticket counts by 7 statuses & 4 priorities (`FR-030` Reports out of MVP) | `FR-029`, `FR-030` |
| `AIAssistantService` + `ai/*` | RBAC, internal-note stripping, local Ollama HTTP call, Pydantic validation, offline fallback, append-only metadata | `FR-031`–`FR-038` (`DEC-016`, `DEC-017`) |

---

## 5. Data Flow

### Example: Create Ticket & Mutate with Atomic Audit Trail
1. **UI** collects form input and passes `ActorContext` + `TicketCreate` (or transition payload) to `TicketService`.
2. **Pydantic** validates field bounds (`title` 5–150, `description` 10–5,000, `priority` enum, `comment` 1–3,000).
3. **`TicketService`** verifies `actor.is_active`, role permission, ownership (if `Employee`), active category/assignee FK, and approved status transition rule.
4. **Transaction:** Repository executes parameterized `INSERT`/`UPDATE` on `tickets` **and** `INSERT` into `ticket_history` inside **one SQLite transaction** (rollback if either fails).
5. **UI** displays updated DTO (never raw DB rows or stack traces).

```mermaid
flowchart LR
    U["Streamlit Form"] --> P["Pydantic Validate Input"]
    P --> S["Service: Auth + RBAC + Rules"]
    S --> TX["SQLite Transaction"]
    TX --> T["tickets (INSERT/UPDATE)"]
    TX --> H["ticket_history (INSERT audit)"]
    T --> D["Safe DTO to UI"]
    H --> D
```

---

## 6. Authentication & Authorization Flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant Auth as AuthService
    participant Sec as utils/security.py
    participant Repo as UserRepository
    participant Svc as Any Protected Service

    User->>UI: Submit username + password
    UI->>Auth: login(LoginRequest)
    Auth->>Repo: get_by_username(username) [parameterized]
    Repo-->>Auth: user record (or None)
    Auth->>Sec: verify_password(password, salt, hash) [pbkdf2_hmac + compare_digest]
    Sec-->>Auth: True / False
    Auth->>Auth: Check user.is_active == True
    alt Valid & Active
        Auth-->>UI: ActorContext (id, username, role) [no hash/salt]
        UI->>UI: Store ActorContext in st.session_state
    else Invalid or Inactive
        Auth-->>UI: AuthenticationError (generic safe message)
    end

    User->>UI: Trigger protected action
    UI->>Svc: action(ActorContext, payload)
    Svc->>Repo: Re-check active user & role / ticket ownership
    Svc-->>UI: Safe DTO or AuthorizationError

    User->>UI: Logout
    UI->>UI: Clear ActorContext & cached AI state
```

---

## 7. Ticket Lifecycle Architecture

Matches the **7 approved statuses** (`DEC-005`) and **exact approved transition matrix** (`FR-013`–`FR-016`). **`IT Support Agent` cannot execute `Open → Closed` or `Closed → Open`.**

```mermaid
stateDiagram-v2
    [*] --> Open: Create Ticket (TKT-xxxx)
    Open --> In_Progress: Agent / Admin
    Open --> Pending: Agent / Admin (public comment req.)
    Open --> Closed: Employee (own) / Admin [NOT Agent]

    In_Progress --> Pending: Agent / Admin
    In_Progress --> Open: Agent / Admin (return to queue)
    In_Progress --> Resolved: Agent / Admin (resolution_note req.)

    Pending --> In_Progress: Employee (own*) / Agent / Admin
    Pending --> Resolved: Agent / Admin (resolution_note req.)
    Pending --> Closed: Employee (own) / Agent / Admin

    Resolved --> Closed: Employee (own) / Agent / Admin
    Resolved --> Open: Employee (own) / Agent / Admin (comment req.)

    Closed --> Open: Admin ONLY
```

*State diagram notes: `In_Progress` = `In Progress`. `Assigned` and `Reopened` are approved statuses in the 7-status enum, but their transition rules are `Pending Business Clarification` (`PBC-013`) and are not yet authorized. Trigger behavior for `Pending → In Progress` remains tracked under `PBC-007`; `Closed → Open` timestamp reset under `PBC-008`.*

---

## 8. AI Integration Architecture (Local Ollama + `llama3.2:3b`)

All 4 AI operations flow through **`AIAssistantService`**, ensuring **zero bypass** of RBAC, internal-note privacy, Pydantic validation, or offline resilience:

```mermaid
flowchart LR
    REQ["UI AI Request"] --> FLAG["Check AI_ENABLED"]
    FLAG -- "false" --> OFF["Non-Blocking Warning (Core App Continues)"]
    FLAG -- "true" --> RBAC["Service RBAC Check (Block Employee on Reply Suggestion)"]
    RBAC --> DATA["Fetch Permitted Context Only (Strip is_internal for Employee)"]
    DATA --> PRM["Build Structured JSON Prompt (ai/prompts.py)"]
    PRM --> HTTP["Local HTTP POST to OLLAMA_BASE_URL (timeout=OLLAMA_TIMEOUT_SECONDS)"]
    HTTP -- "Refused / Timeout / HTTP Err" --> OFF
    HTTP -- "Raw Text" --> VAL["Parse JSON + Strict Pydantic v2 Validation"]
    VAL -- "Invalid JSON / Bad Enum / Inactive Category" --> REJ["Discard Output & Show Safe Error"]
    VAL -- "Valid DTO" --> UIO["Display Marked AI-Generated (Human Must Approve)"]
    UIO -. "Explicit User Submit Only" .-> STD["Standard Ticket / Comment Service"]
```

- **Strict Human-in-the-Loop (`DOM-BR-009`):** `AIAssistantService` has **zero write access** to `tickets` or `comments`. Applying a suggestion always goes through normal validated `TicketService` / `CommentService` calls initiated by a user click.
- **Internal Note Isolation (`DOM-BR-011`):** For `Employee` summarization requests (`FR-033`), `CommentService.list_comments()` filters `is_internal = False` *before* prompt assembly.
- **Mockability (`RULE-008`):** `OllamaClient` is injected into `AIAssistantService` so `pytest` swaps in a fake/mock client without calling a live Ollama server.

---

## 9. Error Handling & Logging Architecture

| Layer Exception (`utils/exceptions.py`) | Raised By | UI Handling | Log Level |
| :--- | :--- | :--- | :--- |
| `ValidationError` (Pydantic / domain) | Schemas / Services | Inline field-specific message | `DEBUG` / `INFO` |
| `AuthenticationError` | `AuthService` | Generic safe login error | `WARNING` (no password) |
| `AuthorizationError` | Services | Clear "not permitted" banner | `WARNING` |
| `NotFoundError` | Services | Safe "record not found" message | `INFO` |
| `BusinessRuleError` / `ConflictError` | Services (transitions, duplicates) | Clear rule message | `INFO` |
| `DatabaseError` | Repositories (rolled back) | Generic save failure message | `ERROR` (no secrets) |
| `AIUnavailableError` | `OllamaClient` | Non-blocking warning; core app unaffected | `WARNING` |
| `AIValidationError` | `AIAssistantService` | Safe "could not validate AI output" warning | `WARNING` |

---

## 10. Security Architecture & Configuration

- **Password Storage:** `hashlib.pbkdf2_hmac("sha256", ...)` with `600,000` default iterations (configurable via `PBKDF2_ITERATIONS` for tests) and a unique per-user cryptographically random salt, verified via `hmac.compare_digest` (`DEC-011`).
- **Password & Username Policy (`DEC-011`):** Passwords 15–128 chars (no composition rules); usernames 3–32 chars (`^[A-Za-z0-9._-]+$` starting with letter/digit), trimmed and case-insensitive; repeated failed logins throttled/locked out (`LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCKOUT_SECONDS`).
- **SQL Injection Defense:** 100% parameterized SQL (`?` placeholders) + strict allow-list for dynamic `ORDER BY` fields.
- **Referential Integrity:** `PRAGMA foreign_keys = ON` executed on every SQLite connection; deactivate users/categories rather than deleting historical records.
- **Session & Secret Hygiene:** `.env` gitignored; `.env.example` contains safe non-secret defaults only; UI never displays raw tracebacks, SQL text, password hashes, or salts.
- **Configuration (`config/settings.py`):** Validated Pydantic model loaded from env vars (`APP_ENV`, `DB_PATH`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` default `llama3.2:3b`, `OLLAMA_TIMEOUT_SECONDS`, `AI_ENABLED`, `LOG_LEVEL`, `SEED_DEMO_DATA`).
- **Resolved & Deferred Architecture Notes:** `ai_suggestions` metadata table approved via `DEC-017` (`003_ai_suggestions.sql`); `Python 3.12.9` `.venv` verified in Phase 7 (`PBC-012`); `PBC-013` (`Assigned`/`Reopened` transitions) kept deferred (`DEC-018`).
