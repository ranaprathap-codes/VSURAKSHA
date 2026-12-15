"""API integration tests (Slice 3).

Runs the FastAPI app in-process against a dedicated test database
(vsuraksha_api_test) with JWT verification pointed at a test HS256 secret so
tokens exercise the real verification code path. RLS applies to user-context
queries exactly as in production.

Environment variables are set BEFORE any app import so the settings singleton
reads the test configuration (pydantic-settings reads env at instantiation).
"""

import os
import pathlib
import time
import uuid
from contextlib import contextmanager

import psycopg2.extras
import pytest

# Make psycopg2 adapt uuid.UUID parameters transparently.
psycopg2.extras.register_uuid()

BACKEND_ROOT = pathlib.Path(__file__).resolve().parents[2]

TEST_JWT_SECRET = "test-only-signing-secret-not-a-production-value!!"
TEST_ISSUER = "https://test-issuer.example.invalid/auth/v1"
API_TEST_DSN = "host=localhost port=54329 dbname=vsuraksha_api_test user=postgres"

# Test configuration via environment — must precede any `app.*` import.
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = API_TEST_DSN
os.environ["SUPABASE_JWT_SECRET"] = TEST_JWT_SECRET
os.environ["JWT_ISSUER"] = TEST_ISSUER
os.environ["JWT_AUDIENCE"] = "authenticated"
os.environ["JWT_ALGORITHMS"] = "HS256"
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
os.environ["CORS_ORIGINS"] = "http://localhost:3000"

ALICE = uuid.UUID("11111111-1111-4111-8111-111111111111")
BOB = uuid.UUID("22222222-2222-4222-8222-222222222222")
ORG_A = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
ORG_B = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")


def _prepare_database():
    """Fresh vsuraksha_api_test with emulation + migrations + seed."""
    import psycopg2

    db_tests_dir = pathlib.Path(__file__).resolve().parent.parent / "db"
    emulation = (db_tests_dir / "supabase_emulation.sql").read_text(encoding="utf-8")
    seed = (BACKEND_ROOT.parent / "supabase" / "seed.sql").read_text(encoding="utf-8")
    migrations = sorted((BACKEND_ROOT.parent / "supabase" / "migrations").glob("*.sql"))

    admin = psycopg2.connect("host=localhost port=54329 dbname=postgres user=postgres")
    admin.autocommit = True
    with admin.cursor() as cur:
        cur.execute("DROP DATABASE IF EXISTS vsuraksha_api_test")
        cur.execute("CREATE DATABASE vsuraksha_api_test")
    admin.close()

    conn = psycopg2.connect(API_TEST_DSN)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(emulation)
        for path in migrations:
            cur.execute(path.read_text(encoding="utf-8"))
        cur.execute(seed)
    conn.close()


def _ensure_test_roles():
    """Insert moderator/analyst identities used by the API tests."""
    import psycopg2

    moderator_id = uuid.UUID("33333333-3333-4333-8333-333333333333")
    analyst_id = uuid.UUID("44444444-4444-4444-8444-444444444444")
    conn = psycopg2.connect(API_TEST_DSN)
    conn.autocommit = True
    with conn.cursor() as cur:
        for user_id, email in ((moderator_id, "moderator@example.test"),
                               (analyst_id, "analyst@example.test")):
            cur.execute(
                "insert into auth.users (id, email) values (%s, %s) on conflict (id) do nothing",
                (user_id, email),
            )
            cur.execute(
                "insert into identity.profiles (id, display_name) values (%s, %s)"
                " on conflict (id) do nothing",
                (user_id, email.split("@")[0].title()),
            )
        cur.execute(
            "insert into identity.user_roles (user_id, role_id)"
            " select %s, id from identity.roles where role_key = 'moderator'"
            " on conflict do nothing",
            (moderator_id,),
        )
        cur.execute(
            "insert into identity.user_roles (user_id, role_id)"
            " select %s, id from identity.roles where role_key = 'security_analyst'"
            " on conflict do nothing",
            (analyst_id,),
        )
    conn.close()
    return moderator_id, analyst_id


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    """The limiter is in-process state; clear it around every test so tests stay
    order-independent (test_rate_limit_on_reports exercises it explicitly)."""
    from app.core import rate_limit as rl

    rl._hits.clear()
    yield
    rl._hits.clear()


@pytest.fixture(scope="session")
def api_client():
    from fastapi.testclient import TestClient

    _prepare_database()
    moderator_id, _analyst_id = _ensure_test_roles()

    from app.main import app

    with TestClient(app) as client:
        # Expose role identities for header fixtures.
        client.moderator_headers = {
            "Authorization": f"Bearer {make_token(moderator_id)}"
        }
        client.analyst_headers = {
            "Authorization": f"Bearer {make_token(_analyst_id)}"
        }
        yield client


def make_token(user_id, role="authenticated"):
    import jwt as pyjwt

    now = int(time.time())
    return pyjwt.encode(
        {
            "sub": str(user_id),
            "role": role,
            "email": f"{user_id}@example.test",
            "iat": now,
            "exp": now + 3600,
            "iss": TEST_ISSUER,
            "aud": "authenticated",
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


@contextmanager
def auth_headers(user_id):
    yield {"Authorization": f"Bearer {make_token(user_id)}"}


@pytest.fixture()
def alice_headers():
    return {"Authorization": f"Bearer {make_token(ALICE)}"}


@pytest.fixture()
def bob_headers():
    return {"Authorization": f"Bearer {make_token(BOB)}"}


@pytest.fixture(scope="session")
def moderator_token(api_client):
    return api_client.moderator_headers


@pytest.fixture(scope="session")
def analyst_token(api_client):
    return api_client.analyst_headers
