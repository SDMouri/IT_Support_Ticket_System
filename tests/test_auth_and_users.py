"""Comprehensive Phase 9 tests: Auth, Users, Lockout, Seeding, RBAC, and Offline AI independence."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError as PydanticValidationError

from config.settings import AppConfig
from database.connection import get_connection
from database.migrator import apply_migrations
from database.seed import seed_default_categories
from repositories.user_repo import UserRepository
from schemas.auth import ActorContext, LoginRequest
from schemas.enums import Role
from schemas.user import UserActiveUpdate, UserCreate, UserRoleUpdate
from services.auth_service import AuthService
from services.user_service import UserService
from utils.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    ValidationError,
)
from utils.security import hash_password, verify_password

TEST_ITERATIONS = 1_000
VALID_PASS = "correct horse battery staple"  # 28 chars, no special symbol required


def _test_config(tmp_path: Path, **overrides: str) -> AppConfig:
    env = {
        "APP_ENV": "testing",
        "DB_PATH": str(tmp_path / "auth_test.db"),
        "PBKDF2_ITERATIONS": str(TEST_ITERATIONS),
        "LOGIN_MAX_ATTEMPTS": "5",
        "LOGIN_LOCKOUT_SECONDS": "300",
        "AI_ENABLED": "false",
        "OLLAMA_BASE_URL": "http://127.0.0.1:19999",
    }
    env.update(overrides)
    return AppConfig.from_env(env, load_env_file=False)


def _init_db(tmp_path: Path, **cfg_overrides: str) -> tuple[sqlite3.Connection, AppConfig]:
    cfg = _test_config(tmp_path, **cfg_overrides)
    conn = get_connection(cfg.db_path)
    apply_migrations(conn)
    seed_default_categories(conn)
    return conn, cfg


def _seed_admin(conn: sqlite3.Connection, cfg: AppConfig, username: str = "admin1") -> ActorContext:
    repo = UserRepository()
    pw_hash, pw_salt = hash_password(VALID_PASS, iterations=cfg.pbkdf2_iterations)
    dto = repo.create_user(
        conn,
        username=username.strip().lower(),
        role=Role.ADMIN,
        password_hash=pw_hash,
        password_salt=pw_salt,
        now="2026-12-23T00:00:00Z",
    )
    return ActorContext(id=dto.id, username=dto.username, role=dto.role, is_active=True)


# ---------------------------------------------------------------------------
# 1. Username & Password Validation (DEC-011)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  Alice.Smith_1-2  ", "alice.smith_1-2"),
        ("a" * 3, "aaa"),
        ("  " + "b" * 32 + "  ", "b" * 32),
    ],
)
def test_user_create_accepts_valid_usernames_and_normalizes(raw: str, expected: str) -> None:
    payload = UserCreate(username=raw, role=Role.EMPLOYEE, password=VALID_PASS)
    assert payload.username == expected


@pytest.mark.parametrize(
    "bad_username",
    [
        "",
        "ab",
        "a" * 33,
        ".alice",
        "_alice",
        "-alice",
        "alice smith",
        "alice@corp.com",
    ],
)
def test_user_create_rejects_invalid_usernames(bad_username: str) -> None:
    with pytest.raises(PydanticValidationError):
        UserCreate(username=bad_username, role=Role.EMPLOYEE, password=VALID_PASS)


def test_user_create_enforces_15_to_128_password_without_composition_rules() -> None:
    # 15 lowercase letters only — must be allowed (no mandatory symbols/digits/uppercase)
    ok = UserCreate(username="alice", role=Role.EMPLOYEE, password="a" * 15)
    assert len(ok.password) == 15

    ok_max = UserCreate(username="alice", role=Role.EMPLOYEE, password="a" * 128)
    assert len(ok_max.password) == 128

    # 14 chars -> rejected
    with pytest.raises(PydanticValidationError):
        UserCreate(username="alice", role=Role.EMPLOYEE, password="a" * 14)

    # 129 chars -> rejected
    with pytest.raises(PydanticValidationError):
        UserCreate(username="alice", role=Role.EMPLOYEE, password="a" * 129)

    # 15 spaces only -> rejected
    with pytest.raises(PydanticValidationError):
        UserCreate(username="alice", role=Role.EMPLOYEE, password=" " * 15)


# ---------------------------------------------------------------------------
# 2. Password Hashing & Configurable PBKDF2 Iterations
# ---------------------------------------------------------------------------


def test_pbkdf2_unique_salt_and_configurable_iterations(tmp_path: Path) -> None:
    conn, cfg = _init_db(tmp_path, PBKDF2_ITERATIONS="1500")
    try:
        admin = _seed_admin(conn, cfg)
        user_svc = UserService()
        u1 = user_svc.create_user(
            conn, admin, UserCreate(username="userone", role=Role.EMPLOYEE, password=VALID_PASS), cfg
        )
        u2 = user_svc.create_user(
            conn, admin, UserCreate(username="usertwo", role=Role.EMPLOYEE, password=VALID_PASS), cfg
        )
        repo = UserRepository()
        r1 = repo.get_auth_record_by_username(conn, u1.username)
        r2 = repo.get_auth_record_by_username(conn, u2.username)
        assert r1 is not None and r2 is not None
        assert r1.password_salt != r2.password_salt
        assert r1.password_hash != r2.password_hash
        assert verify_password(VALID_PASS, r1.password_hash, r1.password_salt, iterations=1500)
        # Wrong iteration count must not verify
        assert not verify_password(VALID_PASS, r1.password_hash, r1.password_salt, iterations=1000)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 3. Explicit Account Seeding (Never Silent)
# ---------------------------------------------------------------------------


def test_explicit_seeding_disabled_creates_zero_accounts(tmp_path: Path) -> None:
    conn, cfg = _init_db(
        tmp_path,
        SEED_DEMO_DATA="false",
        SEED_ADMIN_USERNAME="admin1",
        SEED_ADMIN_PASSWORD=VALID_PASS,
    )
    try:
        created = AuthService().seed_starter_accounts(conn, cfg)
        assert created == 0
        assert UserRepository().list_users(conn) == []
    finally:
        conn.close()


def test_explicit_seeding_enabled_creates_accounts_idempotently(tmp_path: Path) -> None:
    conn, cfg = _init_db(
        tmp_path,
        SEED_DEMO_DATA="true",
        SEED_ADMIN_USERNAME="Admin.One",
        SEED_ADMIN_PASSWORD=VALID_PASS,
        SEED_AGENT_USERNAME="agent1",
        SEED_AGENT_PASSWORD=VALID_PASS,
        SEED_EMPLOYEE_USERNAME="emp1",
        SEED_EMPLOYEE_PASSWORD=VALID_PASS,
    )
    try:
        auth = AuthService()
        assert auth.seed_starter_accounts(conn, cfg) == 3
        assert auth.seed_starter_accounts(conn, cfg) == 0
        users = UserRepository().list_users(conn)
        assert [(u.username, u.role) for u in users] == [
            ("admin.one", Role.ADMIN),
            ("agent1", Role.AGENT),
            ("emp1", Role.EMPLOYEE),
        ]
    finally:
        conn.close()


def test_explicit_seeding_rejects_incomplete_or_weak_credentials(tmp_path: Path) -> None:
    conn, cfg = _init_db(
        tmp_path,
        SEED_DEMO_DATA="true",
        SEED_ADMIN_USERNAME="admin1",
        SEED_ADMIN_PASSWORD="",
    )
    try:
        with pytest.raises(ValidationError):
            AuthService().seed_starter_accounts(conn, cfg)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 4. Login, Case-Insensitivity, Lockout (5 attempts / 300s), & Inactive Users
# ---------------------------------------------------------------------------


def test_login_case_insensitive_and_logout_clears_session(tmp_path: Path) -> None:
    conn, cfg = _init_db(tmp_path)
    try:
        _seed_admin(conn, cfg, username="Alice.Admin")
        auth = AuthService()
        actor = auth.login(
            conn,
            LoginRequest(username="  ALICE.ADMIN  ", password=VALID_PASS),
            cfg,
        )
        assert actor.username == "alice.admin"
        assert actor.role == Role.ADMIN

        session: dict[str, object] = {"actor_context": actor, "ai_suggestion_cache": {"k": "v"}}
        auth.logout(session)
        assert session == {}
    finally:
        conn.close()


def test_failed_login_lockout_5_attempts_and_300s_expiry(tmp_path: Path) -> None:
    conn, cfg = _init_db(tmp_path)
    try:
        _seed_admin(conn, cfg, username="alice")
        auth = AuthService()
        repo = UserRepository()
        t0 = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)

        # Attempts 1..4 fail with generic invalid credentials
        for i in range(4):
            with pytest.raises(AuthenticationError, match="Invalid username or password"):
                auth.login(
                    conn,
                    LoginRequest(username="ALICE", password="wrong password long enough"),
                    cfg,
                    now=t0 + timedelta(seconds=i),
                )

        # Attempt 5 triggers 300s persistent lockout
        with pytest.raises(AuthenticationError, match="Too many failed login attempts"):
            auth.login(
                conn,
                LoginRequest(username="alice", password="wrong password long enough"),
                cfg,
                now=t0 + timedelta(seconds=10),
            )

        lockout = repo.get_lockout(conn, "alice")
        assert lockout is not None
        assert lockout.failed_attempts == 5
        assert lockout.locked_until is not None

        # Even the CORRECT password is blocked during the 300-second window (e.g. at +299s)
        with pytest.raises(AuthenticationError, match="Too many failed login attempts"):
            auth.login(
                conn,
                LoginRequest(username="alice", password=VALID_PASS),
                cfg,
                now=t0 + timedelta(seconds=10 + 299),
            )

        # At +300s lockout expires and valid login succeeds & clears lockout
        actor = auth.login(
            conn,
            LoginRequest(username="alice", password=VALID_PASS),
            cfg,
            now=t0 + timedelta(seconds=10 + 300),
        )
        assert actor.username == "alice"
        assert repo.get_lockout(conn, "alice") is None
    finally:
        conn.close()


def test_inactive_user_cannot_login_or_pass_verify_active_actor(tmp_path: Path) -> None:
    conn, cfg = _init_db(tmp_path)
    try:
        admin = _seed_admin(conn, cfg)
        user_svc = UserService()
        auth = AuthService()

        emp = user_svc.create_user(
            conn, admin, UserCreate(username="emp1", role=Role.EMPLOYEE, password=VALID_PASS), cfg
        )
        emp_actor = auth.login(conn, LoginRequest(username="emp1", password=VALID_PASS), cfg)

        user_svc.set_user_active(conn, admin, emp.id, UserActiveUpdate(is_active=False))

        with pytest.raises(AuthenticationError, match="deactivated"):
            auth.login(conn, LoginRequest(username="emp1", password=VALID_PASS), cfg)

        with pytest.raises(AuthenticationError):
            auth.verify_active_actor(conn, emp_actor)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 5. RBAC Enforcement & Last-Active-Admin Protection
# ---------------------------------------------------------------------------


def test_user_management_rbac_blocks_non_admins(tmp_path: Path) -> None:
    conn, cfg = _init_db(tmp_path)
    try:
        admin = _seed_admin(conn, cfg)
        user_svc = UserService()
        emp = user_svc.create_user(
            conn, admin, UserCreate(username="emp1", role=Role.EMPLOYEE, password=VALID_PASS), cfg
        )
        agent = user_svc.create_user(
            conn, admin, UserCreate(username="agent1", role=Role.AGENT, password=VALID_PASS), cfg
        )
        emp_actor = ActorContext(id=emp.id, username=emp.username, role=Role.EMPLOYEE)
        agent_actor = ActorContext(id=agent.id, username=agent.username, role=Role.AGENT)

        for non_admin in (None, emp_actor, agent_actor):
            exc_type = AuthenticationError if non_admin is None else AuthorizationError
            with pytest.raises(exc_type):
                user_svc.list_users(conn, non_admin)
            with pytest.raises(exc_type):
                user_svc.create_user(
                    conn,
                    non_admin,
                    UserCreate(username="other", role=Role.EMPLOYEE, password=VALID_PASS),
                    cfg,
                )
            with pytest.raises(exc_type):
                user_svc.update_user_role(conn, non_admin, emp.id, UserRoleUpdate(role=Role.ADMIN))
            with pytest.raises(exc_type):
                user_svc.set_user_active(conn, non_admin, emp.id, UserActiveUpdate(is_active=False))

        # Case-insensitive duplicate username rejected
        with pytest.raises(ConflictError):
            user_svc.create_user(
                conn, admin, UserCreate(username="EMP1", role=Role.EMPLOYEE, password=VALID_PASS), cfg
            )
    finally:
        conn.close()


def test_last_active_admin_cannot_be_deactivated_or_demoted(tmp_path: Path) -> None:
    conn, cfg = _init_db(tmp_path)
    try:
        admin1 = _seed_admin(conn, cfg, username="admin1")
        user_svc = UserService()

        with pytest.raises(BusinessRuleError, match="last remaining active Admin"):
            user_svc.set_user_active(conn, admin1, admin1.id, UserActiveUpdate(is_active=False))

        with pytest.raises(BusinessRuleError, match="last remaining active Admin"):
            user_svc.update_user_role(conn, admin1, admin1.id, UserRoleUpdate(role=Role.AGENT))

        # Creating a second active Admin allows demoting/deactivating admin1
        admin2 = user_svc.create_user(
            conn, admin1, UserCreate(username="admin2", role=Role.ADMIN, password=VALID_PASS), cfg
        )
        updated = user_svc.set_user_active(conn, admin1, admin1.id, UserActiveUpdate(is_active=False))
        assert updated.is_active is False

        # Now admin2 is the last active Admin and must be protected
        admin2_actor = ActorContext(id=admin2.id, username=admin2.username, role=Role.ADMIN)
        with pytest.raises(BusinessRuleError, match="last remaining active Admin"):
            user_svc.update_user_role(conn, admin2_actor, admin2.id, UserRoleUpdate(role=Role.EMPLOYEE))
    finally:
        conn.close()


def test_auth_and_user_management_work_without_ollama(tmp_path: Path) -> None:
    # Unreachable Ollama URL + AI_ENABLED=false must not affect auth/user flows
    conn, cfg = _init_db(
        tmp_path,
        AI_ENABLED="false",
        OLLAMA_BASE_URL="http://127.0.0.1:19999",
    )
    try:
        admin = _seed_admin(conn, cfg)
        user_svc = UserService()
        auth = AuthService()
        created = user_svc.create_user(
            conn, admin, UserCreate(username="offline_emp", role=Role.EMPLOYEE, password=VALID_PASS), cfg
        )
        actor = auth.login(conn, LoginRequest(username="offline_emp", password=VALID_PASS), cfg)
        assert actor.id == created.id
        assert actor.role == Role.EMPLOYEE
    finally:
        conn.close()
