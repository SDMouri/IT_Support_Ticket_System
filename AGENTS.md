# AGENTS.md — Employee IT Support Ticket Management System

Permanent project guardrails. Do **not** duplicate detailed requirements here — always read the authoritative source documents linked below.

## Project & Stack
- **Goal:** Build a locally hosted, modular **Employee IT Support Ticket Management System** across 12 sequential phases while teaching professional AI-assisted software development.
- **Allowed Stack:** Python (3.11+), Pydantic v2, Streamlit, built-in `sqlite3`, stdlib `hashlib.pbkdf2_hmac`, Ollama + local Llama model, `pytest`, minimal helpers (`python-dotenv`, `urllib.request` or `httpx`).
- **Prohibited:** FastAPI, Django, PostgreSQL, MongoDB, external paid AI APIs, inbound REST APIs, and monolithic `app.py` logic.

## Authoritative Sources (Read On Demand)
- Project status & next task: `docs/project/PROJECT_STATUS.md`
- Approved decisions (`DEC-001`–`DEC-010`): `docs/project/DECISIONS.md`
- Master prompt (read-only; never modify): `docs/requirements/BRD.md`
- BRD analysis & traceability: `docs/analysis/BRD_ANALYSIS.md`
- Approved MVP domain baseline: `docs/requirements/BUSINESS_REQUIREMENTS.md`
- Functional requirements (`FR-001`–`FR-038`): `docs/requirements/FRD.md`

## Non-Negotiable Guardrails
1. **3 Approved Roles (`DEC-002`):** `Employee`, `IT Support Agent`, `Admin` (*IT Managers included under `Admin`*). Enforce role and ownership checks server-side in services — never rely only on hiding UI controls.
2. **Phase-Gated Workflow (`DEC-010`, `BR-022`):** Execute strictly one phase at a time. Wait for explicit approval before moving forward or writing application code.
3. **No Silent Changes (`BR-021`):** Never invent requirements or silently alter approved decisions; log ambiguities or change proposals in `docs/project/DECISIONS.md`.
4. **Honest Testing (`BR-018`):** Never claim a test passed unless executed successfully in this session.
5. **Modular Layers (`BR-010`):** Separate Streamlit UI, Pydantic schemas, business services, DB repositories, SQLite config, Ollama integration, and utilities.
6. **AI Safety (`DEC-007`):** Local Ollama only; assistive/human-approved suggestions; Pydantic-validate every output; exclude internal notes for `Employee` prompts; core app must work when Ollama is unavailable.
7. **Teaching Style (`BR-023`):** Explain important architectural and implementation decisions clearly in beginner-friendly language.

## Modular Rules (`.agents/rules/`)
Consult only the rules relevant to the current task:
- `python.md` — Python code style, security, and module boundaries
- `database.md` — SQLite3, parameterized SQL, foreign keys, migrations
- `pydantic.md` — Pydantic v2 schemas and configuration validation
- `streamlit.md` — Streamlit UI-only layer and session handling
- `testing.md` — `pytest`, mocked AI tests, role tests, traceability
- `documentation.md` — Doc layout, sync discipline, no silent edits
- `ai_integration.md` — Local Ollama client, guardrails, offline fallback
