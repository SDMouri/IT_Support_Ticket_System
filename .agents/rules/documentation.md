---
description: Documentation structure, traceability, and change-control rules.
trigger: model_decision
---

# Documentation Rules

- Official documentation layout includes `docs/analysis/`, `docs/requirements/`, `docs/architecture/`, `docs/database/`, `docs/api/`, `docs/testing/`, `docs/templates/`, and `docs/project/` (`DEC-010`).
- Canonical decision log: **`docs/project/DECISIONS.md`**.
- **Never modify `docs/requirements/BRD.md`** — it is the original read-only master prompt.
- **Never silently alter approved requirements or decisions (`BR-021`).** Record any change in `docs/project/DECISIONS.md` and keep FRD, Use Cases, architecture, DB docs, code, and tests synchronized.
- Mark unconfirmed details explicitly as `Pending Business Clarification` instead of inventing requirements or numeric targets.
- Keep `docs/api/API_ENDPOINTS.md` scoped to internal Python service contracts and outbound Ollama HTTP calls (`DEC-004`).
- Keep `AGENTS.md` concise; link to source docs rather than copying large tables.
- Update `docs/project/PROJECT_STATUS.md` at the end of every phase.
