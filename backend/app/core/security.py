"""JWT verification (VS-SEC-005 §5.3, DOC-14 §5.1).

Validates signature, issuer, audience, expiry and subject; never trusts
client-supplied roles or organization IDs. Authorization data is loaded from
the database by the actor context, not from token claims.
"""

import time
from dataclasses import dataclass

import jwt as pyjwt

from app.core.config import settings
from app.core.errors import AppError, ErrorCodes

# PyJWKClient caches JWKS and honours cache control; refreshed on kid miss.
_jwks_client: pyjwt.PyJWKClient | None = None


def _get_jwks_client() -> pyjwt.PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        if not settings.jwks_url:
            raise AppError(
                code=ErrorCodes.INTERNAL_ERROR,
                message="Authentication is not configured.",
                status_code=500,
            )
        _jwks_client = pyjwt.PyJWKClient(settings.jwks_url)
    return _jwks_client


@dataclass(frozen=True)
class TokenClaims:
    subject: str
    role: str
    email: str | None
    issued_at: int
    expires_at: int


def verify_access_token(token: str) -> TokenClaims:
    """Verify a Supabase access token and return the minimal identity claims."""
    if not token:
        raise AppError(
            code=ErrorCodes.AUTHENTICATION_REQUIRED,
            message="Authentication required.",
            status_code=401,
        )

    if "HS256" in settings.jwt_algorithm_list and settings.supabase_jwt_secret:
        key_source = settings.supabase_jwt_secret
        algorithms = ["HS256"]
        # Legacy Supabase tokens are issued with issuer = <url>/auth/v1.
        expected_issuers = [settings.jwt_issuer] if settings.jwt_issuer else None
        key_lookup = None
    elif settings.jwks_url:
        key_source = None
        algorithms = [a for a in settings.jwt_algorithm_list if a != "HS256"]
        expected_issuers = [settings.jwt_issuer] if settings.jwt_issuer else None
        key_lookup = "jwks"
    else:
        raise AppError(
            code=ErrorCodes.INTERNAL_ERROR,
            message="Authentication is not configured.",
            status_code=500,
        )

    try:
        unverified_header = pyjwt.get_unverified_header(token)
    except pyjwt.PyJWTError as exc:
        raise AppError(
            code=ErrorCodes.INVALID_TOKEN, message="Invalid token.", status_code=401
        ) from exc

    if unverified_header.get("alg") not in algorithms:
        raise AppError(
            code=ErrorCodes.INVALID_TOKEN, message="Invalid token.", status_code=401
        )

    if key_lookup == "jwks":
        try:
            signing_key = _get_jwks_client().get_signing_key_from_jwt(token).key
        except pyjwt.PyJWTError as exc:
            raise AppError(
                code=ErrorCodes.INVALID_TOKEN, message="Invalid token.", status_code=401
            ) from exc
    else:
        signing_key = key_source

    try:
        payload = pyjwt.decode(
            token,
            signing_key,
            algorithms=algorithms,
            audience=settings.jwt_audience or None,
            issuer=expected_issuers[0] if expected_issuers else None,
            options={
                "require": ["exp", "sub"],
                "verify_signature": True,
                "verify_exp": True,
                "verify_aud": settings.jwt_audience is not None,
                "verify_iss": expected_issuers is not None,
            },
        )
    except pyjwt.ExpiredSignatureError as exc:
        raise AppError(
            code=ErrorCodes.INVALID_TOKEN, message="Token expired.", status_code=401
        ) from exc
    except pyjwt.PyJWTError as exc:
        raise AppError(
            code=ErrorCodes.INVALID_TOKEN, message="Invalid token.", status_code=401
        ) from exc

    subject = payload.get("sub")
    if not subject:
        raise AppError(
            code=ErrorCodes.INVALID_TOKEN, message="Invalid token.", status_code=401
        )

    return TokenClaims(
        subject=subject,
        role=payload.get("role", "authenticated"),
        email=payload.get("email"),
        issued_at=int(payload.get("iat", time.time())),
        expires_at=int(payload.get("exp", 0)),
    )
