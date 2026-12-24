"""End-to-end integration and regression tests across all layers (TEST_PLAN Cat. 8)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ai.ollama_client import OllamaClient
from config.settings import AppConfig
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.ai import AICapability, AIMetadataStatus
from schemas.auth import ActorContext, LoginRequest
from schemas.comment import CommentCreate
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import TicketCreate, TransitionRequest
from schemas.user import UserCreate
from services.ai_service import AIAssistantService
from services.auth_service import AuthService
from services.comment_service import CommentService
from services.dashboard_service import DashboardService
from services.history_service import HistoryService
from services.ticket_service import TicketService
from services.user_service import UserService
from utils.security import hash_password

PW = "correct horse battery staple"


class _FakeOllama(OllamaClient):
    def __init__(self, responses: list[str], config: AppConfig) -> None:
        super().__init__(config)
        self._responses = list(responses)

    def chat_json(self, system_prompt: str, user_prompt: str) -> str:
        return self._responses.pop(0)


def test_full_end_to_end_ticket_lifecycle_with_ai_dashboard_and_audit(tmp_path: Path) -> None:
    cfg = AppConfig.from_env(
        {
            "APP_ENV": "testing",
            "DB_PATH": str(tmp_path / "e2e.db"),
            "PBKDF2_ITERATIONS": "1000",
            "OLLAMA_MODEL": "llama3.2:3b",
            "AI_ENABLED": "true",
        },
        load_env_file=False,
    )
    conn: sqlite3.Connection = get_connection(cfg.db_path)
    try:
        apply_migrations(conn)
        seed_default_categories(conn)
        h, s = hash_password(PW, iterations=1_000)
        adm_dto = UserRepository().create_user(
            conn, username="admin1", role=Role.ADMIN, password_hash=h, password_salt=s, now="2026-12-23T00:00:00Z"
        )
        adm = ActorContext(id=adm_dto.id, username=adm_dto.username, role=Role.ADMIN)

        user_svc = UserService()
        auth_svc = AuthService()
        tkt_svc = TicketService()
        cmt_svc = CommentService()
        hist_svc = HistoryService()
        dash_svc = DashboardService()

        # 1. Admin creates Employee and Agent, both log in
        user_svc.create_user(conn, adm, UserCreate(username="emp1", role=Role.EMPLOYEE, password=PW), cfg)
        user_svc.create_user(conn, adm, UserCreate(username="agent1", role=Role.AGENT, password=PW), cfg)
        emp = auth_svc.login(conn, LoginRequest(username="EMP1", password=PW), cfg)
        agt = auth_svc.login(conn, LoginRequest(username="agent1", password=PW), cfg)

        # 2. Employee creates ticket
        t = tkt_svc.create_ticket(
            conn,
            emp,
            TicketCreate(
                title="Cannot access shared drive",
                description="Getting permission denied on Finance folder.",
                category_id=4,  # Access Management
                priority=Priority.MEDIUM,
            ),
        )
        assert t.ticket_key == "TKT-0001"
        assert t.status == TicketStatus.OPEN

        # 3. Agent self-assigns, raises priority, adds internal note, and moves Open -> Pending
        tkt_svc.self_assign_ticket(conn, agt, t.id)
        tkt_svc.update_priority(conn, agt, t.id, Priority.HIGH)
        cmt_svc.add_comment(conn, agt, t.id, CommentCreate(body="Internal: check AD group.", is_internal=True))
        t = tkt_svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.PENDING, comment_body="Please confirm your department."),
        )
        assert t.status == TicketStatus.PENDING

        # 4. Employee posts public reply (status stays Pending per DEC-014), then explicitly resumes
        cmt_svc.add_comment(conn, emp, t.id, CommentCreate(body="Finance department.", is_internal=False))
        assert tkt_svc.get_ticket(conn, emp, t.id).ticket.status == TicketStatus.PENDING
        t = tkt_svc.transition_status(conn, emp, t.id, TransitionRequest(next_status=TicketStatus.IN_PROGRESS))
        assert t.status == TicketStatus.IN_PROGRESS

        # 5. Agent drafts AI reply (accepted) and resolves ticket
        fake_ai = _FakeOllama(
            [json.dumps({"suggested_reply": "I have added you to the Finance AD group. Please retry."})],
            cfg,
        )
        ai_svc = AIAssistantService(ollama_client=fake_ai, config=cfg)
        draft = ai_svc.suggest_response(conn, agt, t.id)
        cmt_svc.add_comment(conn, agt, t.id, CommentCreate(body=draft.suggested_reply, is_internal=False))
        ai_svc.record_user_decision(
            conn, agt, ticket_id=t.id, capability=AICapability.REPLY_DRAFT, accepted=True
        )

        t = tkt_svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.RESOLVED, resolution_note="Granted Finance folder access."),
        )
        assert t.status == TicketStatus.RESOLVED

        # 6. Employee closes, then Admin reopens Closed -> Open (clears closed_at & resolved_at per DEC-015)
        t = tkt_svc.transition_status(conn, emp, t.id, TransitionRequest(next_status=TicketStatus.CLOSED))
        assert t.closed_at is not None
        t = tkt_svc.transition_status(conn, adm, t.id, TransitionRequest(next_status=TicketStatus.OPEN))
        assert t.status == TicketStatus.OPEN
        assert t.closed_at is None
        assert t.resolved_at is None

        # 7. Verify Employee sees only public comments, Agent sees internal + public, History & Dashboard consistent
        emp_detail = tkt_svc.get_ticket(conn, emp, t.id)
        assert all(not c.is_internal for c in emp_detail.comments)
        assert len(emp_detail.comments) == 3

        agt_detail = tkt_svc.get_ticket(conn, agt, t.id)
        assert len(agt_detail.comments) == 4

        history = hist_svc.list_ticket_history(conn, emp, t.id)
        assert [e.field_name for e in history][0] == "created"
        assert len(history) >= 6

        dash = dash_svc.get_summary_counts(conn, emp)
        assert dash.total == 1
        assert dash.by_status["Open"] == 1
        assert dash.by_priority["High"] == 1

        # Employee cannot see reply_draft AI metadata; Agent sees generated + accepted
        assert ai_svc.list_ai_metadata(conn, emp, t.id) == []
        agt_meta = ai_svc.list_ai_metadata(conn, agt, t.id)
        assert [m.status for m in agt_meta] == [AIMetadataStatus.GENERATED, AIMetadataStatus.ACCEPTED]
    finally:
        conn.close()
