# Development Plan — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-DEV-001` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 6: Development Planning *(14-Phase Roadmap)* |
| **Authoritative Inputs** | [`BUSINESS_REQUIREMENTS.md`](../requirements/BUSINESS_REQUIREMENTS.md), [`FRD.md`](../requirements/FRD.md), [`USE_CASES.md`](../requirements/USE_CASES.md), [`SYSTEM_ARCHITECTURE.md`](../architecture/SYSTEM_ARCHITECTURE.md), [`API_ENDPOINTS.md`](../api/API_ENDPOINTS.md), [`DATABASE_DESIGN.md`](../database/DATABASE_DESIGN.md), [`DECISIONS.md`](../project/DECISIONS.md) |
| **Preferred Python Runtime** | **Python 3.12.9** (`C:\Users\sivad\AppData\Local\Programs\Python\Python312\python.exe`) |
| **Date** | `2026-12-23` |

---

## 1. Execution Principles & Guardrails

- **Sequential Phases (`DEC-010`):** Execute strictly one phase at a time (Phases 7 → 14), pausing for owner approval after each phase.
- **8-Step Feature Cycle (`BRD.md` Sec. 11):** For every module/task: `1. Read FRD` → `2. Read UC` → `3. Check Architecture` → `4. Check DB Design` → `5. Implement` → `6. Write Tests` → `7. Run Tests` → `8. Update Docs & Tracker`.
- **Approved Scope & Values:**
  - **Roles (3):** `Employee`, `IT Support Agent`, `Admin` (covers IT Managers / System Administrators).
  - **Statuses (7):** `Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened`.
  - **Transitions (12):** Strictly the 12 approved transitions (`Open → In Progress`, `Open → Pending`, `Open → Closed` [Employee own / Admin; **NOT Agent**], `In Progress → Pending`, `In Progress → Resolved`, `In Progress → Open`, `Pending → In Progress`, `Pending → Resolved`, `Pending → Closed`, `Resolved → Closed`, `Resolved → Open`, `Closed → Open` [Admin only]).
  - **Categories (6):** `Hardware`, `Software`, `Network`, `Access Management`, `Email`, `Other`.
  - **Priorities (4):** `Low`, `Medium`, `High`, `Critical`.
  - **Ollama Default Model:** `llama3.2:3b` (assistive/human-approved only; offline resilient).
  - **Out of MVP Scope:** CSV/PDF exports (`FR-030`, `DEC-006`), inbound REST API (`DEC-004`), file attachments, external notifications, SSO.

---

## 2. Phase-by-Phase Task Breakdown (Phases 7–14)

### Phase 7 — Environment Setup
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-001`** | Create Python `3.12.9` virtual environment (`.venv`), `requirements.txt` (Streamlit, Pydantic v2, `python-dotenv`, `pytest`, `httpx`), `.env.example`, `.gitignore` | `.venv/`, `requirements.txt`, `.env.example`, `.gitignore` | `BR-004`–`BR-007`, `DEC-008`, `PBC-012` |
| **`TASK-002`** | Verify package imports & Streamlit/Pydantic compatibility in `.venv` | — *(CLI verification)* | `DEC-008`, `PBC-012` |
| **`TASK-003`** | Create initial `README.md` with setup & run instructions | `README.md` | `FR-004`, `BR-023` |

### Phase 8 — Core Application Foundation
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-004`** | Implement Pydantic v2 `AppConfig` reading env vars (`OLLAMA_MODEL=llama3.2:3b` default, etc.) + safe structured logging | `config/settings.py`, `utils/logging_config.py` | `FR-037`, `NFR-002` |
| **`TASK-005`** | Implement typed domain exceptions, UTC ISO-8601 time helper, and PBKDF2-HMAC-SHA256 hash/verify helpers | `utils/exceptions.py`, `utils/time_utils.py`, `utils/security.py` | `FR-001`, `NFR-011`, Sec. 11 |
| **`TASK-006`** | Implement SQLite connection factory (`PRAGMA foreign_keys = ON;`), numbered SQL migration runner, and `001_initial_schema.sql` | `database/connection.py`, `database/migrator.py`, `database/migrations/001_initial_schema.sql` | `NFR-003`, `NFR-012`, all 6 tables + 6 indexes |
| **`TASK-007`** | Implement idempotent seeding for 6 default categories and 3 starter accounts (1 per role) | `database/seed.py` | `FR-004`, `FR-018`, `categories`, `users` |
| **`TASK-008`** | Implement core Pydantic v2 schemas & enums (`Role`, `Priority`, `Status` [7 values], auth, user, category, ticket, comment, history, dashboard, AI DTOs) | `schemas/*.py` | `FR-001`–`FR-037`, `NFR-004` |
| **`TASK-009`** | Create thin `app.py` entry point (bootstrap DB/migrations + auth gate shell; zero business/SQL logic) | `app.py`, `ui/session.py` | `NFR-001`, `FR-003` |

### Phase 9 — Authentication & User Management
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-010`** | Implement `UserRepository` (parameterized SQL; safe projections) | `repositories/user_repo.py` | `FR-001`–`FR-008`, `users` |
| **`TASK-011`** | Implement `AuthService` (`login`, `logout`, `verify_active_actor`, `seed_starter_accounts`) | `services/auth_service.py` | `FR-001`–`FR-004`, `UC-001`, `UC-002` |
| **`TASK-012`** | Implement `UserService` (Admin-only create/list/role update/activate/deactivate; never expose hashes) | `services/user_service.py` | `FR-005`–`FR-008`, `UC-003` |
| **`TASK-013`** | Build Streamlit Login & Admin User Management pages | `ui/pages/login.py`, `ui/pages/admin_users.py` | `FR-001`–`FR-008`, `UC-001`–`UC-003` |

### Phase 10 — Ticket Management, Comments & History
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-014`** | Implement `CategoryRepository` & `CategoryService` (list, Admin add/rename/enable/disable) | `repositories/category_repo.py`, `services/category_service.py` | `FR-018`, `UC-010`, `categories` |
| **`TASK-015`** | Implement `HistoryRepository` & `HistoryService` (atomic append-only writes; role-filtered reads) | `repositories/history_repo.py`, `services/history_service.py` | `FR-027`, `FR-028`, `UC-015`, `ticket_history` |
| **`TASK-016`** | Implement `TicketRepository` (create `TKT-xxxx` in transaction, get, parameterized search/filter/allow-listed sort, update) | `repositories/ticket_repo.py` | `FR-009`–`FR-017`, `FR-019`–`FR-022`, `tickets` |
| **`TASK-017`** | Implement `TicketService` (RBAC, ownership, edit rules, **12 approved transitions only**, classification, priority, assignment) | `services/ticket_service.py` | `FR-009`–`FR-017`, `FR-019`–`FR-022`, `UC-004`–`UC-009`, `UC-011`, `UC-012` |
| **`TASK-018`** | Implement `CommentRepository` & `CommentService` (public vs. internal notes, immutable, server-side `Employee` filter) | `repositories/comment_repo.py`, `services/comment_service.py` | `FR-023`–`FR-026`, `UC-013`, `UC-014`, `comments` |
| **`TASK-019`** | Build Streamlit Ticket Create, List/Search/Filter, Ticket Detail (Comments, History, Transitions), and Admin Categories UI | `ui/components.py`, `ui/pages/tickets.py`, `ui/pages/ticket_detail.py`, `ui/pages/admin_categories.py` | `FR-009`–`FR-028`, `UC-004`–`UC-015` |

### Phase 11 — Local AI Assistant (`Ollama` + `llama3.2:3b`)
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-020`** | Implement `OllamaClient` (local HTTP `POST /api/chat`, `GET /api/tags`, timeout, `AI_ENABLED` flag, offline error mapping) | `ai/ollama_client.py` | `FR-036`, `FR-037`, `NFR-005`, `NFR-006` |
| **`TASK-021`** | Implement structured JSON prompt templates for all 4 AI capabilities | `ai/prompts.py` | `FR-031`–`FR-034`, `UC-018`–`UC-020` |
| **`TASK-022`** | Implement `AIAssistantService` (RBAC, strip `is_internal=True` for `Employee`, Pydantic validation, human-in-the-loop only) | `services/ai_service.py` | `FR-031`–`FR-036`, `NFR-004`, `NFR-007` |
| **`TASK-023`** | Integrate AI suggestion panels into Ticket Create & Ticket Detail UI (clearly labeled AI-generated; explicit accept/apply only; non-blocking warning offline) | `ui/pages/tickets.py`, `ui/pages/ticket_detail.py` | `FR-031`–`FR-036`, `UC-018`–`UC-020` |

### Phase 12 — Dashboard (and Reports Scope Boundary)
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-024`** | Implement `DashboardService` (role-scoped SQL aggregations across all 7 statuses & 4 priorities; zero CSV/PDF export) | `services/dashboard_service.py` | `FR-029`, `FR-030`, `UC-016`, `UC-017`, `tickets` |
| **`TASK-025`** | Build Streamlit Dashboard page | `ui/pages/dashboard.py` | `FR-029`, `UC-016` |

### Phase 13 — Testing & Quality Assurance
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-026`** | Implement full `pytest` suite (unit, integration, DB/migrations, Pydantic, RBAC/security, mocked AI, dashboard, regression) | `tests/*.py` | `FR-001`–`FR-037`, `EXC-001`–`EXC-012`, `BAC-001`–`BAC-008` |
| **`TASK-027`** | Execute `pytest`, fix any defects, re-run, and generate `docs/testing/TRACEABILITY_MATRIX.md` & `TEST_CASES.md` | `docs/testing/*` | `BR-017`, `BR-018` |

### Phase 14 — Final Documentation & Delivery
| Task ID | Task | Target Files | `FR` / `UC` / DB Mapping |
| :--- | :--- | :--- | :--- |
| **`TASK-028`** | Complete final `README.md`, user/admin/Ollama/troubleshooting guides, `CHANGELOG.md`, and final structure audit (no secrets published) | `README.md`, `docs/project/CHANGELOG.md`, `docs/*` | `BR-008`, `BR-023` |

---

## 3. Unresolved `PBC` Items Gating Specific Tasks

| `PBC` ID | Gated Tasks | Current Safe Default / Action Required |
| :--- | :--- | :--- |
| **`PBC-002`** | `TASK-006`, `TASK-008`, `TASK-012`, `TASK-014` | Confirm `username` length/charset, optional profile fields, `resolution_note` max length, and `categories.name` collation before Phase 8. |
| **`PBC-003`** | `TASK-007`, `TASK-011`, `TASK-012` | Confirm starter usernames/env var names, password policy, and PBKDF2 iteration count before Phase 8/9. |
| **`PBC-007`** | `TASK-017`, `TASK-018` | Confirm whether `Pending → In Progress` is auto-on-reply or explicit click before Phase 10. |
| **`PBC-008`** | `TASK-017` | Confirm whether `Closed → Open` clears `resolved_at` alongside `closed_at` before Phase 10. |
| **`PBC-011`** | `TASK-006`, `TASK-022` | Confirm whether to add `002_ai_suggestions.sql` (`FR-038`) or keep AI suggestions transient before Phase 8/11. |
| **`PBC-013`** | `TASK-017` | **Do not invent or implement transitions for `Assigned` or `Reopened`** unless explicitly approved via `DECISIONS.md`. |
