# Changelog — Employee IT Support Ticket Management System

All notable project milestones and approved decisions are recorded chronologically below.

## `[2.0.0]` — `2026-12-24`
### React + FastAPI Migration
- Added FastAPI API adapters in `api/` without duplicating or bypassing existing business services.
- Added JWT bearer authentication using existing actor and role records.
- Added React + TypeScript + Vite in `frontend/` with login, role-aware navigation, dashboards, ticket views, and charts.
- Preserved all existing SQLite records and migrations; backed up the database before migration work.
- Added migration-specific pytest coverage and Vitest coverage.
- Added React and API run instructions and migration audit documentation.
- Verified `67` backend tests and `1` React test, plus production frontend build and live server smoke checks.

## `[1.0.0]` — `2026-12-23`
### Phases 1–6 — Requirements, Architecture, Database & Planning
- Completed BRD analysis ([`BRD_ANALYSIS.md`](../analysis/BRD_ANALYSIS.md)), approved MVP domain baseline ([`BUSINESS_REQUIREMENTS.md`](../requirements/BUSINESS_REQUIREMENTS.md)), FRD (`FR-001`–`FR-038`), Use Cases (`UC-001`–`UC-020`), System Architecture & internal Service/Ollama contracts, SQLite Database Design (`001_initial_schema.sql`), and Development/Test Plans (`TASK-001`–`TASK-028`).
- Configured `AGENTS.md`, 7 modular `.agents/rules/*.md` files, and 4 `.agents/skills/*/SKILL.md` workflows.

### Phases 7–8 — Environment & Core Foundation (`TASK-001`–`TASK-009`)
- Set up `Python 3.12.9` `.venv`, `requirements.txt`, `.env.example`, `.gitignore`, and `pyproject.toml`.
- Implemented `AppConfig` (`python-dotenv` + Pydantic v2), logging, PBKDF2-HMAC-SHA256 utilities, typed exceptions, SQLite connection factory (`PRAGMA foreign_keys = ON;`), numbered SQL migration runner, idempotent category/user seeding, Pydantic v2 schemas, and thin `app.py` shell.

### Phase 9 — Authentication & User Management (`TASK-010`–`TASK-013`, `DEC-011`)
- Added `002_login_lockout.sql`, `UserRepository`, `AuthService`, `UserService`, `database/seed_cli.py`, `ui/pages/login.py`, and `ui/pages/admin_users.py`.
- Implemented case-insensitive 3–32 char usernames, 15–128 char password policy, 5-attempt / 300s lockout, explicit-only env/CLI seeding, Admin-only user management, and last-active-Admin protection.

### Phase 10 — Ticket Management (`TASK-014`–`TASK-019`, `DEC-012`–`DEC-015`)
- Implemented `Category`, `History`, `Ticket`, and `Comment` repositories/services plus Streamlit Ticket List, Ticket Detail, and Admin Category pages.
- Enforced strictly the 12 approved status transitions, 20-item `limit`/`offset` pagination, `updated_at DESC` default sort, chronological comments/history, server-side internal-note isolation, and `Closed → Open` timestamp resets.

### Phase 11 — Local AI Assistant (`TASK-020`–`TASK-023`, `DEC-016`–`DEC-018`)
- Added `003_ai_suggestions.sql`, `OllamaClient` (`llama3.2:3b` default), `ai/prompts.py`, `AISuggestionRepository`, `AIAssistantService`, and human-approved UI AI panels.
- Enforced prompt privacy (`Employee` summaries strip internal notes; `Employee` blocked from `suggest_response`), Pydantic output validation, offline graceful degradation, and append-only AI metadata audit records.

### Phase 12 — Summary Dashboard (`TASK-024`–`TASK-025`)
- Added `TicketRepository.get_dashboard_counts()`, `DashboardService.get_summary_counts()`, and `ui/pages/dashboard.py` with SQLite `GROUP BY` aggregations scoped by role (no CSV/PDF exports).

### Phases 13–14 — QA, Traceability & Final Delivery (`TASK-026`–`TASK-028`)
- Fixed `ui/pages/ticket_detail.py` direct `UserRepository` call via `TicketService.list_assignable_users()`.
- Added `tests/test_permissions_rbac.py` and `tests/test_integration_flows.py`, plus `docs/testing/TEST_CASES.md` and `docs/testing/TRACEABILITY_MATRIX.md`.
- Finalized `README.md`, `CHANGELOG.md`, `PROJECT_STATUS.md`, and `IMPLEMENTATION_TRACKER.md` (`65/65` pytest checks passing).
