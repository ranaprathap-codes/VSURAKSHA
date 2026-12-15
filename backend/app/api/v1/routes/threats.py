"""Public threat feed (api-contract §9.3, DOC-14 §8.2).

Anon-readable: only public + verified/resolved projections (enforced by RLS and
by the explicit WHERE clause for the service-context path used by this route).
"""

from fastapi import APIRouter, Query, Request

from app.core.database import fetch_all, service_context
from app.core.rate_limit import check_rate

router = APIRouter(prefix="/threats", tags=["threats"])


@router.get("")
def list_public_threats(
    request: Request,
    category: str | None = None,
    limit: int = Query(default=20, ge=1, le=50),
    cursor: str | None = None,
):
    # Abuse control for anonymous reads (api-contract §14).
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)

    where = ["publication_status = 'public'",
             "verification_status in ('verified', 'resolved')"]
    params: list = []
    if category:
        where.append("threat_type = %s")
        params.append(category)
    if cursor:
        where.append("updated_at < %s")
        params.append(cursor)
    params.append(limit)

    with service_context() as conn:
        cur = conn.cursor()
        rows = fetch_all(
            cur,
            f"""
            select id, threat_id, title, summary, threat_type, severity, confidence,
                   verification_status, first_observed_at, last_observed_at, updated_at
            from network.threats
            where {' and '.join(where)}
            order by updated_at desc
            limit %s
            """,
            params,
        )
    data = [
        {
            "id": str(r["id"]),
            "threat_ref": r["threat_id"],
            "title": r["title"],
            "summary": r["summary"],
            "threat_type": r["threat_type"],
            "severity": r["severity"],
            "confidence": float(r["confidence"]),
            "verification_status": r["verification_status"],
            "first_observed_at": r["first_observed_at"].isoformat() if r["first_observed_at"] else None,
            "last_observed_at": r["last_observed_at"].isoformat() if r["last_observed_at"] else None,
            "updated_at": r["updated_at"].isoformat(),
        }
        for r in rows
    ]
    has_more = len(data) == limit
    return {
        "data": data,
        "pagination": {"next_cursor": data[-1]["updated_at"] if has_more else None,
                       "has_more": has_more},
    }


@router.get("/{threat_ref}")
def get_public_threat(threat_ref: str, request: Request):
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)

    with service_context() as conn:
        cur = conn.cursor()
        row = fetch_all(
            cur,
            """
            select id, threat_id, title, summary, threat_type, severity, confidence,
                   verification_status, first_observed_at, last_observed_at, updated_at
            from network.threats
            where threat_id = %s
              and publication_status = 'public'
              and verification_status in ('verified', 'resolved')
            """,
            (threat_ref,),
        )
    if not row:
        from app.core.errors import AppError, ErrorCodes
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Threat not found.", status_code=404)
    r = row[0]
    return {
        "data": {
            "id": str(r["id"]),
            "threat_ref": r["threat_id"],
            "title": r["title"],
            "summary": r["summary"],
            "threat_type": r["threat_type"],
            "severity": r["severity"],
            "confidence": float(r["confidence"]),
            "verification_status": r["verification_status"],
            "first_observed_at": r["first_observed_at"].isoformat() if r["first_observed_at"] else None,
            "last_observed_at": r["last_observed_at"].isoformat() if r["last_observed_at"] else None,
            "updated_at": r["updated_at"].isoformat(),
        }
    }
