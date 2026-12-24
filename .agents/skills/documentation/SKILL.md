---
name: documentation
description: Use this skill when updating project status, decision logs, implementation trackers, or traceability matrices to keep all docs synchronized without silent edits.
---

# Documentation Sync Workflow

1. **Never edit `docs/requirements/BRD.md`** (read-only master prompt).
2. **No Silent Requirement Changes:** Log any approved change in `docs/project/DECISIONS.md` and keep `BUSINESS_REQUIREMENTS.md`, `FRD.md`, `USE_CASES.md`, architecture, DB docs, code, and tests synchronized.
3. **Track Open Clarifications:** Keep unresolved `PBC-xxx` items explicitly marked until approved.
4. **Phase Updates:** Update `docs/project/PROJECT_STATUS.md` and `docs/development/IMPLEMENTATION_TRACKER.md` at the end of every phase.
