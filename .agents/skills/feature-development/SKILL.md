---
name: feature-development
description: Use this skill when implementing any backend service, schema, repository, or Streamlit UI feature in Phases 8–12 to follow the mandatory 8-step cycle and layer boundaries.
---

# Feature Development Workflow

Follow the 8-step cycle (`BRD.md` Sec. 11) for every feature task in `docs/development/IMPLEMENTATION_TRACKER.md`:

1. **Read FRD:** Check exact `FR-xxx`, inputs, outputs, and acceptance criteria in `docs/requirements/FRD.md`.
2. **Read Use Case:** Check main, alternate, and exception flows in `docs/requirements/USE_CASES.md`.
3. **Check Architecture:** Verify layer boundaries and contracts in `docs/architecture/SYSTEM_ARCHITECTURE.md` and `docs/api/API_ENDPOINTS.md`.
4. **Check Database Design:** Verify tables, FKs, constraints, and indexes in `docs/database/DATABASE_DESIGN.md` and `SQL_SCHEMA.md`.
5. **Implement Module by Module:**
   - Enforce RBAC and ownership in `services/` (never only in UI).
   - Enforce only the **12 approved transitions**; do not invent transitions for `Assigned` or `Reopened` (`PBC-013`).
   - Use parameterized SQL in `repositories/` and Pydantic v2 in `schemas/`.
6. **Write Tests:** Add `pytest` unit, RBAC, and negative tests (mock Ollama for AI).
7. **Run Tests:** Execute `pytest` in the `Python 3.12.9` `.venv` and observe actual pass/fail output.
8. **Update Docs:** Update `docs/development/IMPLEMENTATION_TRACKER.md` and `docs/project/PROJECT_STATUS.md`.
