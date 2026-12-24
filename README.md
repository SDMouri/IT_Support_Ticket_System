# Employee IT Support Ticket Management System

A locally hosted, modular **Employee IT Support Ticket Management System** built with **Python 3.12.9**, **Pydantic v2**, **FastAPI**, **React**, **SQLite3** (`sqlite3`), and local **Ollama** (`llama3.2:3b`). The original Streamlit UI remains available as part of the application.

Designed across a 14-phase engineering workflow to demonstrate clean layered architecture, server-side RBAC, parameterized SQLite persistence, and safe human-in-the-loop local AI integration.

---

## 1. Key Features & Supported Roles

### User Roles (`DEC-002`)
- **`Employee`:** Sign in/out, create tickets (`TKT-0001`...), view/search/filter own tickets, edit own `Open` tickets, add/view public comments & public history, view own dashboard counts, request AI classification/priority on own drafts and AI summaries of own tickets (public content only).
- **`IT Support Agent`:** View/search all tickets, update category/priority, assign/self-assign tickets, execute workflow transitions (excluding `Open → Closed` and `Closed → Open`), add/view public comments and **internal IT-only notes**, view full history & team dashboard, and use all 4 assistive AI tools.
- **`Admin`** *(covers IT Managers / System Administrators)*: All operational capabilities plus user management, category management, title/description editing on any ticket, `Open → Closed` cancellation, and `Closed → Open` reopening.

### Ticket Lifecycle & Taxonomies (`DEC-005`, `DEC-012`–`DEC-015`)
- **7 Approved Statuses:** `Open`, `Assigned`, `In Progress`, `Pending`, `Resolved`, `Closed`, `Reopened` *(enforces strictly the **12 approved transitions**; `Assigned` and `Reopened` transitions remain deferred under `PBC-013`)*.
- **6 Default Categories:** `Hardware`, `Software`, `Network`, `Access Management`, `Email`, `Other` (Admin-manageable; 2–50 chars, case-insensitive unique).
- **4 Priorities:** `Low`, `Medium` (default), `High`, `Critical`.
- **Out of MVP Scope (`DEC-006`, `FR-030`):** CSV/PDF exports, file attachments, email/Slack/Teams notifications, SSO/Active Directory.

---

## 2. Technology Stack & Architecture

- **Language:** Python `3.12.9` (`.venv`)
- **Presentation:** React/TypeScript/Vite (`frontend/`) and Streamlit (`app.py`, `ui/`)
- **Backend API:** FastAPI (`api/`) with JWT bearer authentication (`DEC-019`)
- **Validation:** Pydantic v2 (`schemas/`, `config/settings.py`)
- **Business Logic & RBAC:** Service layer (`services/`)
- **Data Access:** Parameterized SQLite3 repositories (`repositories/`, `database/`)
- **Local AI:** Ollama HTTP client (`ai/ollama_client.py`, `ai/prompts.py`) defaulting to `llama3.2:3b`
- **Security & Utilities:** `utils/` (`hashlib.pbkdf2_hmac("sha256", ...)` with `600,000` iterations, `hmac.compare_digest`, UTC timestamps, typed exceptions)
- **Testing:** `pytest` (`tests/`)

```text
IT_Support_Ticket_System/
├── app.py                      # Streamlit entry point
├── api/                        # FastAPI application and JWT routes
├── frontend/                   # React, TypeScript, and Vite UI
├── requirements.txt            # Approved runtime & test dependencies
├── pyproject.toml              # pytest configuration
├── .env.example                # Safe environment template (no secrets)
├── .gitignore                  # Excludes .venv/, .env, data/, *.db, caches
├── config/                     # AppConfig (python-dotenv + Pydantic v2)
├── database/
│   ├── connection.py           # sqlite3 connection factory (PRAGMA foreign_keys = ON)
│   ├── migrator.py             # Numbered SQL migration runner (schema_migrations)
│   ├── seed.py & seed_cli.py   # Idempotent 6-category & explicit env-var user seeding
│   └── migrations/
│       ├── 001_initial_schema.sql
│       ├── 002_login_lockout.sql
│       └── 003_ai_suggestions.sql
├── schemas/                    # Pydantic v2 DTOs, enums, & AI validation models
├── repositories/               # Parameterized SQLite3 data access
├── services/                   # Business rules, RBAC, workflows, & AI privacy guard
├── ai/                         # Local Ollama HTTP client & structured JSON prompts
├── ui/                         # Streamlit session helpers, components, & pages
├── utils/                      # PBKDF2 security, UTC clock, logging, exceptions
├── tests/                      # 12 pytest suites (65 automated tests)
└── docs/                       # Analysis, requirements, architecture, DB, testing, & project docs
```

---

## 3. Prerequisites & Setup (Windows PowerShell)

1. **Prerequisites:** Python `3.12.9` installed locally (recommended over `3.15` for wheel compatibility). Optional: [Ollama](https://ollama.com/) for local AI features.
2. **Create and activate the virtual environment:**
   ```powershell
   & "C:\Users\sivad\AppData\Local\Programs\Python\Python312\python.exe" -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. **Install dependencies:**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. **Configure `.env` from `.env.example`:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` locally (never commit `.env` to Git). Key variables:
   - `DB_PATH=data/it_support.db`
   - `JWT_SECRET=<a-random-secret-of-at-least-32-characters>`
   - `JWT_ALGORITHM=HS256`
   - `JWT_EXPIRE_MINUTES=480`
   - `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
   - `OLLAMA_BASE_URL=http://localhost:11434`
   - `OLLAMA_MODEL=llama3.2:3b`
   - `OLLAMA_TIMEOUT_SECONDS=30`
   - `AI_ENABLED=true` (set `false` to disable AI calls cleanly)
   - `PBKDF2_ITERATIONS=600000`, `LOGIN_MAX_ATTEMPTS=5`, `LOGIN_LOCKOUT_SECONDS=300`
   - `SEED_DEMO_DATA=false` after initial accounts are created

5. **Install frontend dependencies:**
   ```powershell
   Set-Location frontend
   npm.cmd install
   Set-Location ..
   ```

---

## 4. Database Initialization & Explicit Starter-Account Seeding

Starter accounts are **never** hardcoded or silently created. Existing accounts remain in `data/it_support.db`; the seeder does not replace passwords or recreate existing usernames.

To create initial local accounts (`Admin`, `IT Support Agent`, `Employee`) on a new database:

1. In the untracked `.env` file, set `SEED_DEMO_DATA=true` and provide `SEED_ADMIN_USERNAME` and `SEED_ADMIN_PASSWORD` (15–128 chars). Optionally provide `SEED_AGENT_*` and `SEED_EMPLOYEE_*` credentials.
2. Run the explicit CLI bootstrap (applies migrations `001`–`003`, seeds the 6 default categories, and seeds configured starter accounts idempotently):
   ```powershell
   .\.venv\Scripts\python.exe -m database.seed_cli
   ```
3. After the accounts exist, set `SEED_DEMO_DATA=false` and remove the starter usernames and passwords from `.env`.

Migrations, default categories, and explicit configured seeding also run automatically during FastAPI startup and Streamlit bootstrap.

---

## 5. Local Ollama Setup (Optional)

1. Install Ollama and pull the approved default model:
   ```powershell
   ollama pull llama3.2:3b
   ```
2. Ensure Ollama is running (`ollama serve` or the Ollama desktop app).
3. If Ollama is stopped or unreachable, the UI shows a non-blocking warning and **100% of core ticketing, comments, auth, and dashboard features continue working**.

---

## 6. Running the Application

Open two PowerShell terminals in the project root.

**Terminal 1 - Start the FastAPI backend:**
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 - Start the React frontend:**
```powershell
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` for React. The API is available at `http://127.0.0.1:8000`, and interactive API documentation is at `http://127.0.0.1:8000/docs`.

### If a server reports that its port is already in use

Do not start a second instance unless the existing process is no longer needed. Check the active listeners:

```powershell
Get-NetTCPConnection -State Listen |
  Where-Object { $_.LocalPort -in @(5173, 8000) } |
  Format-Table LocalAddress, LocalPort, OwningProcess -AutoSize
```

- Vite on `5173` means the React server is already running.
- FastAPI or uvicorn on `8000` means the backend is already running.
- You can verify both in a browser or with:

```powershell
(Invoke-WebRequest -Uri 'http://127.0.0.1:5173/' -UseBasicParsing).StatusCode
(Invoke-WebRequest -Uri 'http://127.0.0.1:8000/docs' -UseBasicParsing).StatusCode
```

Both commands should return `200`. To stop one specific listener, identify its `OwningProcess` PID and run:

```powershell
Stop-Process -Id <PID>
```

Use the PID from `Get-NetTCPConnection`; do not stop an entire process name.

**Optional Streamlit UI:**
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**Run tests:**
```powershell
.\.venv\Scripts\python.exe -m pytest
Set-Location frontend
npm.cmd test
Set-Location ..
```
- **Latest Verified Test Results:** **`65 passed, 0 failed, 0 skipped`** across all 12 test files (`tests/test_*.py`), covering config, PBKDF2 security, schemas, SQLite migrations/constraints, auth/lockout/seeding, RBAC/SQL-injection resistance, ticket lifecycle, comments/history, mocked AI/privacy/append-only metadata, dashboard aggregations, and end-to-end integration flows.
 - **Migration Verified:** **67 pytest checks passed**, **1 Vitest check passed**, and the React production build passed.

---

## 7. React and FastAPI Migration

- The FastAPI backend authenticates React users with JWT bearer tokens and preserves the existing SQLite database and business services.
- The React frontend uses the Vite development server and expects the backend at `http://127.0.0.1:8000`.
- Set `JWT_SECRET` to a unique random secret of at least 32 characters in the untracked local `.env` file.
- Set `JWT_SECRET` to a random secret of at least 32 characters in the local `.env` file before deployment.
- No official MOURI Tech logo asset was available; the React shell uses a MouriDesk text and letter-mark fallback.

## 8. Security, AI Privacy & Known Limitations

- **Security & Privacy:** Salted PBKDF2-HMAC-SHA256 (`600,000` rounds), persistent 5-attempt / 300s login lockout (`login_lockouts`), server-side RBAC on every service method, parameterized SQL, `Employee` AI summaries strip all `is_internal = True` notes before prompting, `Employee` blocked from `suggest_response`, and `ai_suggestions` stores lightweight append-only metadata only (zero raw prompts or generated text).
- **Human-in-the-Loop:** AI never auto-modifies tickets, changes statuses, assigns owners, or posts comments.
- **Known Limitations & Manual Checks Recommended:**
  - Automated AI tests mock `OllamaClient` (`RULE-008`); manual smoke testing against a live `ollama serve` with `llama3.2:3b` and interactive browser testing of `streamlit run app.py` are recommended before final sign-off.
  - Status transitions for `Assigned` and `Reopened` remain deferred (`PBC-013` / `DEC-018`).
  - Detailed documentation lives in [`docs/`](docs/project/PROJECT_STATUS.md).
