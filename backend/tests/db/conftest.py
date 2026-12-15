"""Slice 2 database test harness.

Executes the supabase/migrations/*.sql set against a local PostgreSQL instance
(fresh data dir, port 54329, trust auth) and provides actor-emulation helpers so
RLS policies are tested as real users/tenants — never only as administrator or
service-role (DOC-13 §18, DOC-19 §8.3).
"""

import json
import os
import pathlib
import subprocess
import time
import uuid
from contextlib import contextmanager

import psycopg2
import psycopg2.extras
import pytest
from psycopg2 import sql

# Make psycopg2 adapt uuid.UUID parameters transparently.
psycopg2.extras.register_uuid()

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
SEED_SQL = REPO_ROOT / "supabase" / "seed.sql"
EMULATION_SQL = pathlib.Path(__file__).parent / "supabase_emulation.sql"

PG_BIN = pathlib.Path(r"C:\Program Files\PostgreSQL\18\bin")
# Outside OneDrive and outside volatile temp: survives restarts, never committed.
PGDATA = pathlib.Path(r"C:\Users\ranap\.vsuraksha-pg\pgdata")
PG_PORT = 54329
DB_TEST_NAME = os.environ.get("VSURAKSHA_DB_TEST_NAME", "vsuraksha_test")

ADMIN_DSN = f"host=localhost port={PG_PORT} dbname={DB_TEST_NAME} user=postgres"


def _pg_ready() -> bool:
    result = subprocess.run(
        [str(PG_BIN / "pg_isready.exe"), "-h", "localhost", "-p", str(PG_PORT)],
        capture_output=True,
    )
    return b"accepting connections" in result.stdout


@pytest.fixture(scope="session")
def pg_cluster():
    """Ensure a local PostgreSQL cluster exists and is running (self-healing:
    survives machine restarts; data dir is not in OneDrive or volatile temp)."""
    if not (PGDATA / "PG_VERSION").exists():
        PGDATA.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [str(PG_BIN / "initdb.exe"), "-D", str(PGDATA), "-U", "postgres",
             "-A", "trust", "-E", "UTF8"],
            check=True, capture_output=True,
        )
    if not _pg_ready():
        subprocess.run(
            [str(PG_BIN / "pg_ctl.exe"), "-D", str(PGDATA),
             "-o", f"-p {PG_PORT}", "-l", str(PGDATA / "server.log"), "start"],
            check=True, capture_output=True, timeout=90,
        )
        for _ in range(30):
            if _pg_ready():
                break
            time.sleep(1)
    assert _pg_ready(), "local PostgreSQL test cluster failed to start"
    yield

# Deterministic IDs created by supabase/seed.sql.
ALICE = uuid.UUID("11111111-1111-4111-8111-111111111111")
BOB = uuid.UUID("22222222-2222-4222-8222-222222222222")
ORG_A = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
ORG_B = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
DEMO_REPORT = uuid.UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc")
DEMO_THREAT = uuid.UUID("dddddddd-dddd-4ddd-8ddd-dddddddddddd")
DEMO_ARTICLE = uuid.UUID("eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee")
DEMO_QUIZ = uuid.UUID("ffffffff-ffff-4fff-8fff-ffffffffffff")
DEMO_SCENARIO = uuid.UUID("abababab-abab-4bab-8bab-abababababab")


@pytest.fixture(scope="session")
def migrated_db(pg_cluster):
    """Recreate the test database and apply emulation + all migrations + seed."""
    admin = psycopg2.connect(f"host=localhost port={PG_PORT} dbname=postgres user=postgres")
    admin.autocommit = True
    with admin.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS {DB_TEST_NAME}")
        cur.execute(f"CREATE DATABASE {DB_TEST_NAME}")
    admin.close()

    conn = psycopg2.connect(ADMIN_DSN)
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute(EMULATION_SQL.read_text(encoding="utf-8"))

    migrations = sorted(MIGRATIONS_DIR.glob("*.sql"))
    assert len(migrations) >= 18, f"expected >= 18 migrations, found {len(migrations)}"
    for path in migrations:
        try:
            cur.execute(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"migration failed: {path.name}: {exc}") from exc

    cur.execute(SEED_SQL.read_text(encoding="utf-8"))

    # Sanity: every documented schema exists.
    cur.execute(
        "select nspname from pg_namespace where nspname = any(%s)",
        (["shared", "identity", "enterprise", "network", "intelligence", "verification",
          "disclosure", "awareness", "lab", "assurance", "audit", "storage", "auth"],),
    )
    found = {row[0] for row in cur.fetchall()}
    missing = {"shared", "identity", "enterprise", "network", "intelligence", "verification",
               "disclosure", "awareness", "lab", "assurance", "audit"} - found
    assert not missing, f"missing schemas after migrations: {missing}"

    yield conn
    conn.close()


@pytest.fixture()
def db(migrated_db):
    """Transactional per-test connection; every test runs inside a rolled-back
    transaction so tests are order-independent and never persist data."""
    conn = psycopg2.connect(ADMIN_DSN)
    conn.autocommit = False
    yield conn
    conn.rollback()
    conn.close()


@contextmanager
def actor(conn, user_id=None, role="authenticated"):
    """Run statements as an emulated Supabase actor (anon/authenticated/service).

    Mirrors how PostgREST presents requests: role switch + request.jwt.claims GUC.
    Import this directly from conftest in tests (it is not a pytest fixture).

    A savepoint wraps the block: when an expected denial aborts the transaction
    (RLS violation, insufficient privilege), the block rolls back to the savepoint
    so the surrounding test transaction stays usable, and the previous role is
    restored (safe for nesting).
    """
    cur = conn.cursor()
    sp = f"sp_{uuid.uuid4().hex[:12]}"
    cur.execute("select current_user")
    prev_role = cur.fetchone()[0]
    # Capture prior JWT claims so nested actor blocks restore them on exit
    # (set_config(..., is_local => true) survives RELEASE SAVEPOINT).
    cur.execute("select current_setting('request.jwt.claims', true)")
    prev_claims = cur.fetchone()[0]
    cur.execute(sql.SQL("SAVEPOINT {}").format(sql.Identifier(sp)))
    try:
        if role == "anon":
            cur.execute("SET ROLE anon")
            claims = {"role": "anon"}
        elif role == "service":
            cur.execute("SET ROLE service_role")
            claims = {"role": "service_role"}
        else:
            cur.execute("SET ROLE authenticated")
            claims = {"sub": str(user_id), "role": "authenticated"}
        cur.execute("SELECT set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))
        yield cur
        # Tests may catch an expected denial INSIDE the block (pytest.raises),
        # leaving the transaction aborted. Heal via savepoint instead of release.
        if conn.info.transaction_status == psycopg2.extensions.TRANSACTION_STATUS_INERROR:
            cur.execute(sql.SQL("ROLLBACK TO SAVEPOINT {}").format(sql.Identifier(sp)))
        else:
            cur.execute(sql.SQL("RELEASE SAVEPOINT {}").format(sql.Identifier(sp)))
    except Exception:
        cur.execute(sql.SQL("ROLLBACK TO SAVEPOINT {}").format(sql.Identifier(sp)))
        raise
    finally:
        cur.execute(sql.SQL("SET ROLE {}").format(sql.Identifier(prev_role)))
        cur.execute("SELECT set_config('request.jwt.claims', %s, true)", (prev_claims,))


@pytest.fixture()
def org_member(db):
    """Create a fresh active member in Org A; returns (user_id, email)."""
    user_id = uuid.uuid4()
    with db.cursor() as cur:
        cur.execute(
            "insert into auth.users (id, email) values (%s, %s)",
            (user_id, f"{user_id}@example.test"),
        )
        cur.execute(
            "insert into identity.profiles (id, display_name) values (%s, %s)",
            (user_id, f"Test User {str(user_id)[:8]}"),
        )
        cur.execute(
            "insert into enterprise.organization_members (organization_id, user_id,"
            " membership_role, membership_status, joined_at) values (%s, %s, 'analyst', 'active', now())",
            (ORG_A, user_id),
        )
    return user_id


@pytest.fixture()
def outsider(db):
    """Create an authenticated user with no organization membership."""
    user_id = uuid.uuid4()
    with db.cursor() as cur:
        cur.execute(
            "insert into auth.users (id, email) values (%s, %s)",
            (user_id, f"{user_id}@example.test"),
        )
        cur.execute(
            "insert into identity.profiles (id, display_name) values (%s, %s)",
            (user_id, f"Outsider {str(user_id)[:8]}"),
        )
    return user_id


@pytest.fixture()
def reviewer(db):
    """Create a user holding the moderator global role."""
    user_id = uuid.uuid4()
    with db.cursor() as cur:
        cur.execute(
            "insert into auth.users (id, email) values (%s, %s)",
            (user_id, f"{user_id}@example.test"),
        )
        cur.execute(
            "insert into identity.profiles (id, display_name) values (%s, %s)",
            (user_id, f"Reviewer {str(user_id)[:8]}"),
        )
        cur.execute(
            "insert into identity.user_roles (user_id, role_id)"
            " select %s, id from identity.roles where role_key = 'moderator'",
            (user_id,),
        )
    return user_id
