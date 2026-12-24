# Service Interfaces & Outbound Ollama Contracts (`API_ENDPOINTS.md`)

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-API-001` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 4: System Architecture Design *(14-Phase Roadmap)* |
| **Authoritative Inputs** | [`DECISIONS.md`](../project/DECISIONS.md) (`DEC-004`), [`FRD.md`](../requirements/FRD.md), [`USE_CASES.md`](../requirements/USE_CASES.md), [`SYSTEM_ARCHITECTURE.md`](../architecture/SYSTEM_ARCHITECTURE.md) |
| **Date** | `2026-12-23` |

> [!IMPORTANT]
> **Migration Update (`DEC-019`):** FastAPI now provides inbound JWT-protected HTTP routes for the React frontend. The FastAPI layer remains a thin adapter over the existing Pydantic, service, repository, SQLite, and Ollama modules. Streamlit compatibility is retained until migration sign-off.

---

## 1. Common Caller Context & Error Contract

Every protected service method requires **`actor: ActorContext`** (`id: int`, `username: str`, `role: Role`) and re-verifies the user's active status, role, and ticket ownership inside the service layer (`DOM-BR-004`).

**Standard Domain Exceptions (`utils/exceptions.py`):**
`ValidationError`, `AuthenticationError`, `AuthorizationError`, `NotFoundError`, `BusinessRuleError`, `ConflictError`, `DatabaseError`, `AIUnavailableError`, `AIValidationError`.

---

## 2. Internal Python Service Layer Interfaces

### 2.1 `AuthService` (`services/auth_service.py`)
| Method | Allowed Callers | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `login(payload)` | Unauthenticated | `LoginRequest(username, password)` *(trimmed, case-insensitive)* | `ActorContext` *(no hash/salt)* | `ValidationError`, `AuthenticationError` (bad creds / inactive / locked out) | `FR-001`, `UC-001` |
| `logout(session_state)` | Authenticated | session state handle | `None` *(clears user + cached AI state)* | — | `FR-002`, `UC-002` |
| `verify_active_actor(actor)` | Internal helper | `ActorContext` | `ActorContext` | `AuthenticationError`, `AuthorizationError` | `FR-003` |
| `seed_starter_accounts()` | System init/CLI | none (reads config/env) | `int` *(accounts created)* | `DatabaseError` | `FR-004`, `UC-001` |

### 2.2 `UserService` (`services/user_service.py`)
| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `create_user(actor, payload)` | `Admin` only | `UserCreate(username, role, password)` | `UserPublicDTO` | `AuthorizationError`, `ValidationError`, `ConflictError` | `FR-005`, `UC-003` |
| `list_users(actor)` | `Admin` only | `actor` | `list[UserPublicDTO]` *(never hashes)* | `AuthorizationError` | `FR-006`, `UC-003` |
| `update_user_role(actor, user_id, new_role)` | `Admin` only | `user_id: int`, `role: Role` | `UserPublicDTO` | `AuthorizationError`, `BusinessRuleError` (last active Admin), `NotFoundError`, `ValidationError` | `FR-007`, `UC-003` |
| `set_user_active(actor, user_id, is_active)` | `Admin` only | `user_id: int`, `is_active: bool` | `UserPublicDTO` | `AuthorizationError`, `BusinessRuleError` (last active Admin), `NotFoundError` | `FR-008`, `UC-003` |

*(Last-Admin safeguard enforced per `DEC-011`.)*

### 2.3 `CategoryService` (`services/category_service.py`)
| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `list_categories(actor, active_only=True)` | All authenticated | `active_only: bool` | `list[CategoryDTO]` | `AuthenticationError` | `FR-009`, `FR-018`, `UC-010` |
| `create_category(actor, payload)` | `Admin` only | `CategoryCreate(name)` | `CategoryDTO` | `AuthorizationError`, `ConflictError`, `ValidationError` | `FR-018`, `UC-010` |
| `rename_category(actor, category_id, payload)` | `Admin` only | `category_id: int`, `CategoryRename(name)` | `CategoryDTO` | `AuthorizationError`, `NotFoundError`, `ConflictError` | `FR-018`, `UC-010` |
| `set_category_active(actor, category_id, is_active)` | `Admin` only | `category_id: int`, `is_active: bool` | `CategoryDTO` | `AuthorizationError`, `NotFoundError` | `FR-018`, `UC-010` |

### 2.4 `TicketService` (`services/ticket_service.py`)
| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `create_ticket(actor, payload)` | All authenticated | `TicketCreate(title, description, category_id, priority="Medium")` | `TicketDTO` (`TKT-xxxx`, `Open`) | `ValidationError`, `BusinessRuleError` (inactive category), `DatabaseError` | `FR-009`, `FR-019`, `FR-027`, `UC-004` |
| `get_ticket(actor, ticket_id_or_key)` | `Employee` (own), Agent, Admin | `int \| str` | `TicketDetailDTO` *(role-filtered comments & history)* | `AuthorizationError`, `NotFoundError` | `FR-010`, `UC-006` |
| `list_tickets(actor, filters)` | `Employee` (own), Agent, Admin | `TicketFilter(status, priority, category_id, assigned_to, keyword, sort_by="updated_at", sort_dir="desc", limit=20, offset=0)` | `list[TicketDTO]` | `ValidationError` (bad filter/sort/pagination) | `FR-011`, `UC-005` |
| `edit_ticket_text(actor, ticket_id, payload)` | `Employee` (own `Open` only), `Admin` *(NOT Agent)* | `TicketEdit(title?, description?)` | `TicketDTO` | `AuthorizationError`, `BusinessRuleError` (not `Open`), `NotFoundError` | `FR-012`, `FR-027`, `UC-007` |
| `transition_status(actor, ticket_id, payload)` | Per matrix (`Agent` **cannot** do `Open → Closed` or `Closed → Open`; `Closed → Open` = `Admin` only, clears `closed_at` & `resolved_at`) | `TransitionRequest(next_status, resolution_note?, comment_body?)` | `TicketDTO` | `AuthorizationError`, `BusinessRuleError` (invalid jump / missing note or comment), `NotFoundError` | `FR-013`–`FR-016`, `FR-027`, `UC-008` |
| `update_category(actor, ticket_id, category_id)` | Agent, Admin | `category_id: int` | `TicketDTO` | `AuthorizationError`, `BusinessRuleError` (inactive category), `NotFoundError` | `FR-017`, `FR-027`, `UC-009` |
| `update_priority(actor, ticket_id, priority)` | Agent, Admin | `priority: Priority` | `TicketDTO` | `AuthorizationError`, `ValidationError`, `NotFoundError` | `FR-020`, `FR-027`, `UC-011` |
| `self_assign_ticket(actor, ticket_id)` | Agent, Admin | `ticket_id: int` | `TicketDTO` | `AuthorizationError`, `NotFoundError` | `FR-021`, `FR-027`, `UC-012` |
| `assign_ticket(actor, ticket_id, assignee_id)` | Agent, Admin | `assignee_id: int \| None` *(must be active Agent/Admin)* | `TicketDTO` | `AuthorizationError`, `BusinessRuleError` (Employee/inactive target), `NotFoundError` | `FR-022`, `FR-027`, `UC-012` |

### 2.5 `CommentService` (`services/comment_service.py`)
| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `add_comment(actor, ticket_id, payload)` | Public: `Employee` (own), Agent, Admin. Internal (`is_internal=True`): Agent, Admin **only**. | `CommentCreate(body, is_internal=False)` | `CommentDTO` *(immutable)* | `AuthorizationError`, `ValidationError`, `NotFoundError` | `FR-023`, `FR-024`, `FR-026`, `UC-013`, `UC-014` |
| `list_comments(actor, ticket_id)` | `Employee` (own, **`is_internal=False` only**), Agent, Admin (all) | `ticket_id: int` | `list[CommentDTO]` | `AuthorizationError`, `NotFoundError` | `FR-025`, `UC-006`, `UC-013`, `UC-014` |

*(No edit/delete methods exist — comments are immutable per `FR-026`.)*

### 2.6 `HistoryService` (`services/history_service.py`)
| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `list_ticket_history(actor, ticket_id)` | `Employee` (own, public changes only), Agent, Admin (all) | `ticket_id: int` | `list[AuditEntryDTO]` | `AuthorizationError`, `NotFoundError` | `FR-027`, `FR-028`, `UC-015` |

*(Audit rows are written internally by services within the same SQLite transaction as mutations; no public delete/update methods exist.)*

### 2.7 `DashboardService` (`services/dashboard_service.py`)
| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `get_summary_counts(actor)` | All authenticated (`Employee`: own; Agent/Admin: all) | `actor` | `DashboardSummaryDTO(total, by_status, by_priority)` *(7 statuses, 4 priorities)* | `DatabaseError` | `FR-029`, `UC-016` |

> **Out of MVP Scope (`FR-030`, `DEC-006`):** No CSV/PDF export, SLA report, or custom date-range reporting methods exist.

### 2.8 `AIAssistantService` (`services/ai_service.py`)
All methods are **read-only / suggestion-only** (never write to `tickets` or `comments`), honor `AI_ENABLED`, and validate outputs via Pydantic v2.

| Method | Allowed Roles | Inputs | Returns | Key Errors | `FR` / `UC` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `suggest_classification(actor, title, description)` | `Employee` (draft assist only), Agent, Admin | `title`, `description` | `ClassificationSuggestion(category, rationale)` | `AIUnavailableError`, `AIValidationError`, `AuthorizationError` | `FR-031`, `FR-035`, `FR-036`, `UC-018` |
| `recommend_priority(actor, title, description)` | `Employee` (draft assist only), Agent, Admin | `title`, `description` | `PrioritySuggestion(priority, rationale)` | `AIUnavailableError`, `AIValidationError`, `AuthorizationError` | `FR-032`, `FR-035`, `FR-036`, `UC-018` |
| `summarize_ticket(actor, ticket_id)` | `Employee` (own, **internal notes stripped**), Agent, Admin | `ticket_id: int` | `SummaryOutput(summary)` | `AuthorizationError`, `NotFoundError`, `AIUnavailableError`, `AIValidationError` | `FR-033`, `FR-035`, `FR-036`, `UC-019` |
| `suggest_response(actor, ticket_id)` | Agent, Admin **only** *(blocked for `Employee`)* | `ticket_id: int` | `ReplyDraft(suggested_reply)` | `AuthorizationError`, `NotFoundError`, `AIUnavailableError`, `AIValidationError` | `FR-034`, `FR-035`, `FR-036`, `UC-020` |

| `list_ai_metadata(actor, ticket_id)` | `Employee` (own, non-`reply_draft` only), Agent, Admin (all) | `ticket_id: int` | `list[AISuggestionMetadataDTO]` | `AuthorizationError`, `NotFoundError` | `FR-038`, `DEC-017` |

*(Lightweight append-only AI metadata persisted in `ai_suggestions` per `DEC-017`.)*

---

## 3. Outbound Local Ollama HTTP API Contracts (`ai/ollama_client.py`)

Only outbound calls to the **locally hosted Ollama server** (`OLLAMA_BASE_URL`, default `http://localhost:11434`) are permitted, using Python stdlib `urllib.request` or `httpx` with timeout `OLLAMA_TIMEOUT_SECONDS`.

### 3.1 Generate Structured AI Response — `POST {OLLAMA_BASE_URL}/api/chat`
- **Purpose:** Executes classification, priority recommendation, summarization, and response suggestion (`FR-031`–`FR-034`).
- **Request JSON:**
```json
{
  "model": "<OLLAMA_MODEL — default: llama3.2:3b>",
  "stream": false,
  "format": "json",
  "messages": [
    { "role": "system", "content": "<strict JSON schema instruction>" },
    { "role": "user", "content": "<role-filtered ticket/draft content>" }
  ]
}
```
- **Expected Ollama Envelope:** HTTP `200` JSON containing `message.content` (a JSON string).
- **Expected Validated Inner JSON Shapes (enforced by Pydantic v2 before returning to UI):**
  - Classification (`FR-031`): `{"category": "<active category name>", "rationale": "<short text>"}`
  - Priority (`FR-032`): `{"priority": "Low|Medium|High|Critical", "rationale": "<short text>"}`
  - Summary (`FR-033`): `{"summary": "<bounded text>"}` *(max length: `PBC-010`)*
  - Reply Draft (`FR-034`): `{"suggested_reply": "<1-3000 chars>"}`
- **Failure Mapping:**
  - `AI_ENABLED=false` → raises `AIUnavailableError("AI features are disabled")` (no HTTP call made).
  - Connection refused / DNS failure / HTTP non-200 / timeout → raises `AIUnavailableError` (non-blocking warning; core app unaffected).
  - Invalid JSON, missing fields, unknown/disabled category, invalid priority enum, or length violation → raises `AIValidationError` (raw output discarded).

### 3.2 Optional Local Health Check — `GET {OLLAMA_BASE_URL}/api/tags`
- **Purpose:** Optional lightweight check to display local Ollama availability / installed model status in UI without blocking app startup.
- **Response:** HTTP `200` JSON listing local `models[].name`; any error maps cleanly to "Ollama unavailable".
- **Constraint:** Never blocks login, ticket flows, or dashboard rendering (`FR-036`).
