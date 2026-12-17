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


INDIA_STATES = [
    ("IN-JK", "Jammu & Kashmir"), ("IN-LA", "Ladakh"), ("IN-HP", "Himachal Pradesh"),
    ("IN-PB", "Punjab"), ("IN-CH", "Chandigarh"), ("IN-UK", "Uttarakhand"),
    ("IN-HR", "Haryana"), ("IN-DL", "Delhi"), ("IN-RJ", "Rajasthan"),
    ("IN-UP", "Uttar Pradesh"), ("IN-BR", "Bihar"), ("IN-SK", "Sikkim"),
    ("IN-AR", "Arunachal Pradesh"), ("IN-NL", "Nagaland"), ("IN-MN", "Manipur"),
    ("IN-MZ", "Mizoram"), ("IN-TR", "Tripura"), ("IN-ML", "Meghalaya"),
    ("IN-AS", "Assam"), ("IN-WB", "West Bengal"), ("IN-JH", "Jharkhand"),
    ("IN-OR", "Odisha"), ("IN-CG", "Chhattisgarh"), ("IN-MP", "Madhya Pradesh"),
    ("IN-GJ", "Gujarat"), ("IN-DH", "Dadra & Nagar Haveli and Daman & Diu"),
    ("IN-MH", "Maharashtra"), ("IN-TG", "Telangana"), ("IN-AP", "Andhra Pradesh"),
    ("IN-KA", "Karnataka"), ("IN-GA", "Goa"), ("IN-KL", "Kerala"),
    ("IN-TN", "Tamil Nadu"), ("IN-PY", "Puducherry"), ("IN-AN", "Andaman & Nicobar"),
    ("IN-LD", "Lakshadweep"),
]


@router.get("/map")
def india_threat_map(
    request: Request,
    category: str | None = None,
    days: int = Query(default=30, ge=1, le=365),
):
    """Real verified regional scam aggregation across India (zero fabricated threats)."""
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)

    where = [
        "r.submission_status in ('verified', 'resolved')",
        "r.visibility = 'public_sanitized'",
        "r.region_code is not null",
        "r.submitted_at >= now() - make_interval(days => %s)",
    ]
    params: list = [days]
    if category:
        where.append("r.category = %s")
        params.append(category)

    with service_context() as conn:
        rows = fetch_all(
            conn,
            f"""
            select
                upper(r.region_code) as region_code,
                count(*) as verified_report_count,
                count(*) filter (where r.submitted_at >= now() - interval '7 days') as last_7d_count,
                count(*) filter (where r.submitted_at < now() - interval '7 days'
                                   and r.submitted_at >= now() - interval '14 days') as prev_7d_count,
                mode() within group (order by r.category) as top_category,
                max(r.published_at) as latest_published_at
            from network.reports r
            where {' and '.join(where)}
            group by upper(r.region_code)
            """,
            params,
        )
        threat_total = fetch_all(
            conn,
            """
            select count(*) as total, max(updated_at) as latest_at
            from network.threats
            where publication_status = 'public'
              and verification_status in ('verified', 'resolved')
            """,
        )

    by_code = {r["region_code"]: r for r in rows}
    regions = []
    for code, name in INDIA_STATES:
        r = by_code.get(code)
        cnt = int(r["verified_report_count"]) if r else 0
        c7 = int(r["last_7d_count"]) if r else 0
        p7 = int(r["prev_7d_count"]) if r else 0
        regions.append(
            {
                "region_code": code,
                "state_name": name,
                "verified_report_count": cnt,
                "last_7d_count": c7,
                "trend_delta_7d": c7 - p7,
                "top_category": r["top_category"] if r else None,
                "latest_published_at": r["latest_published_at"].isoformat() if r and r["latest_published_at"] else None,
            }
        )

    t_summary = threat_total[0] if threat_total else {"total": 0, "latest_at": None}
    return {
        "data": {
            "country": "IN",
            "window_days": days,
            "category_filter": category,
            "total_verified_regional_reports": sum(x["verified_report_count"] for x in regions),
            "total_public_verified_threats": int(t_summary["total"]),
            "freshness_timestamp": t_summary["latest_at"].isoformat() if t_summary["latest_at"] else None,
            "is_verified_live_data": True,
            "is_synthetic": False,
            "regions": regions,
        }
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
