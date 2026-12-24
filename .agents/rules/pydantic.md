---
description: Pydantic v2 validation rules for user inputs, tickets, comments, AI responses, and configuration.
trigger: model_decision
---

# Pydantic Validation Rules

- Use **Pydantic v2** models (`BaseModel`, strict enums, field bounds) at module/service boundaries.
- Define dedicated schemas for: login/user input, ticket creation, ticket updates, status transitions, comments, AI response payloads, and validated app configuration (`FR-037`).
- Enforce approved enums and bounds from `docs/requirements/FRD.md` (e.g., 3 roles, 7 statuses, 4 priorities, title 5–150, description 10–5,000, comment 1–3,000).
- Reject whitespace-only required strings and never expose password hashes or salts in response/display DTOs.
- Validate every AI output against a strict Pydantic model **before** displaying or using it (`FR-035`); reject unknown/disabled categories and out-of-range values cleanly.
- Do not duplicate business RBAC checks inside Pydantic models — keep authorization inside the service layer.
