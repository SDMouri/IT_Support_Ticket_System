"""Streamlit session-state helpers (stores only safe ActorContext, never hashes)."""

from __future__ import annotations

from typing import Any

from schemas.auth import ActorContext

ACTOR_KEY = "actor_context"
AI_CACHE_KEY = "ai_suggestion_cache"


def get_actor(session_state: dict[str, Any]) -> ActorContext | None:
    """Return the currently authenticated ActorContext or None."""
    actor = session_state.get(ACTOR_KEY)
    return actor if isinstance(actor, ActorContext) else None


def set_actor(session_state: dict[str, Any], actor: ActorContext) -> None:
    """Store authenticated ActorContext in session state."""
    session_state[ACTOR_KEY] = actor


def clear_session(session_state: dict[str, Any]) -> None:
    """Clear authenticated user identity and cached AI state on logout (FR-002)."""
    session_state.pop(ACTOR_KEY, None)
    session_state.pop(AI_CACHE_KEY, None)
