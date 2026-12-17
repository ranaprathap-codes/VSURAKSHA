"""Administration routes: RBAC, user/org governance, AI operations, audit logs & export."""

import csv
import io
import uuid

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, require
from app.services.audit import write_audit
from app.services.worker import get_outbox_stats, process_outbox_once

router = APIRouter(prefix="/admin", tags=["admin"])


def _parse_uuid(val: str, name: str = "id") -> uuid.UUID:
    try:
        return uuid.UUID(str(val))
    except (ValueError, TypeError) as exc:
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message=f"Invalid {name}.", status_code=422) from exc


def _require_admin(actor: Actor) -> None:
    if not actor.has_role("platform_admin"):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Platform administrator role required.", status_code=403)


class RoleGrantIn(BaseModel):
    role_key: str = Field(min_length=2, max_length=60)


class OrgVerifyIn(BaseModel):
    verification_status: str = Field(pattern="^(not_started|in_review|verified|rejected)$")
    organization_status: str | None = Field(default=None, pattern="^(pending|verified|suspended|closed)$")
    notes: str | None = Field(default=None, max_length=1000)


@router.get("/system")
def admin_system_overview(actor: Actor = Depends(get_actor)):
    _require_admin(actor)
    with service_context() as conn:
        counts = fetch_one(
            conn,
            """
            select
                (select count(*) from identity.profiles) as users,
                (select count(*) from enterprise.organizations) as organizations,
                (select count(*) from enterprise.organizations where verification_status = 'verified') as verified_organizations,
                (select count(*) from network.reports) as reports,
                (select count(*) from network.reports where submission_status in ('submitted','ai_analyzed','under_review','more_information_required')) as open_moderation_reports,
                (select count(*) from network.exchange_cases) as exchange_cases,
                (select count(*) from network.scam_solutions where publication_status = 'published') as published_solutions,
                (select count(*) from intelligence.analysis_jobs) as ai_analysis_jobs,
                (select count(*) from lab.simulation_runs) as simulation_runs,
                (select count(*) from assurance.assessments) as assurance_assessments,
                (select count(*) from assurance.certifications where status = 'active') as active_certifications,
                (select count(*) from audit.audit_events) as audit_events
            """,
        )
    return {"data": counts}


@router.get("/users")
def list_admin_users(
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    require(actor, "admin.users.manage")
    search = f"%{q.strip()}%" if q and q.strip() else None
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select p.id, p.display_name, p.username, p.account_status, p.created_at,
                   coalesce(
                       array_agg(r.role_key order by r.role_key)
                       filter (where r.role_key is not null and ur.revoked_at is null and (ur.expires_at is null or ur.expires_at > now())),
                       '{}'::text[]
                   ) as roles
            from identity.profiles p
            left join identity.user_roles ur on ur.user_id = p.id
            left join identity.roles r on r.id = ur.role_id
            where (%s is null or p.display_name ilike %s or p.username ilike %s)
            group by p.id
            order by p.created_at desc
            limit %s
            """,
            (search, search, search, limit),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "display_name": r["display_name"],
                "username": r["username"],
                "account_status": r["account_status"],
                "roles": list(r["roles"] or []),
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/users/{user_id}/roles")
def grant_user_role(
    user_id: str,
    payload: RoleGrantIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    require(actor, "admin.users.manage")
    uid = _parse_uuid(user_id, "user_id")
    with service_context() as conn:
        cur = conn.cursor()
        prof = fetch_one(cur, "select id from identity.profiles where id = %s", (uid,))
        if prof is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="User profile not found.", status_code=404)
        role = fetch_one(cur, "select id, role_key from identity.roles where role_key = %s", (payload.role_key.strip(),))
        if role is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Role not found.", status_code=404)
        cur.execute(
            """
            insert into identity.user_roles (user_id, role_id, granted_by, granted_at, revoked_at)
            values (%s, %s, %s, now(), null)
            on conflict (user_id, role_id) do update
              set revoked_at = null,
                  granted_by = excluded.granted_by,
                  granted_at = now()
            """,
            (uid, role["id"], actor.user_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="admin.role_granted",
            resource_type="user",
            resource_id=uid,
            request_id=response_id,
            metadata={"role_key": role["role_key"]},
        )
    return {"data": {"user_id": str(uid), "role_key": role["role_key"], "granted": True}}


@router.delete("/users/{user_id}/roles/{role_key}")
def revoke_user_role(
    user_id: str,
    role_key: str,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    require(actor, "admin.users.manage")
    uid = _parse_uuid(user_id, "user_id")
    if uid == actor.user_id and role_key == "platform_admin":
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Cannot revoke your own platform_admin role.", status_code=409)
    with service_context() as conn:
        cur = conn.cursor()
        role = fetch_one(cur, "select id from identity.roles where role_key = %s", (role_key,))
        if role is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Role not found.", status_code=404)
        cur.execute(
            """
            update identity.user_roles
            set revoked_at = now()
            where user_id = %s and role_id = %s and revoked_at is null
            returning user_id
            """,
            (uid, role["id"]),
        )
        if cur.fetchone() is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Active role assignment not found.", status_code=404)
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="admin.role_revoked",
            resource_type="user",
            resource_id=uid,
            request_id=response_id,
            metadata={"role_key": role_key},
        )
    return {"data": {"user_id": str(uid), "role_key": role_key, "revoked": True}}


@router.get("/organizations")
def list_admin_organizations(actor: Actor = Depends(get_actor)):
    _require_admin(actor)
    require(actor, "admin.organizations.manage")
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select o.*,
                   (select count(*) from enterprise.organization_members om where om.organization_id = o.id and om.membership_status = 'active') as member_count,
                   (select count(*) from network.scam_solutions ss where ss.organization_id = o.id) as solution_count
            from enterprise.organizations o
            order by o.created_at desc
            limit 100
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "legal_name": r["legal_name"],
                "display_name": r["display_name"],
                "country_code": r["country_code"],
                "website": r["website"],
                "organization_status": r["organization_status"],
                "verification_status": r["verification_status"],
                "member_count": r["member_count"],
                "solution_count": r["solution_count"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.patch("/organizations/{org_id}/verify")
def verify_organization(
    org_id: str,
    payload: OrgVerifyIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    require(actor, "admin.organizations.manage")
    oid = _parse_uuid(org_id, "org_id")
    next_org_status = payload.organization_status or (
        "verified" if payload.verification_status == "verified" else ("suspended" if payload.verification_status == "rejected" else "pending")
    )
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            update enterprise.organizations
            set verification_status = %s,
                organization_status = %s,
                updated_at = now()
            where id = %s
            returning id, display_name, verification_status, organization_status
            """,
            (payload.verification_status, next_org_status, oid),
        )
        row = cur.fetchone()
        if row is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Organization not found.", status_code=404)
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="org.verified",
            organization_id=oid,
            resource_type="organization",
            resource_id=oid,
            request_id=response_id,
            metadata={"verification_status": row[2], "organization_status": row[3], "notes": payload.notes},
        )
    return {
        "data": {
            "id": str(row[0]),
            "display_name": row[1],
            "verification_status": row[2],
            "organization_status": row[3],
        }
    }


@router.get("/ai/operations")
def list_ai_operations(
    limit: int = Query(default=50, ge=1, le=200),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select j.id as job_id, j.subject_report_id, j.job_type, j.status,
                   j.model_name, j.model_version, j.completed_at, j.created_at,
                   ar.classification, ar.severity, ar.confidence, ar.novelty_score,
                   ar.duplicate_score, ar.suspicious_report_score, ar.evidence_reuse_score,
                   ar.review_priority_score, ar.reason_codes
            from intelligence.analysis_jobs j
            left join intelligence.analysis_results ar on ar.job_id = j.id
            order by j.created_at desc
            limit %s
            """,
            (limit,),
        )
    return {
        "data": [
            {
                "job_id": str(r["job_id"]),
                "report_id": str(r["subject_report_id"]),
                "job_type": r["job_type"],
                "status": r["status"],
                "model_name": r["model_name"],
                "model_version": r["model_version"],
                "classification": r["classification"],
                "severity": r["severity"],
                "confidence": float(r["confidence"]) if r["confidence"] is not None else None,
                "novelty_score": float(r["novelty_score"]) if r["novelty_score"] is not None else None,
                "duplicate_score": float(r["duplicate_score"]) if r["duplicate_score"] is not None else None,
                "suspicious_report_score": float(r["suspicious_report_score"]) if r["suspicious_report_score"] is not None else None,
                "evidence_reuse_score": float(r["evidence_reuse_score"]) if r["evidence_reuse_score"] is not None else None,
                "review_priority_score": float(r["review_priority_score"]) if r["review_priority_score"] is not None else None,
                "reason_codes": r["reason_codes"] or [],
                "completed_at": r["completed_at"].isoformat() if r["completed_at"] else None,
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/audit")
def list_audit_events(
    action: str | None = Query(default=None),
    outcome: str | None = Query(default=None),
    organization_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    require(actor, "audit.read")
    oid = _parse_uuid(organization_id, "organization_id") if organization_id else None
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select id, actor_user_id, actor_type, organization_id, action,
                   resource_type, resource_id, request_id, outcome, reason_code,
                   event_metadata, created_at
            from audit.audit_events
            where (%s is null or action = %s)
              and (%s is null or outcome = %s)
              and (%s::uuid is null or organization_id = %s)
            order by created_at desc
            limit %s
            """,
            (action, action, outcome, outcome, oid, oid, limit),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "actor_user_id": str(r["actor_user_id"]) if r["actor_user_id"] else None,
                "actor_type": r["actor_type"],
                "organization_id": str(r["organization_id"]) if r["organization_id"] else None,
                "action": r["action"],
                "resource_type": r["resource_type"],
                "resource_id": str(r["resource_id"]) if r["resource_id"] else None,
                "request_id": r["request_id"],
                "outcome": r["outcome"],
                "reason_code": r["reason_code"],
                "event_metadata": r["event_metadata"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/audit/export")
def export_audit_events(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    limit: int = Query(default=500, ge=1, le=2000),
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    require(actor, "audit.export")
    with service_context() as conn:
        cur = conn.cursor()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="admin.audit_exported",
            resource_type="audit_events",
            request_id=response_id,
            metadata={"format": format, "limit": limit},
        )
        rows = fetch_all(
            cur,
            """
            select id, actor_user_id, actor_type, organization_id, action,
                   resource_type, resource_id, request_id, outcome, reason_code, created_at
            from audit.audit_events
            order by created_at desc
            limit %s
            """,
            (limit,),
        )

    if format == "json":
        return {
            "data": [
                {
                    "id": str(r["id"]),
                    "actor_user_id": str(r["actor_user_id"]) if r["actor_user_id"] else None,
                    "actor_type": r["actor_type"],
                    "organization_id": str(r["organization_id"]) if r["organization_id"] else None,
                    "action": r["action"],
                    "resource_type": r["resource_type"],
                    "resource_id": str(r["resource_id"]) if r["resource_id"] else None,
                    "outcome": r["outcome"],
                    "created_at": r["created_at"].isoformat(),
                }
                for r in rows
            ]
        }

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "created_at", "actor_user_id", "actor_type", "organization_id", "action", "resource_type", "resource_id", "outcome", "reason_code", "request_id"])
    for r in rows:
        writer.writerow([
            str(r["id"]),
            r["created_at"].isoformat(),
            str(r["actor_user_id"]) if r["actor_user_id"] else "",
            r["actor_type"],
            str(r["organization_id"]) if r["organization_id"] else "",
            r["action"],
            r["resource_type"] or "",
            str(r["resource_id"]) if r["resource_id"] else "",
            r["outcome"],
            r["reason_code"] or "",
            r["request_id"] or "",
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="vsuraksha-audit-export.csv"'},
    )


class WorkerRunIn(BaseModel):
    limit: int = Field(default=50, ge=1, le=200)


@router.get("/workers/status")
def admin_worker_status(actor: Actor = Depends(get_actor)):
    from app.core.config import settings

    _require_admin(actor)
    stats = get_outbox_stats()
    return {
        "data": {
            **stats,
            "outbox_counts": stats,
            "background_worker_enabled": bool(settings.enable_background_worker),
        }
    }


@router.post("/workers/outbox/run")
def admin_trigger_outbox_worker(
    payload: WorkerRunIn | None = None,
    limit: int | None = Query(default=None, ge=1, le=200),
    actor: Actor = Depends(get_actor),
):
    _require_admin(actor)
    effective_limit = limit or (payload.limit if payload else 50)
    return {"data": process_outbox_once(limit=effective_limit)}
