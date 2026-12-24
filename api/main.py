"""MouriDesk FastAPI application."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.dependencies import get_current_actor, get_db
from config.settings import get_settings
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from schemas.auth import ActorContext, LoginRequest
from schemas.category import CategoryCreate, CategoryRename
from schemas.comment import CommentCreate
from schemas.enums import Priority, TicketStatus
from schemas.ticket import TicketCreate, TicketEdit, TicketFilter, TransitionRequest
from schemas.user import UserActiveUpdate, UserCreate, UserRoleUpdate
from services.ai_service import AIAssistantService
from services.auth_service import AuthService
from services.category_service import CategoryService
from services.comment_service import CommentService
from services.dashboard_service import DashboardService
from services.ticket_service import TicketService
from services.user_service import UserService
from utils.exceptions import (
    AIUnavailableError,
    AIValidationError,
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

settings = get_settings()
app = FastAPI(
    title="MouriDesk IT Support API",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    conn = get_connection(settings.db_path)
    try:
        apply_migrations(conn)
        seed_default_categories(conn)
        AuthService().seed_starter_accounts(conn, settings)
    finally:
        conn.close()


@app.exception_handler(AuthenticationError)
def authentication_error(request: Request, exc: AuthenticationError) -> JSONResponse:
    return JSONResponse(status_code=401, content={"detail": str(exc)})


@app.exception_handler(AuthorizationError)
def authorization_error(request: Request, exc: AuthorizationError) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.exception_handler(NotFoundError)
def not_found_error(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValidationError)
@app.exception_handler(BusinessRuleError)
@app.exception_handler(AIValidationError)
def bad_request_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
def conflict_error(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(AIUnavailableError)
def ai_unavailable_error(request: Request, exc: AIUnavailableError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


def create_token(actor: ActorContext) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(actor.id),
        "username": actor.username,
        "role": actor.role.value,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


@app.post("/api/auth/login")
def login(payload: LoginRequest, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    actor = AuthService().login(conn, payload, settings)
    return {
        "access_token": create_token(actor),
        "token_type": "bearer",
        "actor": actor.model_dump(mode="json"),
    }


@app.post("/api/auth/logout")
def logout(actor: ActorContext = Depends(get_current_actor)) -> dict:
    return {"detail": "Logout by discarding the client token."}


@app.get("/api/auth/me")
def me(actor: ActorContext = Depends(get_current_actor)) -> dict:
    return actor.model_dump(mode="json")


@app.get("/api/categories")
def list_categories(
    active_only: bool = True,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    items = CategoryService().list_categories(conn, actor, active_only=active_only)
    return [item.model_dump(mode="json") for item in items]


@app.post("/api/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = CategoryService().create_category(conn, actor, payload)
    return item.model_dump(mode="json")


@app.patch("/api/categories/{category_id}")
def rename_category(
    category_id: int,
    payload: CategoryRename,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = CategoryService().rename_category(conn, actor, category_id, payload)
    return item.model_dump(mode="json")


@app.patch("/api/categories/{category_id}/active")
def set_category_active(
    category_id: int,
    is_active: bool = Query(...),
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = CategoryService().set_category_active(conn, actor, category_id, is_active)
    return item.model_dump(mode="json")


@app.get("/api/users")
def list_users(
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    items = UserService().list_users(conn, actor)
    return [item.model_dump(mode="json") for item in items]


@app.post("/api/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = UserService().create_user(conn, actor, payload, settings)
    return item.model_dump(mode="json")


@app.patch("/api/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = UserService().update_user_role(conn, actor, user_id, payload)
    return item.model_dump(mode="json")


@app.patch("/api/users/{user_id}/active")
def update_user_active(
    user_id: int,
    payload: UserActiveUpdate,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = UserService().set_user_active(conn, actor, user_id, payload)
    return item.model_dump(mode="json")


@app.get("/api/dashboard")
def dashboard(
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    return DashboardService().get_summary_counts(conn, actor).model_dump(mode="json")


@app.get("/api/tickets")
def list_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
    category_id: int | None = None,
    assigned_to: int | None = None,
    keyword: str | None = None,
    sort_by: str = "updated_at",
    sort_dir: str = "desc",
    limit: int = 20,
    offset: int = 0,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    payload = TicketFilter(
        status=status_filter,
        priority=priority,
        category_id=category_id,
        assigned_to=assigned_to,
        keyword=keyword,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )
    items, total = TicketService().list_tickets(conn, actor, payload)
    return {
        "items": [item.model_dump(mode="json") for item in items],
        "total": total,
    }


@app.post("/api/tickets", status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = TicketService().create_ticket(conn, actor, payload)
    return item.model_dump(mode="json")


@app.get("/api/tickets/{ticket_id}")
def get_ticket(
    ticket_id: int,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = TicketService().get_ticket(conn, actor, ticket_id)
    return item.model_dump(mode="json")


@app.patch("/api/tickets/{ticket_id}")
def edit_ticket(
    ticket_id: int,
    payload: TicketEdit,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = TicketService().edit_ticket_text(conn, actor, ticket_id, payload)
    return item.model_dump(mode="json")


@app.post("/api/tickets/{ticket_id}/transition")
def transition_ticket(
    ticket_id: int,
    payload: TransitionRequest,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = TicketService().transition_status(conn, actor, ticket_id, payload)
    return item.model_dump(mode="json")


@app.patch("/api/tickets/{ticket_id}/category")
def update_ticket_category(
    ticket_id: int,
    category_id: int = Query(...),
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = TicketService().update_category(conn, actor, ticket_id, category_id)
    return item.model_dump(mode="json")


@app.patch("/api/tickets/{ticket_id}/priority")
def update_ticket_priority(
    ticket_id: int,
    priority: Priority,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = TicketService().update_priority(conn, actor, ticket_id, priority)
    return item.model_dump(mode="json")


@app.post("/api/tickets/{ticket_id}/assign")
def assign_ticket(
    ticket_id: int,
    assignee_id: int | None = None,
    self_assign: bool = False,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    service = TicketService()
    if self_assign:
        item = service.self_assign_ticket(conn, actor, ticket_id)
    else:
        item = service.assign_ticket(conn, actor, ticket_id, assignee_id)
    return item.model_dump(mode="json")


@app.get("/api/tickets/{ticket_id}/comments")
def list_comments(
    ticket_id: int,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    items = CommentService().list_comments(conn, actor, ticket_id)
    return [item.model_dump(mode="json") for item in items]


@app.post("/api/tickets/{ticket_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment(
    ticket_id: int,
    payload: CommentCreate,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = CommentService().add_comment(conn, actor, ticket_id, payload)
    return item.model_dump(mode="json")


@app.get("/api/tickets/{ticket_id}/ai/metadata")
def ai_metadata(
    ticket_id: int,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    items = AIAssistantService().list_ai_metadata(conn, actor, ticket_id)
    return [item.model_dump(mode="json") for item in items]


@app.post("/api/tickets/{ticket_id}/ai/summarize")
def ai_summarize(
    ticket_id: int,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = AIAssistantService().summarize_ticket(conn, actor, ticket_id)
    return item.model_dump(mode="json")


@app.post("/api/tickets/{ticket_id}/ai/suggest-response")
def ai_suggest_response(
    ticket_id: int,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = AIAssistantService().suggest_response(conn, actor, ticket_id)
    return item.model_dump(mode="json")


@app.post("/api/ai/classify")
def ai_classify(
    title: str,
    description: str,
    ticket_id: int | None = None,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = AIAssistantService().suggest_classification(
        conn,
        actor,
        title,
        description,
        ticket_id=ticket_id,
    )
    return item.model_dump(mode="json")


@app.post("/api/ai/priority")
def ai_priority(
    title: str,
    description: str,
    ticket_id: int | None = None,
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    item = AIAssistantService().recommend_priority(
        conn,
        actor,
        title,
        description,
        ticket_id=ticket_id,
    )
    return item.model_dump(mode="json")


@app.get("/api/users/assignable")
def assignable_users(
    actor: ActorContext = Depends(get_current_actor),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict]:
    items = TicketService().list_assignable_users(conn, actor)
    return [item.model_dump(mode="json") for item in items]
