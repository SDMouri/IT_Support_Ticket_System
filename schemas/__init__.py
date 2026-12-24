"""Pydantic v2 domain schemas and enums."""

from schemas.ai import (
    AICapability,
    AIMetadataStatus,
    AISuggestionMetadataDTO,
    ClassificationSuggestion,
    PrioritySuggestion,
    ReplyDraft,
    SummaryOutput,
)
from schemas.auth import ActorContext, LoginRequest
from schemas.category import CategoryCreate, CategoryDTO, CategoryRename
from schemas.comment import CommentCreate, CommentDTO
from schemas.dashboard import DashboardSummaryDTO
from schemas.enums import Priority, Role, TicketStatus
from schemas.history import AuditEntryDTO
from schemas.ticket import (
    TicketCreate,
    TicketDetailDTO,
    TicketDTO,
    TicketEdit,
    TicketFilter,
    TransitionRequest,
)
from schemas.user import UserActiveUpdate, UserCreate, UserPublicDTO, UserRoleUpdate

__all__ = [
    "AICapability",
    "AIMetadataStatus",
    "AISuggestionMetadataDTO",
    "ActorContext",
    "AuditEntryDTO",
    "CategoryCreate",
    "CategoryDTO",
    "CategoryRename",
    "ClassificationSuggestion",
    "CommentCreate",
    "CommentDTO",
    "DashboardSummaryDTO",
    "LoginRequest",
    "Priority",
    "PrioritySuggestion",
    "ReplyDraft",
    "Role",
    "SummaryOutput",
    "TicketCreate",
    "TicketDTO",
    "TicketDetailDTO",
    "TicketEdit",
    "TicketFilter",
    "TicketStatus",
    "TransitionRequest",
    "UserActiveUpdate",
    "UserCreate",
    "UserPublicDTO",
    "UserRoleUpdate",
]
