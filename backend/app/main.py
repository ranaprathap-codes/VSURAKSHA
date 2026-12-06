"""V-SURAKSHA API entrypoint — Slice 1 skeleton (API-0).

Implemented: health/readiness, request-ID middleware, consistent error envelope.
Not implemented (and therefore not claimed): authentication, authorization,
tenant isolation, domain endpoints, audit, outbox. Those arrive in Slices 3-5
per docs/decision-register.md D-002.
"""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.errors import AppError, ErrorCodes, error_response

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("vsuraksha.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("api.startup environment=%s", settings.environment)
    yield
    logger.info("api.shutdown")


app = FastAPI(
    title="V-SURAKSHA API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex[:20]}"
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(exc, getattr(request.state, "request_id", None)),
        headers={"x-request-id": getattr(request.state, "request_id", None)},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    code = ErrorCodes.RESOURCE_NOT_FOUND if exc.status_code == 404 else ErrorCodes.VALIDATION_ERROR
    app_error = AppError(code=code, message=str(exc.detail), status_code=exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(app_error, getattr(request.state, "request_id", None)),
        headers={"x-request-id": getattr(request.state, "request_id", None)},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("unhandled.error")
    app_error = AppError(
        code=ErrorCodes.INTERNAL_ERROR,
        message="An unexpected error occurred.",
        status_code=500,
    )
    return JSONResponse(
        status_code=500,
        content=error_response(app_error, getattr(request.state, "request_id", None)),
        headers={"x-request-id": getattr(request.state, "request_id", None)},
    )


@app.get("/healthz")
async def healthz():
    """Liveness: process is running. Exposes no internal detail."""
    return {"status": "ok"}


@app.get("/readyz")
async def readyz():
    """Readiness. Slice 2+ adds database/auth dependency checks; fail-closed then."""
    return {"status": "ready", "checks": {}}
