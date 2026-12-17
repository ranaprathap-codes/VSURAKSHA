"""Ensure local dev demo personas exist and print HS256 bearer JWTs for testing.

Usage (from V-SURAKSHA/backend):
    python scripts/local_tokens.py
"""

from __future__ import annotations

import pathlib
import sys
import time
import uuid

import jwt
import psycopg2
import psycopg2.extras

psycopg2.extras.register_uuid()

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402

PERSONAS = [
    ("11111111-1111-4111-8111-111111111111", "demo-alice@example.com", "Demo Alice", "alice", ["registered_user"], False),
    ("33333333-3333-4333-8333-333333333333", "demo-moderator@example.com", "Demo Moderator", "moderator", ["moderator"], False),
    ("44444444-4444-4444-8444-444444444444", "demo-analyst@example.com", "Demo Analyst", "analyst", ["security_analyst"], False),
    ("55555555-5555-4555-8555-555555555555", "demo-admin@example.com", "Demo Platform Admin", "platformadmin", ["platform_admin"], True),
]
ORG_A = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")


def ensure_personas() -> None:
    conn = psycopg2.connect(settings.database_url)
    conn.autocommit = True
    with conn.cursor() as cur:
        for uid_str, email, display_name, username, roles, make_org_owner in PERSONAS:
            uid = uuid.UUID(uid_str)
            cur.execute(
                "insert into auth.users (id, email) values (%s, %s) on conflict (id) do nothing",
                (uid, email),
            )
            cur.execute(
                "insert into identity.profiles (id, display_name, username) values (%s, %s, %s)"
                " on conflict (id) do update set display_name = excluded.display_name",
                (uid, display_name, username),
            )
            for role_key in roles:
                cur.execute(
                    "insert into identity.user_roles (user_id, role_id)"
                    " select %s, id from identity.roles where role_key = %s"
                    " on conflict do nothing",
                    (uid, role_key),
                )
            if make_org_owner:
                cur.execute(
                    "insert into enterprise.organization_members"
                    " (organization_id, user_id, membership_role, membership_status, joined_at)"
                    " values (%s, %s, 'owner', 'active', now())"
                    " on conflict do nothing",
                    (ORG_A, uid),
                )
    conn.close()


def mint_token(uid_str: str, email: str, ttl_seconds: int = 86400) -> str:
    if not settings.supabase_jwt_secret:
        raise RuntimeError("SUPABASE_JWT_SECRET is not set in backend/.env")
    now = int(time.time())
    return jwt.encode(
        {
            "sub": uid_str,
            "role": "authenticated",
            "email": email,
            "iat": now,
            "exp": now + ttl_seconds,
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        },
        settings.supabase_jwt_secret,
        algorithm="HS256",
    )


if __name__ == "__main__":
    ensure_personas()
    for uid_str, email, display_name, _u, roles, _org in PERSONAS:
        tok = mint_token(uid_str, email)
        print(f"=== {display_name} ({email} | roles={','.join(roles)}) ===")
        print(tok)
        print()
