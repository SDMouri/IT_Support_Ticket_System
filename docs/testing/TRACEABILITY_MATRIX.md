# Requirements Traceability Matrix — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-TST-003` |
| **Version** | `1.0` |
| **Project Phase** | Phase 13: Testing & Quality Assurance (`TASK-027`) |
| **Date** | `2026-12-23` |

---

## 1. Functional Requirements (`FR-001`–`FR-038`) Traceability

| `FR` ID | Module | Use Case(s) | Implementation Module(s) | Verified By Test File(s) |
| :--- | :--- | :--- | :--- | :--- |
| `FR-001` | Authentication | `UC-001` | `services/auth_service.py`, `repositories/user_repo.py`, `utils/security.py` | `test_auth_and_users.py`, `test_permissions_rbac.py` |
| `FR-002` | Authentication | `UC-002` | `services/auth_service.py`, `ui/session.py` | `test_auth_and_users.py`, `test_security_and_utils.py` |
| `FR-003` | Authentication | All | `services/auth_service.py` (`verify_active_actor`, `require_roles`) | `test_auth_and_users.py`, `test_permissions_rbac.py` |
| `FR-004` | Authentication | `UC-001` | `services/auth_service.py`, `database/seed.py`, `database/seed_cli.py` | `test_auth_and_users.py`, `test_database.py` |
| `FR-005`–`FR-008` | User Management | `UC-003` | `services/user_service.py`, `repositories/user_repo.py`, `ui/pages/admin_users.py` | `test_auth_and_users.py`, `test_integration_flows.py` |
| `FR-009` | Ticket Management | `UC-004` | `services/ticket_service.py`, `repositories/ticket_repo.py`, `ui/pages/tickets.py` | `test_tickets_workflow.py`, `test_integration_flows.py` |
| `FR-010` | Ticket Management | `UC-006` | `services/ticket_service.py`, `repositories/ticket_repo.py`, `ui/pages/ticket_detail.py` | `test_tickets_workflow.py`, `test_permissions_rbac.py` |
| `FR-011` | Ticket Management | `UC-005` | `services/ticket_service.py`, `repositories/ticket_repo.py`, `ui/pages/tickets.py` | `test_tickets_workflow.py`, `test_permissions_rbac.py` |
| `FR-012` | Ticket Management | `UC-007` | `services/ticket_service.py`, `schemas/ticket.py` | `test_tickets_workflow.py`, `test_schemas.py` |
| `FR-013`–`FR-016` | Ticket Management | `UC-008` | `services/ticket_service.py` (`_APPROVED_TRANSITIONS`), `repositories/ticket_repo.py` | `test_tickets_workflow.py`, `test_integration_flows.py` |
| `FR-017` | Classification | `UC-009` | `services/ticket_service.py` (`update_category`) | `test_permissions_rbac.py` |
| `FR-018` | Classification | `UC-010` | `services/category_service.py`, `repositories/category_repo.py`, `ui/pages/admin_categories.py` | `test_categories_and_history.py`, `test_database.py` |
| `FR-019`–`FR-020` | Priority Mgmt | `UC-004`, `UC-011` | `schemas/ticket.py`, `services/ticket_service.py` (`update_priority`) | `test_schemas.py`, `test_categories_and_history.py`, `test_permissions_rbac.py` |
| `FR-021`–`FR-022` | Assignment | `UC-012` | `services/ticket_service.py` (`list_assignable_users`, `self_assign_ticket`, `assign_ticket`) | `test_tickets_workflow.py`, `test_permissions_rbac.py` |
| `FR-023`–`FR-026` | Comments | `UC-013`, `UC-014` | `services/comment_service.py`, `repositories/comment_repo.py` | `test_comments.py`, `test_integration_flows.py` |
| `FR-027`–`FR-028` | Activity History | `UC-015` | `services/history_service.py`, `repositories/history_repo.py`, `repositories/ticket_repo.py` | `test_categories_and_history.py`, `test_integration_flows.py` |
| `FR-029` | Dashboard | `UC-016` | `services/dashboard_service.py`, `repositories/ticket_repo.py`, `ui/pages/dashboard.py` | `test_dashboard.py`, `test_integration_flows.py` |
| `FR-030` | Reports Boundary | `UC-017` | Out of MVP Scope (`DEC-006`; no CSV/PDF export) | `test_dashboard.py` |
| `FR-031`–`FR-036` | AI Assistant | `UC-018`–`UC-020` | `services/ai_service.py`, `ai/ollama_client.py`, `ai/prompts.py`, `schemas/ai.py` | `test_ai_assistant.py`, `test_integration_flows.py` |
| `FR-037` | Configuration | — | `config/settings.py`, `.env.example` | `test_config.py` |
| `FR-038` | AI Metadata | `UC-018`–`UC-020` | `repositories/ai_suggestion_repo.py`, `database/migrations/003_ai_suggestions.sql` | `test_ai_assistant.py`, `test_database.py` |

---

## 2. Exception Scenarios (`EXC-001`–`EXC-012`) Coverage

| `EXC` ID | Scenario | Verified By |
| :--- | :--- | :--- |
| `EXC-001` | Deactivated user login rejected | `test_auth_and_users.py` |
| `EXC-002` | Employee cross-ticket access denied | `test_tickets_workflow.py`, `test_comments.py`, `test_permissions_rbac.py`, `test_ai_assistant.py` |
| `EXC-003` | Employee internal note / AI reply draft denied | `test_comments.py`, `test_ai_assistant.py` |
| `EXC-004` | Resolve without `resolution_note` denied | `test_tickets_workflow.py` |
| `EXC-005` | Non-Admin `Closed → Open` denied | `test_tickets_workflow.py` |
| `EXC-006` | Invalid status jump denied | `test_tickets_workflow.py` |
| `EXC-007` | Assign ticket to `Employee` / inactive user denied | `test_tickets_workflow.py`, `test_permissions_rbac.py` |
| `EXC-008` | Disabled category blocked on new ticket; history intact | `test_categories_and_history.py` |
| `EXC-009` | Duplicate username / category rejected | `test_auth_and_users.py`, `test_categories_and_history.py` |
| `EXC-010` | Ollama offline / disabled graceful fallback | `test_ai_assistant.py` |
| `EXC-011` | Malformed / invalid AI JSON rejected | `test_ai_assistant.py` |
| `EXC-012` | SQLite transaction rollback on failure | `test_database.py` |
