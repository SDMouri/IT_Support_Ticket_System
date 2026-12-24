---
description: Local Ollama and Llama integration rules, AI safety, validation, and offline resilience.
trigger: model_decision
---

# AI Integration Rules (Ollama + Llama)

- Use **local Ollama + locally installed Llama model only** (`urllib.request` or `httpx`). **Never call external paid AI APIs (`BR-005`).**
- Configure `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`, and `AI_ENABLED` via environment variables (`DEC-007`).
- Support strictly the 4 approved capabilities: **ticket classification**, **priority recommendation**, **ticket summarization**, and **response suggestion** (Agent/Admin only).
- **Assistive / human-in-the-loop only (`DOM-BR-009`):** AI must never auto-modify tickets, transition statuses, assign owners, or post comments.
- Validate every response with strict Pydantic v2 models (`FR-035`); discard malformed JSON, inactive/unknown categories, invalid priorities, or oversized outputs safely.
- **Enforce role/data isolation before prompting (`DOM-BR-011`):** strip all `is_internal = True` notes before building prompts for `Employee` callers; block `Employee` from calling response suggestions at the service layer.
- Handle `AI_ENABLED=false`, unreachable Ollama, timeouts, and HTTP errors gracefully so **100% of core non-AI features keep working (`FR-036`)**.
