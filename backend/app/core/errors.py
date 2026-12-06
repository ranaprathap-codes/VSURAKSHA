"""Consistent error envelope per Document 14 §4.4.

Error responses never expose stack traces, SQL messages, internal paths,
secret names or raw JWT claims.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AppError(Exception):
    code: str
    message: str
    status_code: int = 400
    details: list | None = field(default=None)


class ErrorCodes:
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    INVALID_TOKEN = "INVALID_TOKEN"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    TENANT_ACCESS_DENIED = "TENANT_ACCESS_DENIED"
    DUPLICATE_REQUEST = "DUPLICATE_REQUEST"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


def error_response(exc: AppError, request_id: str | None) -> dict:
    return {
        "error": {
            "code": exc.code,
            "message": exc.message,
            "details": exc.details,
        },
        "meta": {"request_id": request_id},
    }
