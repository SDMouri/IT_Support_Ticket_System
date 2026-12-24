---
description: pytest testing standards, mocked AI tests, RBAC coverage, and FRD traceability.
trigger: model_decision
---

# Testing Rules (`pytest`)

- Use **`pytest`** for all automated tests.
- Cover: unit tests, integration tests, SQLite database tests (use isolated temp/in-memory DBs), Pydantic validation tests, mocked AI integration tests, and role/permission tests (`BR-017`).
- **Always mock Ollama HTTP responses** in automated AI tests — tests must never depend on a live Ollama server (`RULE-008`).
- Test negative and security paths: deactivated login, cross-ticket `Employee` access, `Employee` internal note creation/viewing, `Employee` AI response suggestion, `Employee` AI summary excluding internal notes, Agent attempting `Open → Closed` or `Closed → Open`, missing `resolution_note`, malformed AI JSON, and Ollama offline fallback.
- Map tests back to `FR-xxx` IDs in `docs/testing/TRACEABILITY_MATRIX.md`.
- **Never claim a test passed unless it was actually executed and passed (`RULE-009`).**
