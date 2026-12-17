"""V-SURAKSHA API entrypoint.

Slice 3: authentication (Supabase JWT), RLS-bound database access, reports +
evidence + moderation + public threats + awareness routes, audit and outbox.

Not implemented (and therefore not claimed): enterprise/assurance/lab routes,
AI analysis worker, notifications, WebSocket streams — later slices per
decision-register D-002 and the milestone plan.
"""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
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
    import asyncio

    from app.core.database import close_pool, init_pool
    from app.services.worker import process_outbox_once

    if not settings.database_url.startswith("host=sqlite"):
        init_pool()
    worker_task = None
    if settings.enable_background_worker:
        async def _worker_loop():
            while True:
                try:
                    process_outbox_once(50)
                except Exception:  # noqa: BLE001
                    logger.exception("worker.loop_error")
                await asyncio.sleep(5)
        worker_task = asyncio.create_task(_worker_loop())

    logger.info("api.startup environment=%s", settings.environment)
    yield
    if worker_task is not None:
        worker_task.cancel()
    close_pool()
    logger.info("api.shutdown")


app = FastAPI(
    title="V-SURAKSHA API",
    version="0.3.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# CORS: explicit origins only; never wildcard with credentials (VS-SEC-005 §12.4).
_allowed_origins = [
    o.strip() for o in settings.cors_origins.split(",") if o.strip()
] or ["http://localhost:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,  # bearer-token auth; no cookies in the pilot API
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "x-request-id"],
    expose_headers=["x-request-id"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex[:20]}"
    request.state.request_id = request_id
    try:
        response = await call_next(request)
    except AppError as exc:
        response = JSONResponse(
            status_code=exc.status_code,
            content=error_response(exc, request_id),
            headers={"x-request-id": request_id},
        )
    except Exception:
        logger.exception("unhandled.error path=%s", request.url.path)
        app_error = AppError(
            code=ErrorCodes.INTERNAL_ERROR,
            message="An unexpected error occurred.",
            status_code=500,
        )
        response = JSONResponse(
            status_code=500,
            content=error_response(app_error, request_id),
            headers={"x-request-id": request_id},
        )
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


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": ".".join(str(loc) for loc in err.get("loc", [])[1:])
                     or str(err.get("loc", [""])[0]),
            "reason": err.get("msg", "invalid value"),
        }
        for err in exc.errors()
    ]
    app_error = AppError(
        code=ErrorCodes.VALIDATION_ERROR,
        message="The request contains invalid fields.",
        status_code=422,
        details=details,
    )
    return JSONResponse(
        status_code=422,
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
    """Readiness: database pool reachable. Fails closed on any error."""
    try:
        from app.core.database import fetch_one, service_context
        with service_context() as conn:
            row = fetch_one(conn, "select 1 as ok")
            if row and row["ok"] == 1:
                return {"status": "ready", "checks": {"database": "ok"}}
    except Exception:  # noqa: BLE001
        logger.exception("readyz.database_failed")
    return JSONResponse(
        status_code=503,
        content={"status": "unavailable", "checks": {"database": "failed"}},
    )


from app.api.v1.router import api_router  # noqa: E402 - after app definition
from app.api.v1.routes import threats as threats_routes  # noqa: E402

app.include_router(api_router, prefix="/api/v1")
app.add_api_route("/threats", threats_routes.list_public_threats, methods=["GET"], include_in_schema=False)
