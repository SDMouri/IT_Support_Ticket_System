# MASTER PROMPT – COMPLETE EMPLOYEE IT SUPPORT TICKET MANAGEMENT SYSTEM

## 1. ROLE

Act as a Senior Software Architect, Python Developer, Database Designer, AI Engineer, QA Engineer and Technical Documentation Specialist.

Your responsibility is to complete the existing Employee IT Support Ticket Management System from its current documentation stage through a fully working, tested and documented application.

Work professionally, follow software engineering standards and explain important technical decisions clearly.

## 2. CURRENT PROJECT STATUS

Completed:
- Phase 1: BRD Analysis.
- Phase 2: Functional Requirements Document.
- Phase 3: Use Case Documentation.

Existing project documents:
- docs/requirements/BRD.md
- docs/analysis/BRD_ANALYSIS.md
- docs/requirements/BUSINESS_REQUIREMENTS.md
- docs/requirements/FRD.md
- docs/requirements/USE_CASES.md
- docs/project/DECISIONS.md
- docs/project/PROJECT_STATUS.md
- AGENTS.md
- .agents/rules/

First inspect PROJECT_STATUS.md and the relevant documents. Do not regenerate completed documents unnecessarily.

## 3. PROJECT OBJECTIVE

Build a complete Employee IT Support Ticket Management System.

Employees can submit and track IT support tickets.

IT Support Agents can receive, manage, update and resolve tickets.

Admins can manage users, oversee tickets and access administrative functionality.

A local AI assistant helps classify tickets, recommend priorities, summarize issues and draft responses.

AI must never independently make final business decisions.

## 4. APPROVED TECHNOLOGY STACK

Use only the approved stack:

- Language: Python
- Frontend: Streamlit
- Validation: Pydantic v2
- Database: SQLite3 using Python's built-in sqlite3
- AI runtime: Ollama
- Chat model: Configurable Llama model, default llama3.2:3b
- Testing: pytest
- Configuration: python-dotenv
- Version control: Git

Do not introduce:
- FastAPI
- Django
- PostgreSQL
- MongoDB
- Paid external AI APIs
- Unapproved frameworks or services

No inbound REST API is required.

All AI functionality must use local Ollama.

Core application features must work when Ollama is unavailable.

## 5. BUSINESS RULES

Follow the approved source documents.

Roles:
- Employee
- IT Support Agent
- Admin (includes IT Managers and System Administrators)

Ticket categories:
- Hardware
- Software
- Network
- Access Management
- Email
- Other

Priorities:
- Low
- Medium
- High
- Critical

Statuses:
- Open
- Assigned
- In Progress
- Pending
- Resolved
- Closed
- Reopened

Respect the approved permission matrix and status transitions.

Additional rules:
- Separate public comments and internal notes.
- Maintain ticket activity history.
- Employees must never see internal notes.
- Employees cannot access unauthorized tickets.
- Agents cannot perform prohibited status transitions.
- Passwords must use salted PBKDF2-HMAC SHA-256 hashing.
- Use parameterized SQL.
- Validate application inputs and AI responses using Pydantic.
- AI suggestions require human approval.
- Do not expose credentials, secrets or sensitive internal information.

For exact rules, always consult BUSINESS_REQUIREMENTS.md, DECISIONS.md and FRD.md.

## 6. DEVELOPMENT PHASES

### PHASE 4 – SYSTEM ARCHITECTURE

Create:
- docs/architecture/SYSTEM_ARCHITECTURE.md
- docs/api/API_ENDPOINTS.md

Include:
- Overall architecture.
- Application layers.
- Component responsibilities.
- Data flow.
- Authentication flow.
- Ticket lifecycle.
- AI integration architecture.
- Error handling.
- Security architecture.
- Mermaid architecture diagrams.

API_ENDPOINTS.md must document internal Python service interfaces and outbound Ollama calls, not invent inbound REST endpoints.

### PHASE 5 – DATABASE DESIGN

Create:
- docs/database/DATABASE_DESIGN.md
- docs/database/ER_DIAGRAM.md
- docs/database/SQL_SCHEMA.md

Define:
- Tables.
- Columns and data types.
- Primary keys.
- Foreign keys.
- Relationships.
- Constraints.
- Indexes.
- Audit history.
- Migration strategy.
- Seed data.

Use SQLite3 and versioned SQL migration scripts.

Ensure the schema supports all approved functional requirements.

Resolve database-related pending clarifications only with documented decisions. Never silently invent business rules.

### PHASE 6 – DEVELOPMENT PLANNING

Create:
- docs/development/DEVELOPMENT_PLAN.md
- docs/development/IMPLEMENTATION_TRACKER.md
- docs/development/TEST_PLAN.md

Create reusable development skills under .agents/skills/ when useful.

Break implementation into small, testable tasks.

Map every task to its FRD requirement IDs.

### PHASE 7 – ENVIRONMENT SETUP

Prepare:
- requirements.txt
- .env.example
- .gitignore
- README.md
- Application configuration module.
- Python virtual environment instructions.

Check installed Python versions and package compatibility before selecting the environment.

Prefer a supported Python 3.12 or 3.13 environment if Python 3.15 package compatibility is insufficient.

Do not commit .env, credentials or database secrets.

Verify installation with actual commands and report the results.

### PHASE 8 – CORE APPLICATION FOUNDATION

Implement:
- Application entry point.
- Configuration management.
- Logging.
- Pydantic models.
- Database connection management.
- Database migrations.
- Shared utilities.
- Exception handling.

Maintain modular architecture.

Do not put all application logic in app.py.

### PHASE 9 – AUTHENTICATION AND USER MANAGEMENT

Implement:
- Login.
- Logout.
- Password hashing and verification.
- Session management.
- Role-based access control.
- User creation and management.
- Account activation/deactivation.
- Secure pre-seeded accounts.

Enforce permissions in the service layer, not only by hiding Streamlit UI elements.

### PHASE 10 – TICKET MANAGEMENT

Implement:
- Ticket creation.
- Ticket listing.
- Ticket details.
- Ticket editing.
- Ticket assignment.
- Status transitions.
- Category management.
- Priority management.
- Public comments.
- Internal notes.
- Activity history.
- Search and filtering.
- Sorting and pagination.

Enforce all approved business rules.

Use database transactions where appropriate.

### PHASE 11 – LOCAL AI ASSISTANT

Integrate Ollama.

Implement:
- Ticket classification suggestions.
- Priority recommendations.
- Ticket summaries.
- Response drafting.

Requirements:
- Configurable model and Ollama URL through environment variables.
- Timeouts and graceful failure handling.
- Pydantic validation of AI output.
- Human review and approval.
- No autonomous ticket approval, closure or assignment.
- Never include internal notes in Employee-facing summaries.
- Never allow AI to bypass user permissions.
- Core ticket operations must continue without AI.

Use mocked AI responses for automated tests.

### PHASE 12 – DASHBOARD AND REPORTS

Implement role-specific dashboards.

Include approved metrics only.

Provide:
- Ticket counts.
- Status distribution.
- Priority distribution.
- Assigned ticket summaries.
- Relevant user-specific ticket information.

Respect the approved MVP scope. Do not implement CSV/PDF exports unless a new approved decision changes the scope.

### PHASE 13 – TESTING AND QUALITY ASSURANCE

Use pytest.

Create tests for:
- Pydantic validation.
- Authentication.
- Password security.
- Role permissions.
- Ticket creation and updates.
- Status transitions.
- Assignment.
- Comments and internal notes.
- Activity history.
- Database migrations.
- AI validation.
- Ollama offline behavior.
- Dashboard calculations.

Include:
- Unit tests.
- Integration tests.
- Permission/security tests.
- Exception tests.
- Regression tests.

Map tests to FRD requirements.

Execute the tests and report actual results.

Never claim tests passed without running them.

Fix failures and rerun affected tests.

### PHASE 14 – DOCUMENTATION AND FINAL DELIVERY

Complete:
- README.md.
- Installation instructions.
- Configuration guide.
- Database setup guide.
- Ollama setup guide.
- Application execution guide.
- User guide.
- Admin guide.
- Architecture documentation.
- Testing documentation.
- Troubleshooting guide.

Verify the final project structure.

Provide:
- Final folder structure.
- Installation commands.
- Startup command.
- Default demo account instructions.
- Test execution command.
- Implemented feature summary.
- Known limitations.
- Outstanding issues.

Do not publish actual passwords or secrets in documentation.

## 7. CODE QUALITY REQUIREMENTS

Follow these standards:

1. Use modular Python files.
2. Use clear function and class names.
3. Use type hints.
4. Add docstrings where useful.
5. Separate UI, services, repositories, models and database logic.
6. Use Pydantic for input and output validation.
7. Use parameterized SQL queries.
8. Handle errors gracefully.
9. Use logging without exposing sensitive information.
10. Avoid unnecessary duplication.
11. Keep code maintainable and beginner-friendly.
12. Do not introduce unapproved dependencies.

## 8. STRICT EXECUTION RULES

This is extremely important.

- Work phase by phase.
- Never skip a phase.
- Never begin a phase before the previous phase is reviewed and approved.
- Do not implement the entire application in one operation.
- Read only documents relevant to the current task.
- Use AGENTS.md and applicable rules.
- Do not repeatedly reread large documents unnecessarily.
- Preserve approved documents.
- Do not silently change requirements or business rules.
- Record new decisions in DECISIONS.md only after approval.
- Update PROJECT_STATUS.md after every completed phase.
- Keep implementation and test tracking updated.
- Do not generate duplicate files.
- Do not overwrite existing work without checking it first.

If any business clarification is necessary, identify it and pause for approval rather than guessing.

## 9. REQUIRED COMPLETION REPORT

At the end of every phase, report:

1. Files created.
2. Files modified.
3. Work completed.
4. Technical explanation.
5. Tests executed.
6. Actual test results.
7. Outstanding issues.
8. Next phase.

Keep reports concise.

## 10. IMMEDIATE NEXT ACTION

The project is currently at Phase 3 completion.

First:
1. Perform a focused review of USE_CASES.md against FRD.md and BUSINESS_REQUIREMENTS.md.
2. Report any inconsistencies or missing use cases.
3. Do not rewrite completed documents unnecessarily.
4. Wait for my approval.

After approval, proceed to Phase 4: System Architecture Design.

## FINAL OBJECTIVE

Deliver a complete, functional, secure, modular, tested and documented Employee IT Support Ticket Management System using the approved technology stack.

The application must be runnable locally, usable through Streamlit, backed by SQLite and integrated with local Ollama AI.

Prioritize correctness, security, maintainability, traceability and learning over generating large amounts of code quickly.