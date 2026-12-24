---
description: Python coding standards, module layering, password hashing, and logging rules.
trigger: model_decision
---

# Python Rules

- Target Python **3.11+** (verify dependency wheels if running on `Python 3.15.3`).
- Use clear type hints, small single-responsibility functions, and docstrings on public service/repository interfaces.
- Keep layers separated: `ui/` (Streamlit), `schemas/` (Pydantic), `services/` (business rules & RBAC), `repositories/` (SQLite), `config/`, `ai/` (Ollama), `utils/`. Never place business logic or SQL in `app.py`.
- Hash passwords exclusively with salted `hashlib.pbkdf2_hmac("sha256", ...)` and verify with constant-time comparison (`hmac.compare_digest`). Never store, return, or log plaintext passwords, hashes, or salts.
- Read configuration from environment variables (optional `.env` via `python-dotenv`); never hardcode secrets or environment-specific paths.
- Use structured `logging` without exposing credentials, stack traces, or internal notes to end users.
- Do not introduce prohibited packages (FastAPI, Django, PostgreSQL, MongoDB, external AI SDKs).
