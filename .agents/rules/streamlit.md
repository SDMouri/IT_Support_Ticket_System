---
description: Streamlit presentation layer rules, session management, and UI-to-service boundaries.
trigger: model_decision
---

# Streamlit Rules

- Keep Streamlit strictly as the **presentation layer** — no raw SQL, no business rule transitions, no direct Ollama HTTP calls inside UI files or `app.py`.
- Expose **no inbound REST API** (`DEC-004`).
- Render only the login view when unauthenticated; clear all user/role/cached AI state on logout (`FR-002`).
- Treat hiding buttons/tabs as UX convenience only — every protected action must pass through service-layer authorization checks (`DOM-BR-004`).
- Clearly label AI outputs as **AI-generated / requires approval** and require an explicit user click before applying changes or posting comments.
- Display friendly, non-blocking warnings when Ollama is unavailable or disabled, keeping core ticket flows usable (`FR-036`).
- Never render raw Python tracebacks, SQL text, password hashes, or salts in the UI.
