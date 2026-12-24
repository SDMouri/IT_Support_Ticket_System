"""Local Ollama HTTP client with timeout and graceful offline handling (FR-036, FR-037)."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from config.settings import AppConfig, get_settings
from utils.exceptions import AIUnavailableError, AIValidationError

logger = logging.getLogger("it_support.ollama")


class OllamaClient:
    """Thin outbound HTTP client for a locally hosted Ollama server."""

    def __init__(self, config: AppConfig | None = None) -> None:
        self._config = config or get_settings()

    def chat_json(self, system_prompt: str, user_prompt: str) -> str:
        """Send a non-streaming JSON chat request to local Ollama and return message.content."""
        if not self._config.ai_enabled:
            raise AIUnavailableError("Local AI features are currently disabled (AI_ENABLED=false).")

        url = f"{self._config.ollama_base_url}/api/chat"
        payload: dict[str, Any] = {
            "model": self._config.ollama_model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        try:
            with httpx.Client(timeout=float(self._config.ollama_timeout_seconds)) as client:
                response = client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            logger.warning("Ollama request timed out after %ss", self._config.ollama_timeout_seconds)
            raise AIUnavailableError("Local Ollama service timed out. Core features remain available.") from exc
        except httpx.HTTPError as exc:
            logger.warning("Ollama connection failed: %s", type(exc).__name__)
            raise AIUnavailableError("Local Ollama service is unreachable. Core features remain available.") from exc

        if response.status_code != 200:
            logger.warning("Ollama returned HTTP status %d", response.status_code)
            raise AIUnavailableError(f"Local Ollama returned HTTP {response.status_code}.")

        try:
            data = response.json()
            content = data["message"]["content"]
        except (ValueError, KeyError, TypeError) as exc:
            raise AIValidationError("Ollama returned an unexpected response envelope.") from exc

        if not isinstance(content, str) or not content.strip():
            raise AIValidationError("Ollama returned an empty response.")
        return content

    def is_available(self) -> bool:
        """Lightweight health check against GET /api/tags without blocking core flows."""
        if not self._config.ai_enabled:
            return False
        try:
            with httpx.Client(timeout=min(5.0, float(self._config.ollama_timeout_seconds))) as client:
                resp = client.get(f"{self._config.ollama_base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False
