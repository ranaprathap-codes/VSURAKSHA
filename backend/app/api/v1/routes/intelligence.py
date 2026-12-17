"""Intelligence routes: shared AI analysis, indicators, campaigns & threat relationships."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, load_actor, require
from app.core.security import verify_access_token
from app.services.ai_gateway import get_gateway_status
from app.services.ai_pipeline import run_report_analysis
from app.services.audit import write_audit

router = APIRouter(prefix="/intelligence", tags=["intelligence"])


class RelationshipReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(pattern="^(accepted|rejected|disputed|under_review)$")


class RelationshipCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_threat_id: str
    target_threat_id: str
    relationship_type: str = Field(min_length=2, max_length=80)
    confidence: float = Field(default=60.0, ge=0, le=100)


class CampaignCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=5, max_length=200)
    summary: str = Field(min_length=10, max_length=4000)
    campaign_status: str = Field(default="emerging", pattern="^(emerging|active|dormant|closed|disputed)$")
    confidence: float = Field(default=50.0, ge=0, le=100)


def _require_analyst(actor: Actor) -> None:
    require(actor, "intelligence.analyze")
    if not actor.has_role("moderator", "security_analyst", "platform_admin"):
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Intelligence analyst or moderator role required.",
            status_code=403,
        )


@router.post("/analyze/{report_id}")
def analyze_report_endpoint(
    report_id: str,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Run (or re-run) the shared AI intelligence pipeline on a report."""
    _require_analyst(actor)
    try:
        rid = uuid.UUID(report_id)
    except (ValueError, TypeError) as exc:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404) from exc

    with service_context() as conn:
        cur = conn.cursor()
        result = run_report_analysis(
            cur, report_id=rid, requested_by=actor.user_id, request_id=response_id
        )
    return {"data": result}


@router.get("/reports/{report_id}")
def get_report_intelligence(
    report_id: str,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    """Fetch explainable AI analysis results for a report (reviewers & report owner)."""
    try:
        rid = uuid.UUID(report_id)
    except (ValueError, TypeError) as exc:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404) from exc

    with service_context() as conn:
        rep = fetch_one(conn, "select reporter_user_id from network.reports where id = %s", (rid,))
        if rep is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)
        is_owner = rep["reporter_user_id"] == actor.user_id
        is_staff = actor.has_role("moderator", "security_analyst", "platform_admin")
        if not (is_owner or is_staff):
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)

        rows = fetch_all(
            conn,
            """
            select id, job_id, result_version, classification, severity, confidence,
                   summary, extracted_entities, reason_codes, novelty_score,
                   duplicate_score, suspicious_report_score, evidence_reuse_score,
                   review_priority_score, duplicate_candidates, suspicious_signals,
                   evidence_reuse_matches, provenance, explainability, created_at
            from intelligence.analysis_results
            where report_id = %s
            order by created_at desc
            limit 10
            """,
            (rid,),
        )
    return {
        "data": [
            {
                "result_id": str(r["id"]),
                "job_id": str(r["job_id"]),
                "result_version": r["result_version"],
                "classification": r["classification"],
                "severity": r["severity"],
                "confidence": float(r["confidence"]) if r["confidence"] is not None else None,
                "summary": r["summary"],
                "indicators": r["extracted_entities"] or [],
                "reason_codes": r["reason_codes"] or [],
                "novelty_score": float(r["novelty_score"]) if r["novelty_score"] is not None else 0.0,
                "duplicate_score": float(r["duplicate_score"]) if r["duplicate_score"] is not None else 0.0,
                "suspicious_report_score": (
                    float(r["suspicious_report_score"]) if r["suspicious_report_score"] is not None else 0.0
                ),
                "evidence_reuse_score": (
                    float(r["evidence_reuse_score"]) if r["evidence_reuse_score"] is not None else 0.0
                ),
                "review_priority_score": (
                    float(r["review_priority_score"]) if r["review_priority_score"] is not None else 0.0
                ),
                "duplicate_candidates": r["duplicate_candidates"] or [] if is_staff else [],
                "suspicious_signals": r["suspicious_signals"] or [] if is_staff else [],
                "evidence_reuse_matches": r["evidence_reuse_matches"] or [] if is_staff else [],
                "provenance": r["provenance"] or {},
                "explainability": r["explainability"] or {},
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/indicators")
def list_indicators(
    request: Request,
    indicator_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    actor: Actor = Depends(get_actor),
):
    """List normalized indicators (restricted to analysts/moderators/admins)."""
    _require_analyst(actor)
    where = ["1=1"]
    params: list = []
    if indicator_type:
        where.append("i.indicator_type = %s")
        params.append(indicator_type)
    params.append(limit)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            f"""
            select i.id, i.indicator_type, i.normalized_value, i.display_value,
                   i.confidence, i.status, i.sensitivity, i.first_seen_at, i.last_seen_at,
                   count(io.id) as observation_count
            from intelligence.indicators i
            left join intelligence.indicator_observations io on io.indicator_id = i.id
            where {' and '.join(where)}
            group by i.id
            order by i.last_seen_at desc nulls last, i.created_at desc
            limit %s
            """,
            params,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "indicator_type": r["indicator_type"],
                "normalized_value": r["normalized_value"],
                "display_value": r["display_value"],
                "confidence": float(r["confidence"]) if r["confidence"] is not None else None,
                "status": r["status"],
                "sensitivity": r["sensitivity"],
                "observation_count": r["observation_count"],
                "last_seen_at": r["last_seen_at"].isoformat() if r["last_seen_at"] else None,
            }
            for r in rows
        ]
    }


@router.get("/campaigns")
def list_campaigns(request: Request, actor: Actor = Depends(get_actor)):
    _require_analyst(actor)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select id, campaign_reference, title, summary, campaign_status, confidence, updated_at
            from network.campaigns
            order by updated_at desc
            limit 50
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "campaign_reference": r["campaign_reference"],
                "title": r["title"],
                "summary": r["summary"],
                "campaign_status": r["campaign_status"],
                "confidence": float(r["confidence"]),
                "updated_at": r["updated_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/campaigns", status_code=201)
def create_campaign(
    payload: CampaignCreate,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    _require_analyst(actor)
    cid = uuid.uuid4()
    ref = f"VC-{int(uuid.uuid4().int % 900000) + 100000}"
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into network.campaigns (id, campaign_reference, title, summary, campaign_status, confidence)
            values (%s, %s, %s, %s, %s, %s)
            """,
            (cid, ref, payload.title.strip(), payload.summary.strip(), payload.campaign_status, payload.confidence),
        )
    return {"data": {"id": str(cid), "campaign_reference": ref, "title": payload.title.strip()}}


@router.get("/relationships")
def list_relationships(request: Request, actor: Actor = Depends(get_actor)):
    _require_analyst(actor)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select tr.id, tr.source_threat_id, tr.target_threat_id, tr.relationship_type,
                   tr.confidence, tr.status, tr.created_at
            from intelligence.threat_relationships tr
            order by tr.created_at desc
            limit 50
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "source_threat_id": str(r["source_threat_id"]),
                "target_threat_id": str(r["target_threat_id"]),
                "relationship_type": r["relationship_type"],
                "confidence": float(r["confidence"]) if r["confidence"] is not None else None,
                "status": r["status"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/relationships", status_code=201)
def create_relationship(
    payload: RelationshipCreate,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    _require_analyst(actor)
    rid = uuid.uuid4()
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into intelligence.threat_relationships
                (id, source_threat_id, target_threat_id, relationship_type, confidence, created_by)
            values (%s, %s, %s, %s, %s, %s)
            """,
            (
                rid,
                uuid.UUID(payload.source_threat_id),
                uuid.UUID(payload.target_threat_id),
                payload.relationship_type,
                payload.confidence,
                actor.user_id,
            ),
        )
    return {"data": {"id": str(rid), "status": "suggested"}}


@router.post("/relationships/{rel_id}/review")
def review_relationship(
    rel_id: str,
    payload: RelationshipReview,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_analyst(actor)
    uid = uuid.UUID(rel_id)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            "update intelligence.threat_relationships set status = %s where id = %s returning id",
            (payload.status, uid),
        )
        if cur.fetchone() is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Relationship not found.", status_code=404)
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="intelligence.relationship_reviewed",
            resource_type="threat_relationship",
            resource_id=uid,
            request_id=response_id,
            metadata={"status": payload.status},
        )
    return {"data": {"id": rel_id, "status": payload.status}}


def _optional_staff_actor(request: Request) -> Actor | None:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return None
    try:
        claims = verify_access_token(auth[7:].strip())
        with service_context() as conn:
            actor = load_actor(conn, claims.subject)
        if actor.has_role("moderator", "security_analyst", "platform_admin"):
            return actor
    except Exception:
        pass
    return None


@router.get("/gateway-status")
def hybrid_ai_gateway_status():
    """Return hybrid AI model gateway status, privacy scrubbing, and budget telemetry."""
    return {"data": get_gateway_status()}


@router.get("/graph")
def get_threat_graph(request: Request, limit: int = Query(default=40, ge=5, le=100)):
    """Interactive Threat Graph across threats, campaigns, organizations, reports, and indicators."""
    staff = _optional_staff_actor(request)
    nodes: dict[str, dict] = {}
    links: list[dict] = []

    def add_node(node_id: str, kind: str, label: str, meta: dict | None = None):
        if node_id not in nodes:
            nodes[node_id] = {"id": node_id, "kind": kind, "label": label, "meta": meta or {}}

    with service_context() as conn:
        threats = fetch_all(
            conn,
            """
            select id, threat_id, title, threat_type, severity, confidence
            from network.threats
            where publication_status = 'public' and verification_status in ('verified', 'resolved')
            order by updated_at desc
            limit %s
            """,
            (limit,),
        )
        for t in threats:
            tid = f"threat:{t['id']}"
            add_node(
                tid,
                "threat",
                f"{t['threat_id']} · {t['title'][:36]}",
                {"severity": t["severity"], "threat_type": t["threat_type"], "confidence": float(t["confidence"])},
            )

        campaigns = fetch_all(
            conn,
            """
            select id, campaign_reference, title, campaign_status, confidence
            from network.campaigns
            order by updated_at desc
            limit %s
            """,
            (limit,),
        )
        for c in campaigns:
            cid = f"campaign:{c['id']}"
            add_node(
                cid,
                "campaign",
                f"{c['campaign_reference']} · {c['title'][:34]}",
                {"status": c["campaign_status"], "confidence": float(c["confidence"])},
            )

        tc_links = fetch_all(
            conn,
            """
            select tcl.threat_id, tcl.campaign_id, tcl.relationship_reason
            from network.threat_campaign_links tcl
            join network.threats t on t.id = tcl.threat_id
            where t.publication_status = 'public' and t.verification_status in ('verified', 'resolved')
            limit 80
            """,
        )
        for lk in tc_links:
            s, t_node = f"threat:{lk['threat_id']}", f"campaign:{lk['campaign_id']}"
            if s in nodes and t_node in nodes:
                links.append({"source": s, "target": t_node, "label": lk["relationship_reason"] or "correlated_campaign"})

        sol_orgs = fetch_all(
            conn,
            """
            select distinct o.id as org_id, o.display_name, ss.threat_id, ss.category
            from network.scam_solutions ss
            join enterprise.organizations o on o.id = ss.organization_id
            where ss.publication_status = 'published' and ss.source_type = 'organization_verified'
            limit 40
            """,
        )
        for row in sol_orgs:
            oid = f"org:{row['org_id']}"
            add_node(oid, "organization", row["display_name"], {"category": row["category"]})
            if row["threat_id"] and f"threat:{row['threat_id']}" in nodes:
                links.append({"source": oid, "target": f"threat:{row['threat_id']}", "label": "verified_response"})

        if staff is not None:
            reports = fetch_all(
                conn,
                """
                select id, category, title, submission_status
                from network.reports
                order by submitted_at desc
                limit 25
                """,
            )
            for r in reports:
                rid = f"report:{r['id']}"
                add_node(
                    rid,
                    "report",
                    r["title"][:36],
                    {"category": r["category"], "status": r["submission_status"]},
                )

            obs = fetch_all(
                conn,
                """
                select io.report_id, i.id as ind_id, i.indicator_type, i.display_value, i.confidence
                from intelligence.indicator_observations io
                join intelligence.indicators i on i.id = io.indicator_id
                order by io.observed_at desc
                limit 60
                """,
            )
            for o in obs:
                iid = f"indicator:{o['ind_id']}"
                add_node(
                    iid,
                    "indicator",
                    o["display_value"][:36],
                    {"indicator_type": o["indicator_type"], "confidence": float(o["confidence"] or 0)},
                )
                rid = f"report:{o['report_id']}"
                if rid in nodes:
                    links.append({"source": rid, "target": iid, "label": o["indicator_type"]})

            rep_threats = fetch_all(
                conn,
                "select report_id, threat_id, link_reason from network.report_threat_links limit 60",
            )
            for rt in rep_threats:
                rn, tn = f"report:{rt['report_id']}", f"threat:{rt['threat_id']}"
                if rn in nodes and tn in nodes:
                    links.append({"source": rn, "target": tn, "label": rt["link_reason"] or "linked"})

    return {
        "data": {
            "nodes": list(nodes.values()),
            "links": links,
            "meta": {
                "staff_enriched": staff is not None,
                "node_count": len(nodes),
                "link_count": len(links),
            },
        }
    }
