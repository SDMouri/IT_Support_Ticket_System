"""Phase 11 mocked AI tests: RBAC, prompt privacy, validation, offline fallback, & metadata."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from ai.ollama_client import OllamaClient
from config.settings import AppConfig
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.ai import AICapability, AIMetadataStatus
from schemas.auth import ActorContext
from schemas.comment import CommentCreate
from schemas.enums import Priority, Role, TicketStatus
from schemas.ticket import TicketCreate, TransitionRequest
from services.ai_service import AIAssistantService
from services.category_service import CategoryService
from services.comment_service import CommentService
from services.history_service import HistoryService
from services.ticket_service import TicketService
from utils.exceptions import AIUnavailableError, AIValidationError, AuthorizationError
from utils.security import hash_password

PW = "correct horse battery staple"


class FakeOllamaClient(OllamaClient):
    """Deterministic in-memory mock for OllamaClient (never hits network)."""

    def __init__(self, responses: list[str | Exception], config: AppConfig) -> None:
        super().__init__(config)
        self._responses = list(responses)
        self.captured_prompts: list[tuple[str, str]] = []

    def chat_json(self, system_prompt: str, user_prompt: str) -> str:
        self.captured_prompts.append((system_prompt, user_prompt))
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _setup(
    tmp_path: Path, *, ai_enabled: bool = True
) -> tuple[sqlite3.Connection, AppConfig, ActorContext, ActorContext, ActorContext, ActorContext]:
    cfg = AppConfig.from_env(
        {
            "APP_ENV": "testing",
            "DB_PATH": str(tmp_path / "ai_test.db"),
            "OLLAMA_MODEL": "llama3.2:3b",
            "OLLAMA_BASE_URL": "http://127.0.0.1:19999",
            "AI_ENABLED": "true" if ai_enabled else "false",
        },
        load_env_file=False,
    )
    conn = get_connection(cfg.db_path)
    apply_migrations(conn)
    seed_default_categories(conn)
    repo = UserRepository()
    h, s = hash_password(PW, iterations=1_000)
    now = "2026-12-23T00:00:00Z"
    adm = repo.create_user(conn, username="admin1", role=Role.ADMIN, password_hash=h, password_salt=s, now=now)
    agt = repo.create_user(conn, username="agent1", role=Role.AGENT, password_hash=h, password_salt=s, now=now)
    emp1 = repo.create_user(conn, username="emp1", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    emp2 = repo.create_user(conn, username="emp2", role=Role.EMPLOYEE, password_hash=h, password_salt=s, now=now)
    return (
        conn,
        cfg,
        ActorContext(id=adm.id, username=adm.username, role=Role.ADMIN),
        ActorContext(id=agt.id, username=agt.username, role=Role.AGENT),
        ActorContext(id=emp1.id, username=emp1.username, role=Role.EMPLOYEE),
        ActorContext(id=emp2.id, username=emp2.username, role=Role.EMPLOYEE),
    )


def test_classification_priority_validation_and_human_in_the_loop(tmp_path: Path) -> None:
    conn, cfg, adm, _, emp1, _ = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="VPN fails", description="Cannot connect to VPN today.", category_id=6),
        )
        fake = FakeOllamaClient(
            [
                json.dumps({"category": "network", "rationale": "Mentions VPN."}),
                json.dumps({"priority": "High", "rationale": "Blocks remote work."}),
            ],
            cfg,
        )
        ai = AIAssistantService(ollama_client=fake, config=cfg)

        cls_sugg = ai.suggest_classification(conn, emp1, t.title, t.description, ticket_id=t.id)
        pri_sugg = ai.recommend_priority(conn, emp1, t.title, t.description, ticket_id=t.id)

        assert cls_sugg.category == "Network"
        assert pri_sugg.priority == Priority.HIGH

        # Human-in-the-loop: original ticket in DB must remain unchanged!
        reloaded = tkt_svc.get_ticket(conn, adm, t.id).ticket
        assert reloaded.category_name == "Other"
        assert reloaded.priority == Priority.MEDIUM
    finally:
        conn.close()


def test_ai_rejects_disabled_category_malformed_json_and_oversized_summary(tmp_path: Path) -> None:
    conn, cfg, adm, agt, emp1, _ = _setup(tmp_path)
    try:
        cat_svc = CategoryService()
        net_id = next(c.id for c in cat_svc.list_categories(conn, adm) if c.name == "Network")
        cat_svc.set_category_active(conn, adm, net_id, False)

        t = TicketService().create_ticket(
            conn,
            emp1,
            TicketCreate(title="Slow laptop", description="System freezes frequently.", category_id=1),
        )
        fake = FakeOllamaClient(
            [
                json.dumps({"category": "Network", "rationale": "Disabled cat"}),
                "not valid json at all",
                json.dumps({"priority": "Urgent", "rationale": "Invalid enum"}),
                json.dumps({"summary": "x" * 2001}),
            ],
            cfg,
        )
        ai = AIAssistantService(ollama_client=fake, config=cfg)

        with pytest.raises(AIValidationError):
            ai.suggest_classification(conn, agt, t.title, t.description, ticket_id=t.id)
        with pytest.raises(AIValidationError):
            ai.recommend_priority(conn, agt, t.title, t.description, ticket_id=t.id)
        with pytest.raises(AIValidationError):
            ai.recommend_priority(conn, agt, t.title, t.description, ticket_id=t.id)
        with pytest.raises(AIValidationError):
            ai.summarize_ticket(conn, agt, t.id)

        meta = ai.list_ai_metadata(conn, agt, t.id)
        assert len(meta) == 4
        assert all(m.status == AIMetadataStatus.VALIDATION_FAILED for m in meta)
    finally:
        conn.close()


def test_prompt_privacy_and_role_restrictions(tmp_path: Path) -> None:
    conn, cfg, _, agt, emp1, emp2 = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        cmt_svc = CommentService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Outlook error", description="Mail client shows 0x800ccc error.", category_id=5),
        )
        cmt_svc.add_comment(conn, emp1, t.id, CommentCreate(body="Happened after password reset.", is_internal=False))
        cmt_svc.add_comment(
            conn,
            agt,
            t.id,
            CommentCreate(body="SECRET_INTERNAL_TOKEN_XYZ: AD sync stalled.", is_internal=True),
        )

        fake = FakeOllamaClient(
            [
                json.dumps({"summary": "Public summary only."}),
                json.dumps({"suggested_reply": "Please restart Outlook and sign in again."}),
            ],
            cfg,
        )
        ai = AIAssistantService(ollama_client=fake, config=cfg)

        # Employee summary prompt MUST exclude internal note text
        summary = ai.summarize_ticket(conn, emp1, t.id)
        assert summary.summary == "Public summary only."
        _, emp_prompt = fake.captured_prompts[0]
        assert "SECRET_INTERNAL_TOKEN_XYZ" not in emp_prompt
        assert "Happened after password reset." in emp_prompt

        # Employee blocked from suggest_response AND from other employee's ticket
        with pytest.raises(AuthorizationError):
            ai.suggest_response(conn, emp1, t.id)
        with pytest.raises(AuthorizationError):
            ai.summarize_ticket(conn, emp2, t.id)

        # Agent suggest_response receives internal notes as private context
        draft = ai.suggest_response(conn, agt, t.id)
        assert "restart Outlook" in draft.suggested_reply
        _, agt_prompt = fake.captured_prompts[1]
        assert "SECRET_INTERNAL_TOKEN_XYZ" in agt_prompt
        assert len(cmt_svc.list_comments(conn, emp1, t.id)) == 1  # Draft not auto-posted

        # Metadata RBAC: Employee sees summary only (NOT reply_draft), emp2 blocked
        emp_meta = ai.list_ai_metadata(conn, emp1, t.id)
        assert [m.capability for m in emp_meta] == [AICapability.SUMMARY]
        agt_meta = ai.list_ai_metadata(conn, agt, t.id)
        assert [m.capability for m in agt_meta] == [AICapability.SUMMARY, AICapability.REPLY_DRAFT]
        with pytest.raises(AuthorizationError):
            ai.list_ai_metadata(conn, emp2, t.id)

        # Verify no raw prompts or generated text exist in ai_suggestions table
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ai_suggestions);").fetchall()}
        assert cols == {"id", "ticket_id", "requested_by", "capability", "model_name", "status", "created_at"}
    finally:
        conn.close()


def test_ollama_offline_and_disabled_keep_core_workflows_working(tmp_path: Path) -> None:
    conn, cfg, _, agt, emp1, _ = _setup(tmp_path, ai_enabled=False)
    try:
        tkt_svc = TicketService()
        cmt_svc = CommentService()
        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Offline test", description="Core ticket creation works offline.", category_id=1),
        )

        # Real OllamaClient with AI_ENABLED=false raises AIUnavailableError & records metadata
        ai = AIAssistantService(ollama_client=OllamaClient(cfg), config=cfg)
        with pytest.raises(AIUnavailableError):
            ai.summarize_ticket(conn, emp1, t.id)

        # Unreachable Ollama server when AI_ENABLED=true also fails gracefully
        cfg_on = AppConfig.from_env(
            {"DB_PATH": cfg.db_path, "AI_ENABLED": "true", "OLLAMA_BASE_URL": "http://127.0.0.1:19999", "OLLAMA_TIMEOUT_SECONDS": "1"},
            load_env_file=False,
        )
        ai_on = AIAssistantService(ollama_client=OllamaClient(cfg_on), config=cfg_on)
        with pytest.raises(AIUnavailableError):
            ai_on.recommend_priority(conn, agt, t.title, t.description, ticket_id=t.id)

        # Core ticket workflows continue unaffected
        cmt_svc.add_comment(conn, agt, t.id, CommentCreate(body="Investigating.", is_internal=False))
        resolved = tkt_svc.transition_status(
            conn,
            agt,
            t.id,
            TransitionRequest(next_status=TicketStatus.IN_PROGRESS),
        )
        assert resolved.status == TicketStatus.IN_PROGRESS
    finally:
        conn.close()


def test_dec017_metadata_is_append_only_and_never_mutates_ticket(tmp_path: Path) -> None:
    conn, cfg, _, agt, emp1, _ = _setup(tmp_path)
    try:
        tkt_svc = TicketService()
        cmt_svc = CommentService()
        hist_svc = HistoryService()

        t = tkt_svc.create_ticket(
            conn,
            emp1,
            TicketCreate(title="Printer jam", description="Office printer jams every page.", category_id=1),
        )
        initial_comments_count = len(cmt_svc.list_comments(conn, agt, t.id))
        initial_history_count = len(hist_svc.list_ticket_history(conn, agt, t.id))

        fake = FakeOllamaClient(
            [
                json.dumps({"suggested_reply": "Please check tray 2 for jammed paper."}),
                json.dumps({"summary": "Employee reports recurring printer paper jam."}),
            ],
            cfg,
        )
        ai = AIAssistantService(ollama_client=fake, config=cfg)

        # 1. Generate reply draft -> records 'generated'
        ai.suggest_response(conn, agt, t.id)
        meta_after_gen1 = ai.list_ai_metadata(conn, agt, t.id)
        assert len(meta_after_gen1) == 1
        gen1 = meta_after_gen1[0]
        assert gen1.capability == AICapability.REPLY_DRAFT
        assert gen1.status == AIMetadataStatus.GENERATED

        # 2. Call record_user_decision(accepted=True) -> appends new 'accepted' row
        accepted_row = ai.record_user_decision(
            conn, agt, ticket_id=t.id, capability=AICapability.REPLY_DRAFT, accepted=True
        )
        assert accepted_row.id != gen1.id
        assert accepted_row.status == AIMetadataStatus.ACCEPTED

        meta_after_accept = ai.list_ai_metadata(conn, agt, t.id)
        assert len(meta_after_accept) == 2
        assert meta_after_accept[0] == gen1  # Original 'generated' record unchanged
        assert meta_after_accept[1].id == accepted_row.id
        assert meta_after_accept[1].status == AIMetadataStatus.ACCEPTED

        # 3. Generate summary -> records 'generated', then record_user_decision(accepted=False)
        ai.summarize_ticket(conn, emp1, t.id)
        meta_after_gen2 = ai.list_ai_metadata(conn, agt, t.id)
        assert len(meta_after_gen2) == 3
        gen2 = meta_after_gen2[2]
        assert gen2.capability == AICapability.SUMMARY
        assert gen2.status == AIMetadataStatus.GENERATED

        rejected_row = ai.record_user_decision(
            conn, emp1, ticket_id=t.id, capability=AICapability.SUMMARY, accepted=False
        )
        assert rejected_row.id != gen2.id
        assert rejected_row.status == AIMetadataStatus.REJECTED

        meta_after_reject = ai.list_ai_metadata(conn, agt, t.id)
        assert len(meta_after_reject) == 4
        assert meta_after_reject[0] == gen1
        assert meta_after_reject[2] == gen2  # Original 'generated' record unchanged
        assert meta_after_reject[3].id == rejected_row.id
        assert meta_after_reject[3].status == AIMetadataStatus.REJECTED

        # 4 & 5. Ticket status, assignment, comments, and ticket_history remain untouched
        reloaded = tkt_svc.get_ticket(conn, agt, t.id).ticket
        assert reloaded.status == TicketStatus.OPEN
        assert reloaded.assigned_to is None
        assert len(cmt_svc.list_comments(conn, agt, t.id)) == initial_comments_count
        assert len(hist_svc.list_ticket_history(conn, agt, t.id)) == initial_history_count
    finally:
        conn.close()
