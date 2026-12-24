# BRD Analysis — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-ANA-001` |
| **Version** | `1.0` |
| **Status** | Approved — Decisions `DEC-001`–`DEC-010` Approved (`2026-12-23`) |
| **Analysis Phase** | Phase 1: BRD Analysis |
| **Source Document** | [`docs/requirements/BRD.md`](../requirements/BRD.md) (269 lines, unchanged) |
| **Source Document Title** | `MASTER PROJECT DEVELOPMENT PROMPT` |
| **Prepared Role** | Senior Business Analyst |
| **Analysis Date** | `2026-12-23` |

> [!IMPORTANT]
> **Critical Analyst Finding — Source Document Type Mismatch:**
> [`docs/requirements/BRD.md`](../requirements/BRD.md) is **not** a traditional Business Requirements Document (BRD). Its actual title is `# MASTER PROJECT DEVELOPMENT PROMPT` (Line 1), and its content consists primarily of **project delivery, technical architecture, tooling, documentation, AI-agent workflow, and learning instructions** rather than domain-specific IT support business requirements.
>
> In strict compliance with *"Do not invent business requirements"*, this analysis extracts **only** what is explicitly stated or directly implied by `BRD.md`, clearly labels every missing item as a **Gap (`GAP-xxx`)**, and flags every unclear or contradictory item for approval before Phase 2 (FRD Generation) begins.

---

## Requirement Identification Scheme

To maintain full traceability across the BRD, FRD, Use Cases, Architecture, Database Design, and Test Cases, this analysis uses the following identification scheme:

| Prefix | Category | Description | Format |
| :--- | :--- | :--- | :--- |
| **`BR-`** | Source / Business Requirements | Top-level requirements extracted directly from `BRD.md` (includes project, technical, governance, and learning requirements present in the source file). | `BR-001`, `BR-002`, ... |
| **`RULE-`** | Rules | Mandatory business, architectural, governance, AI safety, or workflow rules explicitly stated in `BRD.md`. | `RULE-001`, `RULE-002`, ... |
| **`FRC-`** | Functional Requirement Candidates | Potential system functions mentioned indirectly in `BRD.md` (Sections 7, 8, 9) that require formal business definition in Phase 2 (FRD). | `FRC-001`, `FRC-002`, ... |
| **`NFR-`** | Non-Functional Requirements | Quality attributes (modularity, security/safety, resilience, maintainability, etc.) derived from `BRD.md`. | `NFR-001`, `NFR-002`, ... |
| **`ASM-`** | Assumptions | Unconfirmed working premises identified during analysis (kept separate from requirements). | `ASM-001`, `ASM-002`, ... |
| **`DEP-`** | Dependencies | External tools, runtimes, models, libraries, or approvals the project relies on. | `DEP-001`, `DEP-002`, ... |
| **`CON-`** | Constraints | Hard boundaries imposed on technology, workflow, execution, or scope. | `CON-001`, `CON-002`, ... |
| **`AC-`** | Acceptance Criteria | Verifiable completion conditions explicitly derivable from `BRD.md`. | `AC-001`, `AC-002`, ... |
| **`GAP-`** | Missing Requirements | Expected BRD / ticket-system requirements absent from `BRD.md`. | `GAP-001`, `GAP-002`, ... |
| **`AMB-`** | Ambiguous Requirements | Statements in `BRD.md` that admit multiple interpretations. | `AMB-001`, `AMB-002`, ... |
| **`CNF-`** | Conflicting Requirements | Contradictions found inside `BRD.md` or between `BRD.md` and execution instructions. | `CNF-001`, `CNF-002`, ... |
| **`DEC-`** | Decisions Required | Specific questions requiring stakeholder/user approval before proceeding. | `DEC-001`, `DEC-002`, ... |

### Priority / Status Labels Used
- **Source Classification**: `Domain Business` (about the IT support product itself) vs. `Project / Delivery / Technical` (about how the project is built, documented, tested, or learned).
- **Readiness**: `Defined`, `Partially Defined`, `Candidate — Needs Definition`, `Missing`.

---

## 1. Business Problem

| Field | Analysis |
| :--- | :--- |
| **Explicitly Stated Business Problem** | **Not stated.** `BRD.md` does not describe a current operational pain point, existing IT support bottleneck, ticket volume, resolution delays, manual triage burden, or organizational problem being solved. |
| **Implied Domain Context** | Line 5 states: *"I am building an Employee IT Support Ticket Management System."* This implies a software system to manage employee IT support tickets, but **why** it is needed (the business problem) is undocumented. |
| **Explicitly Stated Personal / Learning Need** | Lines 267–269 state: *"My goal is to learn professional AI-assisted software development, not merely receive generated code. Explain important architectural and implementation decisions in beginner-friendly language."* |
| **Cross-Reference** | See [`GAP-002`](#gap-missing-requirements) and [`DEC-001`](#decisions-requiring-approval). |

---

## 2. Business Objectives

No measurable organizational business objectives, KPIs, or target outcomes (e.g., reducing Mean Time to Resolve, SLA compliance rate, deflection rate, or ticket backlog reduction) are stated in `BRD.md`.

The only explicitly stated objectives are **project delivery and learning objectives**:

| ID | Objective | Category | Source Reference | Measurability |
| :--- | :--- | :--- | :--- | :--- |
| OBJ-01 | Build an Employee IT Support Ticket Management System using a local-only Python/Streamlit/SQLite3/Pydantic/Ollama stack. | Product Delivery | Preamble (L5), Sec. 2 (L26–L39) | Qualitative — no product success metrics defined |
| OBJ-02 | Produce structured, consistent software engineering documentation covering requirements, architecture, database, API/interfaces, testing, templates, and project tracking. | Delivery Governance | Sec. 3 (L41–L76) | Checkable via file/artifact completion |
| OBJ-03 | Establish concise, modular persistent Antigravity instructions (`AGENTS.md`, rules, and skills) using progressive disclosure to reduce token consumption. | Tooling / Efficiency | Sec. 4 (L78–L121) | Partially measurable (structure exists; no token threshold given) |
| OBJ-04 | Integrate local AI assistance (Ollama + Llama) safely without bypassing business rules/permissions or breaking core functionality if offline. | Technical / AI Safety | Sec. 8 (L160–L175) | Checkable via tests & manual verification |
| OBJ-05 | Follow a disciplined 12-phase, test-driven, approval-gated development workflow so the requester learns professional AI-assisted software development. | Learning / Process | Sec. 10–12 (L194–L269) | Checkable via phase gates and explanations |

> [!WARNING]
> **Missing Business KPIs:** No quantitative business objectives (target ticket volume, response times, user adoption, cost savings, or error reduction targets) exist in `BRD.md`. See `GAP-002`.

---

## 3. Project Scope

Based strictly on `BRD.md`, the project scope encompasses **designing, documenting, building, testing, and explaining** a locally runnable **Employee IT Support Ticket Management System** augmented by a local LLM (Ollama + Llama), delivered across **12 sequential phases**:

1. **Phase 1**: BRD analysis *(current phase)*
2. **Phase 2**: FRD preparation
3. **Phase 3**: Use case documentation
4. **Phase 4**: Architecture design
5. **Phase 5**: Database design
6. **Phase 6**: Persistent Antigravity instructions (`AGENTS.md`, `.agents/rules/`, `.agents/skills/`)
7. **Phase 7**: Project folder creation
8. **Phase 8**: Backend implementation
9. **Phase 9**: Streamlit frontend
10. **Phase 10**: Ollama integration
11. **Phase 11**: Testing and bug fixing
12. **Phase 12**: Final documentation

**Scope Boundaries:**
- **Included domain scope**: Only high-level references to user input, tickets (creation & updates), comments, roles/permissions, and AI-assisted ticket classification, priority recommendation, summarization, and response suggestions (Sec. 7–9).
- **Missing scope details**: Exact workflows, screens, ticket states, authentication, admin features, reporting, SLA tracking, and notification channels are **not defined**. See `GAP-003` through `GAP-018`.

---

## 4. In-Scope and Out-of-Scope Features

### 4.1 Explicitly In-Scope (from `BRD.md`)

| Area | In-Scope Item | Source Reference | Notes |
| :--- | :--- | :--- | :--- |
| Application Domain | Employee IT Support Ticket Management System | Preamble (L5) | High-level system name only |
| Core Data Operations (implied via Pydantic) | User input handling, ticket creation, ticket updates, comments | Sec. 7 (L151–L156) | Exact fields and workflows not yet defined |
| AI Assistance | Ticket classification | Sec. 8 (L164) | Local Ollama + Llama model |
| AI Assistance | Priority recommendations | Sec. 8 (L165) | Local Ollama + Llama model |
| AI Assistance | Ticket summarization | Sec. 8 (L166) | Local Ollama + Llama model |
| AI Assistance | Response suggestions | Sec. 8 (L167) | Local Ollama + Llama model |
| AI Safety & Resilience | AI response validation via Pydantic; business rule & role permission enforcement; graceful continuation when Ollama is unavailable | Sec. 7 (L157), Sec. 8 (L171–L175) | Exact fallback UX not specified |
| Access Control | Role permissions (tested & respected by AI) | Sec. 8 (L173), Sec. 9 (L188) | Specific roles not named |
| Architecture & Storage | Modular architecture (7 separated layers) + normalized SQLite3 database with parameterized SQL & schema initialization/management | Sec. 5 (L125–L137), Sec. 6 (L141–L147) | Entities & migrations strategy not defined |
| Configuration | Environment variables for configuration; Pydantic configuration validation where appropriate | Sec. 2 (L39), Sec. 7 (L158) | Variable names not listed |
| Testing | Automated `pytest` suite (unit, integration, DB, Pydantic validation, mocked AI, role/permission tests) mapped to FRD | Sec. 9 (L179–L192) | Coverage target % not specified |
| Documentation | Full `docs/` suite (requirements, architecture, database, api, testing, templates, project) | Sec. 3 (L43–L76) | Note `API_ENDPOINTS.md` conflict (`CNF-001`) |
| AI Context Tooling | `AGENTS.md`, 7 modular rules under `.agents/rules/`, 6 skills under `.agents/skills/` | Sec. 4 (L80–L110) | Must follow supported Antigravity conventions |
| Process & Learning | 12-phase delivery, approval gate before coding, per-phase reporting, beginner-friendly explanations | Sec. 10–12 (L194–L269) | Applies throughout project |

### 4.2 Explicitly Out-of-Scope (from `BRD.md`)

| Out-of-Scope Item | Source Reference | Rationale Stated |
| :--- | :--- | :--- |
| FastAPI | Sec. 2 (L35) | Explicitly prohibited |
| Django | Sec. 2 (L35) | Explicitly prohibited |
| PostgreSQL | Sec. 2 (L35) | Explicitly prohibited |
| MongoDB | Sec. 2 (L35) | Explicitly prohibited |
| External paid AI APIs | Sec. 2 (L35) | Explicitly prohibited |
| Non-`sqlite3` database drivers / engines (implied by "Use Python's built-in sqlite3 module") | Sec. 2 (L37) | Must use built-in `sqlite3` |
| Monolithic single-file application (`app.py` containing all logic) | Sec. 5 (L137), Sec. 11 (L224) | Explicitly prohibited |
| Application coding before design documents are reviewed and approved | Sec. 12 (L259–L265) | Out of scope until explicit approval |

### 4.3 Unspecified Scope (Neither Included Nor Excluded — Needs Decision)

The following typical IT support features are **not mentioned** anywhere in `BRD.md` and must **not** be assumed in-scope without confirmation:
- Authentication (login/logout, passwords, SSO/Active Directory)
- User registration / user management UI
- Ticket assignment, reassignment, and escalation workflows
- SLA timers, due dates, breach alerts, and business-hours calendars
- Email / Slack / Teams / in-app notifications
- File attachments / screenshots on tickets or comments
- Search, filtering, sorting, pagination
- Dashboards, analytics, charts, CSV/PDF exports
- Knowledge base / self-service FAQ / chatbot
- Ticket archival, soft delete, or audit history UI
- Internal agent-only notes vs. employee-visible comments

---

## 5. Stakeholders

Only **two** stakeholders are directly evidenced by `BRD.md`. All typical enterprise IT support stakeholders are **missing** and must be confirmed.

| Stakeholder | Evidence in `BRD.md` | Role / Interest | Status |
| :--- | :--- | :--- | :--- |
| **Project Owner / Learner / Requester** ("I", "My") | Preamble (L5), Sec. 12 (L265, L267) | Sponsors the project, reviews/approves design documents before coding, learns professional AI-assisted software development. | Explicitly Evidenced |
| **AI Assistant / Development Team** ("You") | Preamble (L3), Sec. 1–12 | Acts as Senior Software Architect, Business Analyst, Python Developer, QA Engineer, and Technical Documentation Specialist. | Explicitly Evidenced |
| **Employees** (implied) | Preamble (L5): *"Employee IT Support Ticket Management System"* | Referenced in the system title; exact needs/workflows not stated. | Implied — Needs Confirmation |
| **IT Support Staff / Agents / Technicians** | **Not mentioned** | Typical stakeholders for a ticket system, but absent from `BRD.md`. | Missing (`GAP-003`) |
| **IT Manager / Team Lead / Admin** | **Not mentioned** | Typical governance, SLA, and admin stakeholders, but absent from `BRD.md`. | Missing (`GAP-003`) |
| **Security / Compliance Officer** | **Not mentioned** | Relevant to data privacy, auth, local AI policy — absent from `BRD.md`. | Missing (`GAP-003`) |

---

## 6. User Roles

> [!CAUTION]
> **Critical Gap:** `BRD.md` explicitly requires role permission enforcement (`Sec. 8, L173`) and role and permission tests (`Sec. 9, L188`), **but does not name or define a single user role or permission matrix.**

| Role Name | Mentioned in `BRD.md`? | Permissions Defined? | Status |
| :--- | :--- | :--- | :--- |
| **Employee** (inferred from system title only) | Title word *"Employee"* only (L5) | **No** | Unconfirmed / Missing (`GAP-003`) |
| **IT Support Agent / Technician** | **No** | **No** | Missing (`GAP-003`) |
| **Administrator / IT Manager** | **No** | **No** | Missing (`GAP-003`) |
| **Any Other Roles (e.g., Approver, Auditor, Read-Only)** | **No** | **No** | Missing (`GAP-003`) |

*Action Required:* Do **not** invent roles or permissions in the FRD or database schema until stakeholders approve `DEC-002`.

---

## 7. Business Requirements (Extracted Source Requirements)

Every requirement below is traced strictly to [`docs/requirements/BRD.md`](../requirements/BRD.md). Because the source file is titled `MASTER PROJECT DEVELOPMENT PROMPT`, 22 of the 23 extracted requirements are **Project / Delivery / Technical / Learning requirements**, and only `BR-001` names the target business domain.

| ID | Requirement Statement | Classification | Priority (per source) | Source Ref | Readiness |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BR-001** | Build an Employee IT Support Ticket Management System. | Domain Business | Must (core goal) | Preamble (L5) | Partially Defined (title only; domain details missing) |
| **BR-002** | Treat `docs/requirements/BRD.md` as the primary source of business requirements and do not invent business requirements. | Project / Governance | Must | Sec. 1 (L13–L17) | Defined |
| **BR-003** | When requirements are unclear, document the ambiguity, record assumptions separately, and identify decisions requiring approval. | Project / Governance | Must | Sec. 1 (L19–L22) | Defined |
| **BR-004** | Build the system exclusively using Python, Pydantic, Streamlit, SQLite3, Ollama, and a Llama model. | Technical | Must | Sec. 2 (L26–L33) | Partially Defined (versions & Llama variant unspecified) |
| **BR-005** | Exclude FastAPI, Django, PostgreSQL, MongoDB, and external paid AI APIs from the technology stack. | Technical | Must | Sec. 2 (L35) | Defined |
| **BR-006** | Use Python's built-in `sqlite3` module for database access. | Technical | Must | Sec. 2 (L37) | Defined |
| **BR-007** | Use environment variables for application configuration. | Technical | Must | Sec. 2 (L39) | Partially Defined (variable names & defaults missing) |
| **BR-008** | Create the required project documentation hierarchy under `docs/` covering `requirements/`, `architecture/`, `database/`, `api/`, `testing/`, `templates/`, and `project/`. | Delivery / Documentation | Must | Sec. 3 (L41–L76) | Partially Defined (`API_ENDPOINTS.md` conflicts — `CNF-001`) |
| **BR-009** | Create Antigravity persistent context (`AGENTS.md`, 7 files under `.agents/rules/`, 6 `SKILL.md` files under `.agents/skills/`) following supported Antigravity conventions and progressive disclosure to minimize token consumption. | Delivery / Tooling | Must | Sec. 4 (L78–L121) | Defined (contents pending Phase 6) |
| **BR-010** | Follow a modular architecture separating Streamlit presentation, Pydantic schemas, business services, database repositories, SQLite configuration, Ollama integration, and utility functions; do not place all logic inside `app.py`. | Technical / Architecture | Must | Sec. 5 (L123–L137) | Defined |
| **BR-011** | Implement a normalized SQLite database with identified entities, primary keys, foreign keys, constraints, relationships, parameterized SQL, initialization, and appropriate schema management. | Technical / Database | Must | Sec. 6 (L139–L147) | Partially Defined (entities & fields depend on missing domain BRD) |
| **BR-012** | Use Pydantic models for user input, ticket creation, ticket updates, comments, AI response validation, and application configuration where appropriate. | Technical / Validation | Must | Sec. 7 (L149–L158) | Partially Defined (model schemas depend on missing domain fields) |
| **BR-013** | Integrate Ollama with a locally installed Llama model to provide ticket classification, priority recommendations, ticket summarization, and response suggestions. | Technical / AI | Must ("should include") | Sec. 8 (L160–L169) | Partially Defined (categories, priority scale, UX unspecified) |
| **BR-014** | Validate all AI responses before using them in the application. | Technical / AI Safety | Must | Sec. 8 (L171) | Defined |
| **BR-015** | Ensure AI functionality never bypasses business rules or role permissions. | Technical / AI Safety | Must | Sec. 8 (L173) | Partially Defined (rules & roles missing — `GAP-003`, `GAP-005`) |
| **BR-016** | Ensure normal (non-AI) application functions continue operating if Ollama is unavailable. | Technical / Resilience | Must | Sec. 8 (L175) | Defined (exact fallback UX TBD) |
| **BR-017** | Use `pytest` to create unit tests, integration tests, database tests, Pydantic validation tests, AI integration tests using mocked responses, and role and permission tests. | Quality / Testing | Must | Sec. 9 (L177–L188) | Partially Defined (coverage target & role matrix missing) |
| **BR-018** | Map automated tests to functional requirements, and never claim a test passed unless it was actually executed successfully. | Quality / Governance | Must | Sec. 9 (L190–L192) | Defined |
| **BR-019** | Execute the project through the 12 defined sequential phases (Phase 1 BRD analysis through Phase 12 Final documentation). | Project / Process | Must | Sec. 10 (L194–L220) | Defined |
| **BR-020** | Implement module by module (never one large file), following the 8-step feature execution cycle (read FRD → read UC → check architecture → check DB design → implement → write tests → run tests → update docs), and provide the 6-item phase completion report after every phase. | Project / Process | Must | Sec. 11 (L222–L245) | Defined |
| **BR-021** | Do not silently change approved requirements; maintain consistency between requirements, code, database, and documentation. | Project / Governance | Must | Sec. 11 (L247–L249) | Defined |
| **BR-022** | Do not start application coding until design documents have been generated and reviewed, and wait for explicit user approval before proceeding to application implementation. | Project / Governance | Must | Sec. 12 (L259–L265) | Defined |
| **BR-023** | Support the user's goal of learning professional AI-assisted software development by explaining important architectural and implementation decisions in beginner-friendly language. | Learning / Communication | Must | Sec. 12 (L267–L269) | Defined |

---

## 8. Business Rules

> [!WARNING]
> **Zero domain-specific IT support business rules** (such as ticket status transitions, escalation thresholds, SLA formulas, who may view/edit/close tickets, priority calculation matrices, or duplicate-ticket policies) are defined in `BRD.md`. See `GAP-005` through `GAP-011`.

The rules explicitly stated in `BRD.md` are **governance, engineering, AI-safety, and delivery rules**:

| Rule ID | Rule Statement | Type | Source Ref | Related `BR` |
| :--- | :--- | :--- | :--- | :--- |
| **RULE-001** | Do not invent business requirements that are not in the BRD. | Governance | Sec. 1 (L17) | BR-002 |
| **RULE-002** | Unclear items must be documented as ambiguities, assumptions must be recorded separately, and unresolved choices must be flagged for approval. | Governance | Sec. 1 (L19–L22) | BR-003 |
| **RULE-003** | Only approved technologies (Python, Pydantic, Streamlit, SQLite3, Ollama, Llama) may be used; prohibited tools (FastAPI, Django, PostgreSQL, MongoDB, external paid AI APIs) must not be introduced. | Technology Policy | Sec. 2 (L26–L35) | BR-004, BR-005 |
| **RULE-004** | All database queries must use parameterized SQL via Python's built-in `sqlite3` module. | Data Security / Integrity | Sec. 2 (L37), Sec. 6 (L145) | BR-006, BR-011 |
| **RULE-005** | AI outputs must be validated (with Pydantic) before being used by the application. | AI Safety | Sec. 7 (L157), Sec. 8 (L171) | BR-012, BR-014 |
| **RULE-006** | AI must never bypass business rules or role permissions. | AI Safety / Access Control | Sec. 8 (L173) | BR-015 |
| **RULE-007** | Unavailability of Ollama must not block normal (non-AI) application functions. | Operational Resilience | Sec. 8 (L175) | BR-016 |
| **RULE-008** | Automated AI integration tests must use mocked responses rather than requiring live Ollama calls. | Testing Policy | Sec. 9 (L186) | BR-017 |
| **RULE-009** | A test must never be reported as passed unless it was actually executed successfully. | QA Integrity | Sec. 9 (L192) | BR-018 |
| **RULE-010** | All application logic must not be placed inside `app.py`; development must proceed module by module rather than generating the entire app in one large file. | Architecture Policy | Sec. 5 (L137), Sec. 11 (L224–L226) | BR-010, BR-020 |
| **RULE-011** | Every feature must follow the 8-step order: read FRD → read UC → check architecture → check DB design → implement → write tests → run tests → update documentation. | Delivery Process | Sec. 11 (L228–L236) | BR-020 |
| **RULE-012** | Approved requirements must never be changed silently; requirements, code, database, and docs must stay consistent. | Change Control | Sec. 11 (L247–L249) | BR-021 |
| **RULE-013** | Application coding must not begin until design documents are reviewed and user approval is given. | Phase Gate | Sec. 12 (L259–L265) | BR-022 |

---

## 9. Functional Requirements Candidates

`BRD.md` contains **no formally written functional requirements**. However, Sections 7, 8, and 9 explicitly reference capabilities that serve as **candidates** to be confirmed, clarified, and formalized during Phase 2 (`docs/requirements/FRD.md`):

| Candidate ID | Candidate Functional Capability | Basis / Evidence in `BRD.md` | Related `BR` | Status | Open Questions |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FRC-001** | Validate and accept user input via Pydantic schemas | Sec. 7 (L153): *"User input"* | BR-012 | Candidate — Needs Definition | What user inputs exist (login, profile, filters, forms)? |
| **FRC-002** | Create IT support tickets | Sec. 7 (L154): *"Ticket creation"* | BR-001, BR-012 | Candidate — Needs Definition | Required/optional fields, ticket ID format, initial status, creator identity? |
| **FRC-003** | Update existing IT support tickets | Sec. 7 (L155): *"Ticket updates"* | BR-001, BR-012 | Candidate — Needs Definition | Which fields are editable, by whom, and what status transitions are allowed? |
| **FRC-004** | Add comments to tickets | Sec. 7 (L156): *"Comments"* | BR-001, BR-012 | Candidate — Needs Definition | Public vs. internal notes? Edit/delete allowed? Timestamp/author rules? |
| **FRC-005** | Classify tickets using local AI (Ollama + Llama) | Sec. 8 (L164): *"Ticket classification"* | BR-013, BR-014 | Candidate — Needs Definition | What category list? Auto-assign or suggestion for human approval? |
| **FRC-006** | Recommend ticket priority using local AI (Ollama + Llama) | Sec. 8 (L165): *"Priority recommendations"* | BR-013, BR-014 | Candidate — Needs Definition | What priority scale (e.g., Low/Med/High/Critical)? Can AI override manual priority? |
| **FRC-007** | Summarize tickets using local AI (Ollama + Llama) | Sec. 8 (L166): *"Ticket summarization"* | BR-013, BR-014 | Candidate — Needs Definition | Triggered on demand or automatically? Include comments? Max summary length? |
| **FRC-008** | Suggest ticket responses using local AI (Ollama + Llama) | Sec. 8 (L167): *"Response suggestions"* | BR-013, BR-014 | Candidate — Needs Definition | Who can request/view suggestions? Draft-only vs. one-click post? |
| **FRC-009** | Gracefully handle Ollama unavailability while keeping core ticket functions operational | Sec. 8 (L175): *"Normal application functions must continue if Ollama is unavailable."* | BR-016 | Candidate — Needs Definition | Exact error/status banner, timeout duration, retry mechanism? |
| **FRC-010** | Enforce role-based permissions across application actions and AI features | Sec. 8 (L173), Sec. 9 (L188) | BR-015, BR-017 | Candidate — Needs Definition | What roles exist and how is the active user authenticated/identified? |

> [!NOTE]
> Capabilities like **authentication/login**, **ticket viewing/listing**, **search/filtering**, **ticket assignment**, **ticket closure**, **notifications**, and **dashboards** are **intentionally NOT listed** as confirmed requirements because they are not explicitly mentioned in `BRD.md`. They are tracked under [`GAP-004` through `GAP-013`](#gap-missing-requirements).

---

## 10. Non-Functional Requirements

All non-functional requirements extracted from `BRD.md` are **qualitative** — none include numeric thresholds or measurable SLAs (see `GAP-018`).

| NFR ID | Category | Requirement | Source Ref | Numeric Target? |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-001** | Modularity / Architecture | Codebase must be separated into distinct layers: Streamlit presentation, Pydantic schemas, business services, database repositories, SQLite configuration, Ollama integration, and utility functions. | Sec. 5 (L125–L137) | No |
| **NFR-002** | Configurability | Application settings must be externalized via environment variables (and validated with Pydantic where appropriate). | Sec. 2 (L39), Sec. 7 (L158) | No |
| **NFR-003** | Data Integrity & Security | Database must be normalized with PK/FK/constraints and use parameterized SQL to prevent SQL injection and maintain integrity. | Sec. 6 (L141–L145) | No |
| **NFR-004** | Reliability / Validation | All structured inputs and AI responses must pass Pydantic schema validation before use. | Sec. 7 (L151–L158), Sec. 8 (L171) | No |
| **NFR-005** | Resilience / Fault Tolerance | Core non-AI ticket operations must remain functional if the Ollama service is unavailable. | Sec. 8 (L175) | No |
| **NFR-006** | Privacy / Cost / Sovereignty | AI must run locally via Ollama with a local Llama model; no external paid AI APIs may be used. | Sec. 2 (L31–L35), Sec. 8 (L162) | No |
| **NFR-007** | AI Safety / Authorization | AI outputs must never bypass business rules or role-based access permissions. | Sec. 8 (L173) | No |
| **NFR-008** | Maintainability & Traceability | Requirements, code, database, tests, and documentation must remain consistent; tests must map to FRD requirements. | Sec. 9 (L190), Sec. 11 (L249) | No |
| **NFR-009** | Testability | Components must support automated testing via `pytest`, including mocked AI responses for deterministic tests without live LLM execution. | Sec. 9 (L179–L188) | No |
| **NFR-010** | Context / Token Efficiency | Antigravity persistent context (`AGENTS.md` + rules + skills) must remain concise and use progressive disclosure to reduce unnecessary token consumption. | Sec. 4 (L112–L121) | No |

*Explicitly Missing NFR Categories:* Performance/latency (UI and AI response timeouts), concurrent users / SQLite write-locking behavior, backup/recovery, accessibility, logging/monitoring, password/secret security, and browser/OS compatibility (`GAP-018`).

---

## 11. Assumptions

Per `BR-003` (`Sec. 1, L21`), assumptions are recorded **separately from requirements** and must be confirmed by the stakeholder before Phase 2.

| ID | Assumption | Basis | Risk if False |
| :--- | :--- | :--- | :--- |
| **ASM-001** | The requester wants to build an **Employee IT Support Ticket Management System** even though the file at `docs/requirements/BRD.md` currently holds a master development prompt rather than a filled-out business BRD. | Preamble (L5) + filename `docs/requirements/BRD.md` | High — building the wrong domain scope if a separate BRD exists elsewhere. |
| **ASM-002** | The application runs locally on a single developer/demo machine with Python, Streamlit, SQLite3, and Ollama installed. | Sec. 2 (L26–L39), Sec. 8 (L162) | Medium — multi-user network deployment changes SQLite concurrency and auth needs. |
| **ASM-003** | The user already has (or can install) Ollama and download a suitable local Llama model compatible with their hardware. | Sec. 8 (L162): *"locally installed Llama model"* | Medium — Phase 10 live verification requires it. |
| **ASM-004** | The workspace is used inside Google Antigravity, which supports `AGENTS.md`, `.agents/rules/`, and `.agents/skills/*/SKILL.md`. | Sec. 4 (L78–L121) | Low — conventions can be verified against Antigravity docs in Phase 6. |
| **ASM-005** | Only one-user-at-a-time or low-concurrency usage is intended, given SQLite3 is mandated as the sole database. | Sec. 2 (L30, L37) | Medium — high write concurrency can cause SQLite lock errors. |
| **ASM-006** | The project is primarily an educational / portfolio / learning build, not an immediate enterprise production rollout with SSO, SOC2, or HA requirements. | Sec. 12 (L267): *"My goal is to learn professional AI-assisted software development"* | High — if intended for real enterprise employees, security/compliance requirements expand dramatically. |
| **ASM-007** | AI features are assistive (suggestions/recommendations reviewed by users) rather than autonomous actions, though this is not explicitly confirmed. | Sec. 8 (L165, L167, L173) — wording *"recommendations"* / *"suggestions"* | High — autonomous AI changes require stricter guardrails and approval rules. |
| **ASM-008** | A `docs/analysis/` folder is acceptable alongside the folders listed in `BRD.md` Section 3 (as instructed by Prompt 01). | Prompt 01 request vs. `BRD.md` Sec. 3 (L43–L76) | Low — folder layout consistency check needed (`CNF-004`). |

---

## 12. Dependencies

| ID | Dependency | Type | Source Ref | Impact if Unavailable |
| :--- | :--- | :--- | :--- | :--- |
| **DEP-001** | Python runtime (version unspecified — see `AMB-004`) | Technical / Runtime | Sec. 2 (L28) | Cannot run or test the application |
| **DEP-002** | `pydantic` library (v1 vs v2 unspecified — see `AMB-004`) | Technical / Library | Sec. 2 (L29), Sec. 7 | Input, ticket, config, and AI validation blocked |
| **DEP-003** | `streamlit` library | Technical / Library | Sec. 2 (L30), Sec. 5, Phase 9 | Frontend UI blocked |
| **DEP-004** | Python built-in `sqlite3` module & local filesystem write access | Technical / Built-in | Sec. 2 (L31, L37), Sec. 6 | Database persistence blocked |
| **DEP-005** | Local **Ollama** server/CLI and a locally downloaded **Llama** model (exact tag/size unspecified — see `AMB-005`) | Technical / External Local Service | Sec. 2 (L32–L33), Sec. 8 | Live AI features unavailable (app must degrade gracefully per `BR-016`) |
| **DEP-006** | Antigravity customization conventions for `AGENTS.md`, `.agents/rules/`, and `.agents/skills/` | Tooling / Platform | Sec. 4 (L121) | Context files might not load as expected |
| **DEP-007** | Python HTTP client or `ollama` Python package to communicate with Ollama | Technical / Integration | Sec. 8 (L162) | Need confirmation whether stdlib (`urllib`), `requests`/`httpx`, or `ollama` SDK is permitted (`AMB-006`) |
| **DEP-008** | `pytest` (and likely mocking utilities) | Technical / Testing | Sec. 9 (L179–L186) | Automated test execution blocked |
| **DEP-009** | **Stakeholder Business Requirements & Design Approval** | Organizational / Process | Sec. 1 (L22), Sec. 12 (L265) | **Blocks Phase 2 (FRD) accuracy and Phase 7–10 coding** |

---

## 13. Constraints

| ID | Constraint | Category | Source Ref |
| :--- | :--- | :--- | :--- |
| **CON-001** | Allowed tech stack is strictly limited to Python, Pydantic, Streamlit, SQLite3, Ollama, and a Llama model. | Technology | Sec. 2 (L26–L33) |
| **CON-002** | FastAPI, Django, PostgreSQL, MongoDB, and external paid AI APIs are strictly forbidden. | Technology | Sec. 2 (L35) |
| **CON-003** | Must use Python's built-in `sqlite3` module (no external DB engines or unapproved ORMs unless clarified — see `AMB-007`). | Technology / Database | Sec. 2 (L37) |
| **CON-004** | Configuration must use environment variables. | Configuration | Sec. 2 (L39) |
| **CON-005** | Must not put all application logic inside `app.py` (must use modular layered architecture). | Architecture | Sec. 5 (L137) |
| **CON-006** | Must execute sequentially across the 12 defined phases. | Schedule / Process | Sec. 10 (L194–L220) |
| **CON-007** | Must build module by module — never generate the entire application in one large file. | Process | Sec. 11 (L224–L226) |
| **CON-008** | No application coding may start until design documents are completed, reviewed, and explicitly approved by the user. | Governance / Gate | Sec. 12 (L259–L265) |

---

## 14. Acceptance Criteria

> [!WARNING]
> **Missing Product Acceptance Criteria:** `BRD.md` defines **zero end-user business acceptance criteria** (e.g., Given/When/Then criteria for creating, updating, routing, commenting on, or closing a ticket, or acceptable AI classification accuracy). Only **project delivery, technical, and quality-gate criteria** can be derived from `BRD.md`.

| AC ID | Acceptance Criterion (Verifiable) | Related `BR` | Type |
| :--- | :--- | :--- | :--- |
| **AC-001** | Only approved technologies (Python, Pydantic, Streamlit, built-in `sqlite3`, Ollama, Llama) appear in the project code/dependencies; none of FastAPI, Django, PostgreSQL, MongoDB, or paid AI APIs are used. | BR-004, BR-005, BR-006 | Technical |
| **AC-002** | Application configuration (such as DB path, Ollama host/model, etc.) is read from environment variables and not hard-coded. | BR-007 | Technical |
| **AC-003** | All required files listed in `BRD.md` Section 3 exist under `docs/` (once `CNF-001` regarding `API_ENDPOINTS.md` is resolved). | BR-008 | Documentation |
| **AC-004** | `AGENTS.md`, all 7 files under `.agents/rules/`, and all 6 `SKILL.md` files under `.agents/skills/` exist, use supported Antigravity conventions, and keep `AGENTS.md` concise without duplicating large docs. | BR-009 | Tooling |
| **AC-005** | Application code is cleanly separated into presentation, schemas, services, repositories, SQLite config, Ollama integration, and utilities (logic is not consolidated in `app.py`). | BR-010 | Architecture |
| **AC-006** | SQLite database is normalized with PKs, FKs, constraints, schema initialization/management, and parameterized SQL queries across all repositories. | BR-011 | Database |
| **AC-007** | Pydantic models validate user input, ticket creation, ticket updates, comments, AI responses, and applicable configuration. | BR-012, BR-014 | Validation |
| **AC-008** | With Ollama mocked/unavailable, core non-AI application functionality continues without crashing, and all 4 AI capabilities (classification, priority recommendation, summarization, response suggestion) are implemented behind validation and permission checks. | BR-013–BR-016 | AI & Resilience |
| **AC-009** | `pytest` executes successfully covering unit, integration, DB, Pydantic validation, mocked AI, and role/permission tests mapped to FRD requirements; no unexecuted test is claimed as passed. | BR-017, BR-018 | QA |
| **AC-010** | Each phase concludes with the 6-item summary report (files created, files modified, explanation, tests executed, test results, remaining tasks), beginner-friendly explanations are provided, and coding waits for explicit user approval after design review. | BR-019–BR-023 | Process |

---

## GAP: Missing Requirements

The following **18 gaps** represent critical business and technical requirements normally expected in a BRD that are **completely absent** from [`docs/requirements/BRD.md`](../requirements/BRD.md):

| Gap ID | Missing Area | What Is Missing | Severity | Impact on Next Phases |
| :--- | :--- | :--- | :--- | :--- |
| **GAP-001** | Actual Business Requirements Document | `BRD.md` is a Master Development Prompt, not a domain BRD. | **Critical** | Entire downstream FRD, UC, DB, and test suite lack domain truth. |
| **GAP-002** | Business Problem & Measurable KPIs | Why this system is being built and how business success is measured. | **High** | Cannot validate whether the built solution solves the real problem. |
| **GAP-003** | User Roles, Stakeholders & Permission Matrix | Role names (e.g., Employee, IT Agent, Admin), counts, and exact CRUD/AI permissions per role. | **Critical** | Blocks `BR-015`, `BR-017`, `FRC-010`, DB user/role model, and authorization tests. |
| **GAP-004** | Authentication & Session Management | Login/logout mechanism, password storage/hashing, user creation/seeding, password reset, SSO, or simple role-switcher for demo. | **Critical** | Blocks security design, DB schema, and Streamlit session flow. |
| **GAP-005** | Ticket Lifecycle & Status Transitions | Valid statuses (e.g., Open, In Progress, Resolved, Closed, Reopened?), allowed transitions, who triggers each transition, reopen rules. | **Critical** | Blocks business rules, service layer validation, and DB constraints. |
| **GAP-006** | Ticket Data Model & Fields | Required/optional fields (title, description, category, subcategory, priority, assignee, department, contact info, timestamps, ticket number format). | **Critical** | Blocks Pydantic models (`BR-012`), FRD, and SQLite schema (`BR-011`). |
| **GAP-007** | Priority Levels & SLA Policy | Priority scale, definitions/criteria, target response/resolution times, escalation rules, business-hours rules. | **High** | Blocks AI priority recommendations (`FRC-006`) and reporting/alerts. |
| **GAP-008** | Ticket Category Taxonomy | Valid categories/subcategories (e.g., Hardware, Software, Network, Access, Email). | **High** | Blocks AI ticket classification (`FRC-005`) validation schema (`BR-014`). |
| **GAP-009** | Assignment, Routing & Escalation Rules | Manual vs. queue vs. automatic assignment, reassignment history, escalation workflow. | **Medium** | Blocks agent workflows and ticket update rules. |
| **GAP-010** | Comment Rules & Internal Notes | Whether comments support internal (agent-only) vs. public (employee-visible) visibility, editing/deleting, max length, ordering. | **Medium** | Blocks `FRC-004`, DB `comments` table, and permissions. |
| **GAP-011** | Deletion, Archival & Audit Trail | Hard delete vs. soft delete/cancel, edit history/audit log requirements (who changed what and when), data retention. | **Medium** | Blocks DB schema and compliance design. |
| **GAP-012** | Ticket Viewing, Search, Filter & Sorting | List views, filters (status, priority, category, assignee, date), keyword search, sorting, pagination. | **High** | Needed for any usable ticket system UI. |
| **GAP-013** | Attachments, Notifications & Reporting | Whether file uploads, email/in-app notifications, dashboards, KPI charts, or data export (CSV/PDF) are required. | **Medium** | Major scope/effort driver; affects storage and UI design. |
| **GAP-014** | AI Behavior & Human-in-the-Loop Rules | Auto-apply vs. suggest-only, user override behavior, prompt-injection safeguards, confidence display, persistence of AI outputs, fallback messaging, PII handling. | **High** | Blocks Phase 4 architecture, Phase 5 DB design, and Phase 10 AI integration. |
| **GAP-015** | Environment Variable Catalog | Exact env var names, required vs. optional flags, defaults, `.env` file support (and whether `python-dotenv` is allowed). | **Medium** | Blocks `BR-007` and config schema. |
| **GAP-016** | Seed Data / Initial Admin Bootstrap | Whether sample tickets/users/categories should be pre-loaded on first run for learning/demo purposes. | **Low** | Helpful for learning & QA demos. |
| **GAP-017** | Business / Functional Acceptance Criteria | Given/When/Then criteria for each user-facing feature and ticket workflow. | **High** | Blocks Phase 11 QA sign-off and test design. |
| **GAP-018** | Quantitative NFRs & Operational Specs | Performance/latency targets, AI timeout values, expected concurrent users, ticket volume, OS/Python version, backup/recovery, accessibility, logging format. | **Medium** | Blocks NFR validation and deployment planning. |

---

## AMB: Ambiguous Requirements

| Amb ID | Location in `BRD.md` | Exact / Referenced Text | Ambiguity | Possible Interpretations |
| :--- | :--- | :--- | :--- | :--- |
| **AMB-001** | Preamble (L5) | *"Employee IT Support Ticket Management System"* | Does not specify if it is single-department demo, small business internal app, or enterprise multi-site system. | (A) Local learning/demo app; (B) Small internal team tool; (C) Enterprise app. |
| **AMB-002** | Sec. 3 (L64) | `docs/api/API_ENDPOINTS.md` | Unclear what "API endpoints" means in a Streamlit-only app with no REST framework. | (A) Internal Python service/repository contracts; (B) Ollama HTTP endpoint notes; (C) Leftover doc template item to omit/rename. |
| **AMB-003** | Sec. 3 (L47) | `BRD.md` under required documentation to create | Unclear whether `BRD.md` is already complete as-is or expected to be replaced with a proper domain BRD. | (A) Keep existing file untouched; (B) Author a separate business BRD (e.g., `BUSINESS_BRD.md`) after user input. |
| **AMB-004** | Sec. 2 (L28–L29) | *"Python"*, *"Pydantic"* | No minimum/maximum versions specified (e.g., Python 3.10–3.12+, Pydantic v2 vs. v1 APIs differ significantly). | (A) Latest installed Python + Pydantic v2; (B) Specific pinned versions. |
| **AMB-005** | Sec. 2 (L33), Sec. 8 (L162) | *"Llama model"*, *"locally installed Llama model"* | Exact model tag and parameter size not specified (e.g., `llama3.2:1b`, `llama3.2:3b`, `llama3.1:8b`). | Model choice impacts accuracy, JSON formatting reliability, RAM usage, and latency. |
| **AMB-006** | Sec. 2 (L26–L39) | *"Use only: Python, Pydantic, Streamlit, SQLite3, Ollama, Llama model"* | Unclear if standard helper libraries (`python-dotenv`, `requests`/`httpx`, `ollama` SDK, `bcrypt`, `pytest`) are allowed under "Use only". | (A) Strictly stdlib + listed packages; (B) Minimal utility packages permitted (e.g., `pytest`, `httpx`, `python-dotenv`). |
| **AMB-007** | Sec. 2 (L37), Sec. 6 (L145) | *"built-in sqlite3 module"*, *"appropriate schema management"* | Unclear what schema management approach is intended (plain SQL scripts with `schema_version` table vs. custom migration runner). | (A) Idempotent `init_db()` SQL script; (B) Versioned numbered SQL migrations tracked in a metadata table. |
| **AMB-008** | Sec. 7 (L158) | *"Application configuration where appropriate"* | "Where appropriate" leaves scope open on which settings require Pydantic `BaseModel` validation (and whether `pydantic-settings` is allowed). | (A) Plain Pydantic `BaseModel` reading `os.environ`; (B) `pydantic-settings` `BaseSettings`. |
| **AMB-009** | Sec. 8 (L163) | *"AI functionality should include:"* | Uses "should" (desirable/conditional) rather than "must" (mandatory), while Phase 10 is dedicated to Ollama integration. | (A) Mandatory MVP scope; (B) Optional enhancement layer. |
| **AMB-010** | Sec. 12 (L259–L263) | *"Do not start application coding until the design documents have been generated and reviewed. After completing the initial documentation, create AGENTS.md, rules and skills."* | Unclear whether **project scaffolding** (Phase 7) and **templates** (`docs/templates/*`) belong before or after the approval gate, and whether `docs/testing/TEST_PLAN.md` is part of initial documentation. | (A) Complete Phases 1–6 docs before approval; (B) Pause for approval after Phase 1 before authoring Phase 2–6 docs. |

---

## CNF: Conflicting Requirements

| Conflict ID | Source A | Source B | Nature of Conflict | Resolution Needed |
| :--- | :--- | :--- | :--- | :--- |
| **CNF-001** | `BRD.md` Sec. 2 (L35): *"Do not introduce FastAPI, Django..."* (Streamlit-only app) | `BRD.md` Sec. 3 (L64): Required doc `docs/api/API_ENDPOINTS.md` | Streamlit does not natively expose REST API endpoints, yet an API endpoints document is required. | Clarify in `DEC-004` whether `API_ENDPOINTS.md` documents internal Python service interfaces & Ollama calls, or should be marked N/A / dropped. |
| **CNF-002** | `BRD.md` Sec. 1 (L13–L17): *"Treat the BRD as the primary source of business requirements. Do not invent business requirements."* | `BRD.md` Title (L1) & body: The file is actually a `# MASTER PROJECT DEVELOPMENT PROMPT` with almost no domain business requirements | Circular conflict: strictly obeying "do not invent" makes it impossible to produce a complete domain FRD, use cases, or DB schema from `BRD.md` alone. | Provide a true domain BRD or approve a baseline set of IT support requirements before Phase 2 (`DEC-001`). |
| **CNF-003** | `BRD.md` Sec. 12 (L253–L263): Instructs proceeding through Phase 1, then FRD, use cases, architecture, DB design, `AGENTS.md`, rules, and skills | **Current Prompt (`PROMPT 01`)**: Restricts execution strictly to Phase 1 (`BRD_ANALYSIS.md` only) | Execution scope conflict between the embedded master prompt and the current turn's phase-specific prompt. | Followed **Prompt 01** (strictly Phase 1 only; no other docs or code created). Confirm phase-by-phase execution preference going forward. |
| **CNF-004** | `BRD.md` Sec. 3 (L43–L76): Required `docs/` tree lists `requirements/`, `architecture/`, `database/`, `api/`, `testing/`, `templates/`, `project/` (no `analysis/` folder) | **Current Prompt (`PROMPT 01`)**: Requires creating `docs/analysis/BRD_ANALYSIS.md` | Minor documentation structure mismatch. | Created `docs/analysis/BRD_ANALYSIS.md` per Prompt 01; confirm whether `docs/analysis/` should be added to the official documentation map. |
| **CNF-005** | `BRD.md` Sec. 3 (L47): Lists `docs/requirements/BRD.md` under documentation to create | **Current Prompt (`PROMPT 01`)**: *"Do not modify the original BRD."* | Risk of overwriting the source prompt file if treated as a document to regenerate. | Kept `docs/requirements/BRD.md` 100% untouched. Confirm if a separate file (e.g., `BUSINESS_REQUIREMENTS.md`) should hold domain requirements later. |

---

## DEC: Decisions Requiring Approval

Before starting **Phase 2 (`docs/requirements/FRD.md`)**, please review and approve decisions on the following items:

| Decision ID | Question Requiring Approval | Recommended Analyst Option | Related IDs |
| :--- | :--- | :--- | :--- |
| **DEC-001** | Should you supply a real domain BRD for the IT Support Ticket System, or approve drafting a simple baseline MVP scope (e.g., Employee submits tickets, Agent works/resolves tickets, Admin manages users/categories) in a separate document? | **Approved (`2026-12-23`)** — Documented in [`docs/requirements/BUSINESS_REQUIREMENTS.md`](../requirements/BUSINESS_REQUIREMENTS.md); original `BRD.md` kept untouched. | GAP-001, GAP-002, CNF-002, CNF-005 |
| **DEC-002** | Which **user roles** and **permissions** should the MVP support? | **Approved (`2026-12-23`)** — Baseline roles: `Employee`, `IT Support Agent`, `Admin` with explicit permission matrix in `BUSINESS_REQUIREMENTS.md`. | GAP-003, BR-015, BR-017 |
| **DEC-003** | How should **authentication** work in this local Streamlit app? | **Approved (`2026-12-23`)** — Pre-seeded accounts + username/password login with salted `hashlib.pbkdf2_hmac` password hashes stored in SQLite (no plaintext passwords). | GAP-004 |
| **DEC-004** | What should `docs/api/API_ENDPOINTS.md` contain given no REST API framework is allowed? | **Approved (`2026-12-23`)** — Repurposed to document internal Python Service Layer interfaces and outbound Ollama HTTP API calls (noting no inbound REST API). | CNF-001, AMB-002 |
| **DEC-005** | What exact **ticket fields, statuses, priorities, and categories** are required for MVP? | **Approved (`2026-12-23`)** — Concrete baseline fields, statuses, transitions, priorities, and categories documented in `BUSINESS_REQUIREMENTS.md`. | GAP-005–GAP-008 |
| **DEC-006** | Should **comments** distinguish between public replies and internal IT-only notes, and are **attachments / notifications / dashboards** in or out of MVP? | **Approved (`2026-12-23`)** — Internal IT-only notes, search/filtering, and simple summary dashboard **in**; file attachments, email/Slack notifications, SSO, and CSV/PDF export **out**. | GAP-010, GAP-013 |
| **DEC-007** | Should **AI features** (classification, priority recommendation, summarization, response suggestion) be **assistive/human-approved** (recommended) or auto-applied? And which **exact Ollama Llama model** will be installed? | **Approved (`2026-12-23`)** — Assistive only (human accepts/edits before saving); model configurable via `OLLAMA_MODEL` env var. | GAP-014, AMB-005, ASM-007 |
| **DEC-008** | Are minimal supporting Python packages allowed (e.g., `pytest`, `httpx`/`requests` or `ollama` client, `python-dotenv`, `pydantic-settings`), and which Python & Pydantic versions are targeted? | **Approved (`2026-12-23`)** — Minimal supporting packages permitted (`pytest`, `pydantic` v2, `python-dotenv`, stdlib `urllib` or `httpx`); target Python 3.11+ (verify wheel compatibility during Phase 7 setup). | AMB-004, AMB-006, AMB-008 |
| **DEC-009** | What **schema management** strategy should SQLite use? | **Approved (`2026-12-23`)** — Idempotent versioned SQL migration files tracked in a `schema_migrations` table using built-in `sqlite3`. | AMB-007, BR-011 |
| **DEC-010** | Should `docs/analysis/` be formally added to the documentation layout, and do you prefer running **one prompt/phase at a time** (with approval after each phase)? | **Approved (`2026-12-23`)** — Yes; `docs/analysis/` added to layout and strictly phase-by-phase execution with user approval between phases. | CNF-003, CNF-004, AMB-010 |

---

## Requirement Coverage Summary

### 1. Inventory by Artifact Category

| Category | ID Range | Count | Defined | Partially Defined / Candidate | Missing / Needs Approval |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Source / Business Requirements | `BR-001`–`BR-023` | **23** | 12 | 11 | *(0 domain details complete)* |
| Stated Rules | `RULE-001`–`RULE-013` | **13** | 13 | 0 | *(0 domain business rules)* |
| Functional Requirement Candidates | `FRC-001`–`FRC-010` | **10** | 0 | 10 | 0 |
| Non-Functional Requirements | `NFR-001`–`NFR-010` | **10** | 0 | 10 *(qualitative only)* | *(0 numeric targets)* |
| Assumptions | `ASM-001`–`ASM-008` | **8** | — | — | 8 pending confirmation |
| Dependencies | `DEP-001`–`DEP-009` | **9** | — | — | — |
| Constraints | `CON-001`–`CON-008` | **8** | 8 | 0 | 0 |
| Stated Acceptance Criteria | `AC-001`–`AC-010` | **10** | 10 *(delivery/tech)* | 0 | *(0 end-user business AC)* |
| Missing Requirements (Gaps) | `GAP-001`–`GAP-018` | **18** | — | — | 18 addressed by `DEC-001`–`DEC-010` & `BUSINESS_REQUIREMENTS.md` (5 Critical, 6 High, 6 Medium, 1 Low) |
| Ambiguous Requirements | `AMB-001`–`AMB-010` | **10** | — | — | 10 resolved via approved `DEC-001`–`DEC-010` |
| Conflicting Requirements | `CNF-001`–`CNF-005` | **5** | — | — | 5 resolved via approved `DEC-001`, `DEC-004`, `DEC-010` |
| Decisions Requiring Approval | `DEC-001`–`DEC-010` | **10** | 10 *(Approved)* | 0 | 0 pending (see [`DECISIONS.md`](../project/DECISIONS.md)) |

### 2. Domain vs. Project/Technical Breakdown

| Dimension | Extracted from `BRD.md` | Domain Readiness Assessment |
| :--- | :--- | :--- |
| **Domain Business Requirements** | **1 of 23** (`BR-001` — system title only) | **~4% — Insufficient to write a factual FRD** without stakeholder input (`DEC-001`). |
| **Domain Business Rules** | **0 of 13** (all 13 are engineering/governance/AI rules) | **0% — Missing.** |
| **Domain User Roles & Permissions** | **0 defined** | **0% — Missing.** |
| **Domain End-User Acceptance Criteria** | **0 defined** | **0% — Missing.** |
| **Project / Technical / Process Requirements** | **22 of 23** (`BR-002`–`BR-023`) | **Strong & clear** — stack, architecture, AI guardrails, testing approach, and 12-phase workflow are well specified. |

### 3. Source Section Coverage (`docs/requirements/BRD.md`, Lines 1–269)

| Source Section | Line Range | Mapped IDs | Coverage |
| :--- | :---: | :--- | :---: |
| Preamble / Title | L1–L9 | `BR-001`, `OBJ-01`, `ASM-001`, `CNF-002` | 100% |
| 1. Your first responsibility: Understand the BRD | L11–L22 | `BR-002`, `BR-003`, `RULE-001`, `RULE-002` | 100% |
| 2. Technology stack | L24–L39 | `BR-004`–`BR-007`, `RULE-003`, `NFR-002`, `NFR-006`, `CON-001`–`CON-004`, `DEP-001`–`DEP-005` | 100% |
| 3. Required project documentation | L41–L76 | `BR-008`, `OBJ-02`, `AC-003`, `CNF-001`, `CNF-004`, `CNF-005` | 100% |
| 4. Antigravity persistent context | L78–L121 | `BR-009`, `OBJ-03`, `NFR-010`, `DEP-006`, `AC-004` | 100% |
| 5. Architecture requirements | L123–L137 | `BR-010`, `RULE-010`, `NFR-001`, `CON-005`, `AC-005` | 100% |
| 6. Database requirements | L139–L147 | `BR-011`, `RULE-004`, `NFR-003`, `AC-006`, `AMB-007` | 100% |
| 7. Pydantic requirements | L149–L158 | `BR-012`, `FRC-001`–`FRC-004`, `NFR-004`, `AC-007`, `AMB-008` | 100% |
| 8. AI integration | L160–L175 | `BR-013`–`BR-016`, `FRC-005`–`FRC-009`, `RULE-005`–`RULE-007`, `NFR-005`–`NFR-007`, `DEP-005`, `DEP-007`, `AC-008` | 100% |
| 9. Testing | L177–L192 | `BR-017`, `BR-018`, `FRC-010`, `RULE-008`, `RULE-009`, `NFR-009`, `DEP-008`, `AC-009` | 100% |
| 10. Development workflow (Phases 1–12) | L194–L220 | `BR-019`, `CON-006` | 100% |
| 11. Important execution rules | L222–L249 | `BR-020`, `BR-021`, `RULE-010`–`RULE-012`, `NFR-008`, `CON-007`, `AC-010` | 100% |
| 12. Initial execution instruction | L251–L269 | `BR-022`, `BR-023`, `RULE-013`, `OBJ-05`, `CON-008`, `CNF-003`, `AMB-010` | 100% |

**Overall Source Coverage:** **100% (13 of 13 sections, Lines 1–269)** of `docs/requirements/BRD.md` analyzed and traced.

---

## Beginner-Friendly Explanation of the Project

Think of what we are planning to build as a **digital help desk running completely on your own computer**, designed to teach you how real software teams build apps safely — step by step, **not** by dumping everything into one giant Python file.

Here is how the pieces fit together in everyday terms:

1. **What the app is**: An **Employee IT Support Ticket Management System** — a web app where people report computer/IT problems (called *tickets*), add updates or comments, and track those problems until they are solved.
2. **The tools (Tech Stack) — and why they are simple & local**:
   - **Python**: The programming language that runs everything.
   - **Streamlit**: Builds the web interface (buttons, forms, tables) using pure Python, so you don't need separate HTML/CSS/JavaScript apps.
   - **Pydantic**: Acts like a strict **bouncer / form checker** — it makes sure every ticket, comment, setting, and AI answer has the exact right format before the app trusts it.
   - **SQLite3**: A lightweight **filing cabinet stored in a single file** on disk (built right into Python), so you don't have to install or pay for a separate database server.
   - **Ollama + Llama**: A **local AI assistant** running right on your machine (free and private — no data leaves your computer to paid cloud AI services). It helps *classify* tickets, *suggest priorities*, *summarize* long issues, and *draft replies* — **without** being allowed to break rules, ignore permissions, or crash the app when it's turned off.
   - **pytest**: An automated **checklist runner** that tests every layer (including pretending Ollama returned an answer, called *mocking*) so we know the app actually works.
3. **Why we stopped to analyze first instead of coding**:
   - Right now, your `docs/requirements/BRD.md` file is actually a **great project blueprint ("how to build it")**, covering tools, architecture, AI safety, tests, and the 12-phase roadmap.
   - However, it is **missing the business playbook ("what exactly the help desk should do")** — like which user roles exist, how people log in, what statuses a ticket moves through, and what categories/priorities IT uses.
   - In real software engineering, a Business Analyst **never guesses** those rules — we list every gap and ask the project owner to approve decisions (`DEC-001` through `DEC-010`) *before* designing the detailed specs, database tables, and code.

Once you answer those decisions (or provide a domain BRD), we can move cleanly into **Phase 2: FRD Generation** with zero guesswork!
