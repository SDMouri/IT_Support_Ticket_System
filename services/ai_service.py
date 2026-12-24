"""Assistive local AI service with RBAC, prompt privacy, Pydantic validation & metadata audit."""

from __future__ import annotations

import json
import sqlite3
from typing import TypeVar

from pydantic import BaseModel, ValidationError as PydanticValidationError

from ai.ollama_client import OllamaClient
from ai.prompts import (
    build_classification_prompts,
    build_priority_prompts,
    build_reply_draft_prompts,
    build_summary_prompts,
)
from config.settings import AppConfig, get_settings
from repositories.ai_suggestion_repo import AISuggestionRepository
from repositories.category_repo import CategoryRepository
from repositories.comment_repo import CommentRepository
from repositories.ticket_repo import TicketRepository
from schemas.ai import (
    AICapability,
    AIMetadataStatus,
    AISuggestionMetadataDTO,
    ClassificationSuggestion,
    PrioritySuggestion,
    ReplyDraft,
    SummaryOutput,
)
from schemas.auth import ActorContext
from schemas.enums import Role
from services.auth_service import AuthService
from utils.exceptions import (
    AIUnavailableError,
    AIValidationError,
    AuthorizationError,
    BusinessRuleError,
    NotFoundError,
)
from utils.time_utils import utc_now_iso

ModelT = TypeVar("ModelT", bound=BaseModel)


class AIAssistantService:
    """Service layer for assistive, human-approved local AI suggestions (FR-031–FR-038)."""

    def __init__(
        self,
        *,
        ollama_client: OllamaClient | None = None,
        config: AppConfig | None = None,
        auth_service: AuthService | None = None,
        category_repo: CategoryRepository | None = None,
        ticket_repo: TicketRepository | None = None,
        comment_repo: CommentRepository | None = None,
        metadata_repo: AISuggestionRepository | None = None,
    ) -> None:
        self._config = config or get_settings()
        self._client = ollama_client or OllamaClient(self._config)
        self._auth = auth_service or AuthService()
        self._category_repo = category_repo or CategoryRepository()
        self._ticket_repo = ticket_repo or TicketRepository()
        self._comment_repo = comment_repo or CommentRepository()
        self._metadata_repo = metadata_repo or AISuggestionRepository()

    def _record(
        self,
        conn: sqlite3.Connection,
        *,
        ticket_id: int | None,
        actor_id: int,
        capability: AICapability,
        status: AIMetadataStatus,
    ) -> None:
        self._metadata_repo.record_metadata(
            conn,
            ticket_id=ticket_id,
            requested_by=actor_id,
            capability=capability,
            model_name=self._config.ollama_model,
            status=status,
            created_at=utc_now_iso(),
        )

    def _invoke_and_validate(
        self,
        conn: sqlite3.Connection,
        *,
        ticket_id: int | None,
        actor_id: int,
        capability: AICapability,
        system_prompt: str,
        user_prompt: str,
        schema_cls: type[ModelT],
    ) -> ModelT:
        try:
            raw_content = self._client.chat_json(system_prompt, user_prompt)
        except AIUnavailableError:
            self._record(
                conn,
                ticket_id=ticket_id,
                actor_id=actor_id,
                capability=capability,
                status=AIMetadataStatus.UNAVAILABLE,
            )
            raise
        except AIValidationError:
            self._record(
                conn,
                ticket_id=ticket_id,
                actor_id=actor_id,
                capability=capability,
                status=AIMetadataStatus.VALIDATION_FAILED,
            )
            raise

        try:
            parsed = json.loads(raw_content)
            validated = schema_cls.model_validate(parsed)
        except (ValueError, TypeError, PydanticValidationError) as exc:
            self._record(
                conn,
                ticket_id=ticket_id,
                actor_id=actor_id,
                capability=capability,
                status=AIMetadataStatus.VALIDATION_FAILED,
            )
            raise AIValidationError("AI output failed schema validation.") from exc

        return validated

    def suggest_classification(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        title: str,
        description: str,
        *,
        ticket_id: int | None = None,
    ) -> ClassificationSuggestion:
        """Suggest an active ticket category (never auto-modifies the ticket)."""
        verified = self._auth.verify_active_actor(conn, actor)
        if ticket_id is not None:
            ticket = self._ticket_repo.get_by_id(conn, ticket_id)
            if ticket is None:
                raise NotFoundError(f"Ticket ID {ticket_id} not found.")
            if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
                raise AuthorizationError("You can only request AI assistance for your own tickets.")

        active_cats = self._category_repo.list_categories(conn, active_only=True)
        if not active_cats:
            raise BusinessRuleError("No active categories exist.")

        cat_by_lower = {c.name.lower(): c.name for c in active_cats}
        sys_p, usr_p = build_classification_prompts(title, description, [c.name for c in active_cats])
        result = self._invoke_and_validate(
            conn,
            ticket_id=ticket_id,
            actor_id=verified.id,
            capability=AICapability.CLASSIFICATION,
            system_prompt=sys_p,
            user_prompt=usr_p,
            schema_cls=ClassificationSuggestion,
        )

        canonical = cat_by_lower.get(result.category.strip().lower())
        if canonical is None:
            self._record(
                conn,
                ticket_id=ticket_id,
                actor_id=verified.id,
                capability=AICapability.CLASSIFICATION,
                status=AIMetadataStatus.VALIDATION_FAILED,
            )
            raise AIValidationError(f"AI suggested unknown or disabled category: {result.category!r}")

        self._record(
            conn,
            ticket_id=ticket_id,
            actor_id=verified.id,
            capability=AICapability.CLASSIFICATION,
            status=AIMetadataStatus.GENERATED,
        )
        return ClassificationSuggestion(category=canonical, rationale=result.rationale)

    def recommend_priority(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        title: str,
        description: str,
        *,
        ticket_id: int | None = None,
    ) -> PrioritySuggestion:
        """Recommend a ticket priority from the approved 4-level enum (human-approved only)."""
        verified = self._auth.verify_active_actor(conn, actor)
        if ticket_id is not None:
            ticket = self._ticket_repo.get_by_id(conn, ticket_id)
            if ticket is None:
                raise NotFoundError(f"Ticket ID {ticket_id} not found.")
            if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
                raise AuthorizationError("You can only request AI assistance for your own tickets.")

        sys_p, usr_p = build_priority_prompts(title, description)
        result = self._invoke_and_validate(
            conn,
            ticket_id=ticket_id,
            actor_id=verified.id,
            capability=AICapability.PRIORITY,
            system_prompt=sys_p,
            user_prompt=usr_p,
            schema_cls=PrioritySuggestion,
        )
        self._record(
            conn,
            ticket_id=ticket_id,
            actor_id=verified.id,
            capability=AICapability.PRIORITY,
            status=AIMetadataStatus.GENERATED,
        )
        return result

    def summarize_ticket(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
    ) -> SummaryOutput:
        """Summarize ticket using ONLY role-permitted content (strips internal notes for Employees)."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")
        if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
            raise AuthorizationError("You can only summarize your own tickets.")

        include_internal = verified.role in (Role.AGENT, Role.ADMIN)
        comments = self._comment_repo.list_by_ticket(
            conn, ticket.id, include_internal=include_internal
        )
        sys_p, usr_p = build_summary_prompts(ticket, comments)
        result = self._invoke_and_validate(
            conn,
            ticket_id=ticket.id,
            actor_id=verified.id,
            capability=AICapability.SUMMARY,
            system_prompt=sys_p,
            user_prompt=usr_p,
            schema_cls=SummaryOutput,
        )
        self._record(
            conn,
            ticket_id=ticket.id,
            actor_id=verified.id,
            capability=AICapability.SUMMARY,
            status=AIMetadataStatus.GENERATED,
        )
        return result

    def suggest_response(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
    ) -> ReplyDraft:
        """Draft a public-safe reply (IT Support Agent / Admin ONLY; Employee strictly blocked)."""
        verified = self._auth.require_roles(conn, actor, (Role.AGENT, Role.ADMIN))
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")

        all_comments = self._comment_repo.list_by_ticket(conn, ticket.id, include_internal=True)
        public_comments = [c for c in all_comments if not c.is_internal]
        internal_notes = [c for c in all_comments if c.is_internal]

        sys_p, usr_p = build_reply_draft_prompts(ticket, public_comments, internal_notes)
        result = self._invoke_and_validate(
            conn,
            ticket_id=ticket.id,
            actor_id=verified.id,
            capability=AICapability.REPLY_DRAFT,
            system_prompt=sys_p,
            user_prompt=usr_p,
            schema_cls=ReplyDraft,
        )
        self._record(
            conn,
            ticket_id=ticket.id,
            actor_id=verified.id,
            capability=AICapability.REPLY_DRAFT,
            status=AIMetadataStatus.GENERATED,
        )
        return result

    def record_user_decision(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        *,
        ticket_id: int | None,
        capability: AICapability,
        accepted: bool,
    ) -> AISuggestionMetadataDTO:
        """Append an accepted/rejected metadata audit entry when a user acts on a suggestion."""
        verified = self._auth.verify_active_actor(conn, actor)
        if capability == AICapability.REPLY_DRAFT and verified.role == Role.EMPLOYEE:
            raise AuthorizationError("Employees cannot access response suggestions.")
        status = AIMetadataStatus.ACCEPTED if accepted else AIMetadataStatus.REJECTED
        return self._metadata_repo.record_metadata(
            conn,
            ticket_id=ticket_id,
            requested_by=verified.id,
            capability=capability,
            model_name=self._config.ollama_model,
            status=status,
            created_at=utc_now_iso(),
        )

    def list_ai_metadata(
        self,
        conn: sqlite3.Connection,
        actor: ActorContext | None,
        ticket_id: int,
    ) -> list[AISuggestionMetadataDTO]:
        """List lightweight AI metadata for a ticket, enforcing role-based filtering."""
        verified = self._auth.verify_active_actor(conn, actor)
        ticket = self._ticket_repo.get_by_id(conn, ticket_id)
        if ticket is None:
            raise NotFoundError(f"Ticket ID {ticket_id} not found.")
        if verified.role == Role.EMPLOYEE and ticket.created_by != verified.id:
            raise AuthorizationError("You can only view AI metadata for your own tickets.")

        include_reply_draft = verified.role in (Role.AGENT, Role.ADMIN)
        return self._metadata_repo.list_by_ticket(
            conn, ticket_id, include_reply_draft=include_reply_draft
        )
