"""FastAPI dependencies: authentication, actor context, tenant resolution."""

import json
from contextlib import contextmanager

from fastapi import Depends, Request

from app.core.database import service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, load_actor
from app.core.security import verify_access_token


def _bearer_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise AppError(
            code=ErrorCodes.AUTHENTICATION_REQUIRED,
            message="Authentication required.",
            status_code=401,
        )
    return header[7:].strip()


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "req_unknown")


def get_actor(request: Request, token: str = Depends(_bearer_token)) -> Actor:
    """Verify the JWT, then load authoritative roles/memberships from the database."""
    claims = verify_access_token(token)
    # Store verified claims on state so user-context DB work can apply RLS.
    request.state.jwt_claims = {
        "sub": claims.subject,
        "role": "authenticated",
        "email": claims.email,
    }
    with service_context() as conn:
        return load_actor(conn, claims.subject)


def require_permission(*permission_keys):
    def dependency(actor: Actor = Depends(get_actor)) -> Actor:
        from app.core.permissions import require
        require(actor, *permission_keys)
        return actor
    return dependency


@contextmanager
def user_db(request: Request):
    """Context manager yielding an RLS-bound connection for the requesting actor.

    Every query inside runs under SET LOCAL ROLE authenticated with the verified
    JWT claims, so database RLS is a live second line of defense.
    """
    claims = getattr(request.state, "jwt_claims", None)
    if claims is None:
        raise AppError(
            code=ErrorCodes.AUTHENTICATION_REQUIRED,
            message="Authentication required.",
            status_code=401,
        )
    from app.core.database import user_context
    with user_context(claims) as conn:
        yield conn


def json_body_digest(payload) -> str:
    import hashlib
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
