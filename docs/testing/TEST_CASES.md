# Automated Test Cases Catalog — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-TST-002` |
| **Version** | `1.0` |
| **Project Phase** | Phase 13: Testing & Quality Assurance (`TASK-027`) |
| **Test Framework** | `pytest` (`Python 3.12.9` `.venv`) |
| **Date** | `2026-12-23` |

---

## Test Suite Inventory

| Test File | Focus Area | Key Scenarios Covered |
| :--- | :--- | :--- |
| [`tests/test_config.py`](../../tests/test_config.py) | Configuration (`FR-037`) | Default env values (`llama3.2:3b`), env overrides, invalid URL/timeout/blank/boolean rejection |
| [`tests/test_security_and_utils.py`](../../tests/test_security_and_utils.py) | Security & Utilities (`NFR-011`, `FR-002`) | Unique salted PBKDF2 hashing/verification, empty password rejection, UTC ISO-8601 format, logging, exceptions, session clearing |
| [`tests/test_schemas.py`](../../tests/test_schemas.py) | Pydantic v2 Schemas (`NFR-004`) | 3 roles, 4 priorities, 7 statuses, ticket/comment/filter validation, no password hashes in `UserPublicDTO`, AI output schemas |
| [`tests/test_database.py`](../../tests/test_database.py) | SQLite & Migrations (`NFR-003`, `NFR-012`) | `PRAGMA foreign_keys = ON`, idempotent `001`–`003` migrations (8 tables, 7 indexes), idempotent seeding, `CHECK` constraints, `ON DELETE RESTRICT`, transaction rollback |
| [`tests/test_auth_and_users.py`](../../tests/test_auth_and_users.py) | Auth & User Management (`FR-001`–`FR-008`) | Username 3–32 regex/case-insensitivity, 15–128 char password policy, configurable PBKDF2, explicit seeding, 5-attempt / 300s lockout & expiry, inactive login block, Admin RBAC, last-Admin protection, Ollama-offline independence |
| [`tests/test_categories_and_history.py`](../../tests/test_categories_and_history.py) | Categories & Audit (`FR-018`, `FR-027`, `FR-028`) | 2–50 char category bounds, case-insensitive uniqueness, disabled category blocks new tickets while preserving history (`EXC-008`), chronological audit & Employee isolation |
| [`tests/test_tickets_workflow.py`](../../tests/test_tickets_workflow.py) | Ticket Lifecycle (`FR-009`–`FR-017`, `FR-019`–`FR-022`) | Create (`TKT-xxxx`), 20-item `limit`/`offset` pagination, `updated_at DESC` sort, edit rules, assignment rules, strictly 12 approved transitions, `Assigned`/`Reopened` deferred (`PBC-013`), `Closed → Open` clears `closed_at` & `resolved_at` (`DEC-015`) |
| [`tests/test_comments.py`](../../tests/test_comments.py) | Comments (`FR-023`–`FR-026`) | Public vs. internal notes, server-side `Employee` isolation, chronological `created_at ASC`, explicit `Pending → In Progress` (`DEC-014`) |
| [`tests/test_ai_assistant.py`](../../tests/test_ai_assistant.py) | Local AI Assistant (`FR-031`–`FR-038`) | Mocked classification/priority/summary/reply draft, invalid/disabled/oversized rejection, `Employee` prompt privacy, `suggest_response` RBAC, offline fallback, `DEC-017` append-only `ai_suggestions` metadata |
| [`tests/test_dashboard.py`](../../tests/test_dashboard.py) | Dashboard (`FR-029`, `FR-030`) | Empty DB zero counts, `Employee` own vs. `Agent`/`Admin` all counts, live updates, unauthenticated/inactive rejection, zero CSV/PDF exports |
| [`tests/test_permissions_rbac.py`](../../tests/test_permissions_rbac.py) | Security & RBAC (`FR-003`, `RULE-004`) | Server-side Employee restrictions (`list_assignable_users`, triage, cross-ticket), SQL injection resistance in keyword search & login |
| [`tests/test_integration_flows.py`](../../tests/test_integration_flows.py) | End-to-End Regression (`BAC-001`–`BAC-008`) | Multi-actor full lifecycle across Users, Auth, Tickets, Comments, History, Mocked AI, Metadata, and Dashboard |
