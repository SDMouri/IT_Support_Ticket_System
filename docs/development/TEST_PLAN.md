# Test Plan — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-TST-001` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 6: Development Planning *(14-Phase Roadmap)* |
| **Test Framework** | `pytest` (running on **Python 3.12.9** `.venv`) |
| **Authoritative Inputs** | [`FRD.md`](../requirements/FRD.md), [`USE_CASES.md`](../requirements/USE_CASES.md), [`DATABASE_DESIGN.md`](../database/DATABASE_DESIGN.md), [`TESTING Rules`](../../.agents/rules/testing.md) |
| **Date** | `2026-12-23` |

---

## 1. Testing Principles & Rules

- **Honest Reporting (`BR-018`, `RULE-009`):** Never claim a test passed unless it was actually executed and observed passing in the session.
- **No Live Ollama Dependency (`RULE-008`):** Automated AI tests **must mock** `OllamaClient` / HTTP responses so tests run deterministically offline.
- **Isolated SQLite DBs:** Every DB, repository, and service test uses an isolated temporary SQLite file (`tmp_path`) or `:memory:` DB with `PRAGMA foreign_keys = ON;`.
- **No Unapproved Scope:** Do not write tests for unapproved transitions (`PBC-013`) or out-of-scope CSV/PDF exports (`FR-030`) other than asserting they are disallowed/absent.

---

## 2. Test Categories & Scope

| Category | Test File(s) | Focus | Key `FR` / `EXC` / `BAC` |
| :--- | :--- | :--- | :--- |
| **1. Unit & Pydantic Validation** | `tests/test_schemas.py`, `tests/test_config.py`, `tests/test_security.py` | Field bounds (`title` 5–150, `description` 10–5,000, `comment` 1–3,000), 3 roles, 7 statuses, 4 priorities, env var config (`llama3.2:3b` default), PBKDF2 hash/verify & constant-time check | `FR-001`, `FR-009`, `FR-019`, `FR-023`, `FR-035`, `FR-037`, `NFR-004`, `NFR-011` |
| **2. Database & Migrations** | `tests/test_database.py` | Idempotent `001_initial_schema.sql`, `schema_migrations`, `PRAGMA foreign_keys = ON`, `CHECK` constraints, `ON DELETE RESTRICT`, 6 default category seeds, 3 starter user seeds, transaction rollback on error | `FR-004`, `FR-018`, `EXC-009`, `EXC-012`, `NFR-003`, `NFR-012` |
| **3. Authentication & User Mgmt** | `tests/test_auth_and_users.py` | Login success/failure, deactivated account blocked (`EXC-001`), logout clears state, Admin create/list/role update/deactivate without exposing hashes | `FR-001`–`FR-008`, `UC-001`–`UC-003`, `BAC-005`, `BAC-008` |
| **4. Security & RBAC Permissions** | `tests/test_permissions_rbac.py` | Server-side enforcement: `Employee` blocked from other employees' tickets (`EXC-002`), internal notes (`EXC-003`), AI reply suggestion (`EXC-003`), category/priority updates, assignment, and user/category admin; `IT Support Agent` blocked from `Open → Closed`, `Closed → Open` (`EXC-005`), title/desc edits, and user/category admin | `FR-003`, `FR-010`–`FR-017`, `FR-020`–`FR-025`, `FR-034`, `BAC-002` |
| **5. Ticket Workflow, Comments & Audit** | `tests/test_tickets_workflow.py`, `tests/test_comments_history.py` | Ticket creation (`TKT-xxxx`), search/filter/sort, **all 12 approved transitions**, disallow invalid jumps (`EXC-006`) & unapproved `Assigned`/`Reopened` transitions (`PBC-013`), `resolution_note` required (`EXC-004`), required comments (`E5`), comment immutability, append-only `ticket_history` | `FR-009`–`FR-028`, `UC-004`–`UC-015`, `BAC-001`, `BAC-003`, `BAC-004` |
| **6. Mocked AI Integration & Offline Fallback** | `tests/test_ai_assistant.py` | Mocked classification, priority recommendation, summary, reply draft; Pydantic rejection of malformed JSON/bad enums/disabled category (`EXC-011`); `Employee` summary prompt **contains zero internal note text** (`DOM-BR-011`); human-in-the-loop (no auto-writes); `AI_ENABLED=false` & Ollama timeout/connection refused (`EXC-010`) keep core ticket flows working | `FR-031`–`FR-036`, `UC-018`–`UC-020`, `BAC-006`, `BAC-007`, `BAC-008` |
| **7. Dashboard & Scope Boundary** | `tests/test_dashboard.py` | Role-scoped counts (`Employee` own vs. Agent/Admin all) across all 7 statuses and 4 priorities; empty DB returns `0`s; no CSV/PDF export methods | `FR-029`, `FR-030`, `UC-016`, `UC-017` |
| **8. Integration & Regression** | `tests/test_integration_flows.py` | End-to-end service flows (Employee creates → Agent assigns/comments/resolves → Employee reopens/closes; Admin reopens closed ticket & manages categories/users) | `BAC-001`–`BAC-008` |

---

## 3. Entry & Exit Criteria for Phase 13 (QA)

- **Entry Criteria:** Phases 7–12 implementation tasks (`TASK-001`–`TASK-025`) completed with unit tests written per the 8-step cycle.
- **Exit Criteria:**
  1. `pytest` executes cleanly in `.venv` (`Python 3.12.9`) with **0 failures** and **0 unverified claims**.
  2. All `FR-001`–`FR-037` (and `FR-030` scope boundary) mapped in `docs/testing/TRACEABILITY_MATRIX.md`.
  3. All `EXC-001`–`EXC-012` negative/security scenarios verified by automated tests.
