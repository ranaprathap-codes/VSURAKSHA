"""Database access (Slice 3 decision per DOC-14 §21: psycopg2 + thin repositories;
Supabase migrations remain the sole schema authority — no Alembic).

Two execution modes:
  * user_context(): per-request transaction where RLS applies. We connect as the
    backend role and switch with SET LOCAL ROLE authenticated + request.jwt.claims,
    mirroring PostgREST. Even a backend bug cannot cross tenant/user boundaries.
  * service_context(): privileged operations (admin, workers, publication) run as
    the connection role; EVERY call must enforce authorization explicitly (DOC-13 §5.3).
"""

import json
import threading
from contextlib import contextmanager

import psycopg2
import psycopg2.extensions
import psycopg2.extras
import psycopg2.pool

from app.core.config import settings

psycopg2.extras.register_uuid()

_pool: psycopg2.pool.ThreadedConnectionPool | None = None
_pool_lock = threading.Lock()


def init_pool() -> None:
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=settings.db_pool_min,
                maxconn=settings.db_pool_max,
                dsn=settings.database_url,
            )


def close_pool() -> None:
    global _pool
    with _pool_lock:
        if _pool is not None:
            _pool.closeall()
            _pool = None


def _get_conn() -> psycopg2.extensions.connection:
    if _pool is None:
        init_pool()
    return _pool.getconn()


def _put_conn(conn) -> None:
    _pool.putconn(conn)


@contextmanager
def user_context(claims: dict):
    """Transaction-boundary context applying RLS for the authenticated actor.

    claims: the verified JWT payload (must contain sub and role).
    """
    conn = _get_conn()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SET LOCAL ROLE authenticated")
                cur.execute(
                    "SELECT set_config('request.jwt.claims', %s, true)",
                    (json.dumps({"sub": claims.get("sub"), "role": "authenticated"}),),
                )
            yield conn
    finally:
        _put_conn(conn)


@contextmanager
def service_context():
    """Privileged transaction for backend-authoritative operations.

    The backend must enforce authentication, roles, permissions, tenant
    membership, resource ownership and workflow state on every operation.
    """
    conn = _get_conn()
    try:
        with conn:
            yield conn
    finally:
        _put_conn(conn)


def fetch_all(cur_or_conn, query, params=None):
    """Execute a query and return dicts. Accepts a cursor or a connection."""
    if isinstance(cur_or_conn, psycopg2.extensions.connection):
        with cur_or_conn.cursor() as cur:
            return _fetch_all_cursor(cur, query, params)
    return _fetch_all_cursor(cur_or_conn, query, params)


def _fetch_all_cursor(cur, query, params=None):
    cur.execute(query, params or ())
    columns = [d[0] for d in cur.description]
    return [dict(zip(columns, row, strict=False)) for row in cur.fetchall()]


def fetch_one(cur_or_conn, query, params=None):
    rows = fetch_all(cur_or_conn, query, params)
    return rows[0] if rows else None
