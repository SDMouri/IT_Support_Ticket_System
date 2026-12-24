---
name: testing
description: Use this skill when writing or running pytest suites for validation, database, RBAC security, mocked Ollama AI, and regression testing.
---

# Testing & QA Workflow

1. **Environment:** Run `pytest` inside the `Python 3.12.9` virtual environment (`.venv`).
2. **Isolation:** Use temporary SQLite files (`tmp_path`) or `:memory:` DBs with `PRAGMA foreign_keys = ON;`.
3. **Mocked AI:** Always mock `OllamaClient` / HTTP responses — automated tests must never require a live Ollama server.
4. **Required Negative & Security Checks:**
   - Deactivated user login (`EXC-001`)
   - Cross-ticket `Employee` access (`EXC-002`)
   - `Employee` blocked from internal notes and AI response suggestions (`EXC-003`)
   - `Employee` AI summary prompt excludes `is_internal = 1` notes
   - `IT Support Agent` blocked from `Open → Closed` and `Closed → Open` (`EXC-005`)
   - Missing `resolution_note` (`EXC-004`), missing required comment, invalid jumps (`EXC-006`)
   - Malformed AI JSON (`EXC-011`) and offline Ollama fallback (`EXC-010`)
5. **Honesty:** Report only actually executed tests and their observed results.
