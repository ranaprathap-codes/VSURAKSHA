"""Scam Solution Exchange routes: discovery, investigation, solutions, moderation & traceability.

Trust and safety rules enforced here:
- Public endpoints expose ONLY verified + published sanitized solutions and public org attribution.
- Raw scam reports and victim evidence remain private; investigating organizations see only
  sanitized case briefs.
- User-submitted suggestions (`community_suggestion`) and organization-verified solutions
  (`organization_verified`) are strictly distinguished server-side.
- Sensitive claims and all public publications require human moderator/analyst review with
  separation-of-duties checks.
"""

import json
import secrets
import uuid

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies import get_actor, get_request_id, user_db
from app.api.v1.schemas import (
    CaseAssignRequest,
    CaseResolvePayload,
    CommentModerationDecision,
    EvidenceComplete,
    EvidenceIntentCreate,
    OrganizationResponseCreate,
    OrganizationResponseReview,
    RevisionReviewDecision,
    SolutionCommentCreate,
    SolutionCorrectionCreate,
    SolutionCreate,
    SolutionPublishDecision,
    SolutionRatingCreate,
    SolutionReviewDecision,
)
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_WRITE, Actor, require, require_org_role
from app.core.rate_limit import check_rate
from app.services.audit import write_audit, write_outbox
from app.services.exchange import (
    STAGE_ORDER,
    advance_exchange_stage,
    create_notification,
    ensure_exchange_case,
    notify_organization_members,
    record_timeline_event,
    screen_sensitive_claims,
    verify_active_verified_org,
)

router = APIRouter(prefix="/exchange", tags=["exchange"])

ALLOWED_MEDIA_PREFIXES = ("image/", "application/pdf", "text/plain")


def _parse_uuid(value: str, label: str = "Resource") -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message=f"{label} not found.",
            status_code=404,
        ) from exc


def _require_reviewer(actor: Actor, permission: str = "solution.moderate") -> None:
    require(actor, permission)
    if not actor.has_role("moderator", "security_analyst", "platform_admin"):
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Reviewer role required.",
            status_code=403,
        )


def _check_solution_conflict(actor: Actor, solution: dict) -> None:
    if solution.get("submitted_by") == actor.user_id:
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Conflict of interest: you cannot review or publish your own submission.",
            status_code=403,
        )
    org_id = solution.get("organization_id")
    if org_id and actor.membership(org_id) and actor.membership(org_id).membership_status == "active":
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Conflict of interest: members cannot verify or publish their own organization's solution.",
            status_code=403,
        )


def _serialize_public_solution(row: dict) -> dict:
    is_org = row["source_type"] == "organization_verified"
    org = None
    if row.get("organization_id"):
        org = {
            "id": str(row["organization_id"]),
            "display_name": row.get("org_display_name"),
            "country_code": row.get("org_country_code"),
            "verification_status": row.get("org_verification_status"),
        }
    return {
        "id": str(row["id"]),
        "solution_ref": row["solution_ref"],
        "category": row["category"],
        "source_type": row["source_type"],
        "provenance_badge": "Organization-Verified Solution" if is_org else "Community Suggestion",
        "solution_type": row["solution_type"],
        "submitter_role_label": row["submitter_role_label"],
        "organization": org,
        "title": row.get("sanitized_public_title") or row["title"],
        "summary": row.get("sanitized_public_summary") or row["summary"],
        "recovery_steps": row.get("recovery_steps") or [],
        "prevention_steps": row.get("prevention_steps") or [],
        "corrective_actions": row.get("corrective_actions") or [],
        "verification_status": row["verification_status"],
        "publication_status": row["publication_status"],
        "current_version": row["current_version"],
        "average_rating": float(row["average_rating"]),
        "rating_count": row["rating_count"],
        "helpful_count": row["helpful_count"],
        "share_count": row["share_count"],
        "is_demo": bool(row.get("is_demo", False)),
        "published_at": row["published_at"].isoformat() if row.get("published_at") else None,
        "updated_at": row["updated_at"].isoformat() if row.get("updated_at") else None,
    }


def _serialize_private_solution(row: dict) -> dict:
    base = _serialize_public_solution(row)
    base.update(
        {
            "report_id": str(row["report_id"]) if row.get("report_id") else None,
            "exchange_case_id": str(row["exchange_case_id"]) if row.get("exchange_case_id") else None,
            "raw_title": row["title"],
            "raw_summary": row["summary"],
            "contains_sensitive_claims": bool(row["contains_sensitive_claims"]),
            "sensitive_claim_flags": row.get("sensitive_claim_flags") or [],
            "requires_human_review": bool(row["requires_human_review"]),
            "verification_notes": row.get("verification_notes"),
            "verified_at": row["verified_at"].isoformat() if row.get("verified_at") else None,
            "created_at": row["created_at"].isoformat() if row.get("created_at") else None,
        }
    )
    return base


# ---------------------------------------------------------------------------
# 1. Public Discovery, Attribution, Sharing, Rating & Discussion
# ---------------------------------------------------------------------------


@router.get("/organizations")
def list_verified_organizations(request: Request):
    """Public list of verified participating organizations (safe attribution fields only)."""
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)

    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select o.id, o.display_name, o.country_code, o.website, o.verification_status,
                   count(s.id) filter (
                       where s.publication_status = 'published' and s.verification_status = 'verified'
                   ) as published_solutions_count,
                   coalesce(sum(s.helpful_count) filter (
                       where s.publication_status = 'published' and s.verification_status = 'verified'
                   ), 0) as total_helpful_votes
            from enterprise.organizations o
            left join network.scam_solutions s on s.organization_id = o.id
            where o.organization_status = 'verified' and o.verification_status = 'verified'
            group by o.id
            order by published_solutions_count desc, o.display_name asc
            limit 50
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "display_name": r["display_name"],
                "country_code": r["country_code"],
                "website": r["website"],
                "verification_status": r["verification_status"],
                "published_solutions_count": r["published_solutions_count"],
                "total_helpful_votes": r["total_helpful_votes"],
            }
            for r in rows
        ]
    }


@router.get("/organizations/{org_id}/contributions")
def get_organization_contributions(org_id: str, request: Request):
    """Public attribution summary and verified published solutions for an organization."""
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)
    oid = _parse_uuid(org_id, "Organization")

    with service_context() as conn:
        org = fetch_one(
            conn,
            """
            select id, display_name, country_code, website, verification_status
            from enterprise.organizations
            where id = %s and organization_status = 'verified' and verification_status = 'verified'
            """,
            (oid,),
        )
        if org is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Organization not found.",
                status_code=404,
            )
        solutions = fetch_all(
            conn,
            """
            select s.*, o.display_name as org_display_name, o.country_code as org_country_code,
                   o.verification_status as org_verification_status
            from network.scam_solutions s
            join enterprise.organizations o on o.id = s.organization_id
            where s.organization_id = %s
              and s.publication_status = 'published'
              and s.verification_status = 'verified'
            order by s.published_at desc
            limit 50
            """,
            (oid,),
        )
        resolved_count_row = fetch_one(
            conn,
            """
            select count(distinct ec.id) as c
            from network.exchange_cases ec
            left join network.exchange_case_assignments a on a.exchange_case_id = ec.id
            where ec.workflow_stage = 'resolved'
              and (ec.assigned_organization_id = %s or a.organization_id = %s)
            """,
            (oid, oid),
        )

    serialized = [_serialize_public_solution(s) for s in solutions]
    avg_rating = (
        round(sum(s["average_rating"] for s in serialized if s["rating_count"] > 0) /
              max(1, sum(1 for s in serialized if s["rating_count"] > 0)), 2)
        if any(s["rating_count"] > 0 for s in serialized)
        else 0.0
    )
    return {
        "data": {
            "organization": {
                "id": str(org["id"]),
                "display_name": org["display_name"],
                "country_code": org["country_code"],
                "website": org["website"],
                "verification_status": org["verification_status"],
            },
            "metrics": {
                "published_solutions_count": len(serialized),
                "resolved_cases_count": resolved_count_row["c"] if resolved_count_row else 0,
                "average_rating": avg_rating,
                "total_helpful_votes": sum(s["helpful_count"] for s in serialized),
            },
            "solutions": serialized,
        }
    }


@router.get("/solutions")
def list_public_solutions(
    request: Request,
    category: str | None = None,
    source_type: str | None = None,
    solution_type: str | None = None,
    organization_id: str | None = None,
    q: str | None = None,
    sort: str = Query(default="recent", pattern="^(recent|highest_rated|most_helpful)$"),
    limit: int = Query(default=20, ge=1, le=50),
):
    """Public discovery feed of verified and published scam solutions."""
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)

    where = ["s.publication_status = 'published'", "s.verification_status = 'verified'"]
    params: list = []

    if category:
        where.append("s.category = %s")
        params.append(category)
    if source_type in ("organization_verified", "community_suggestion"):
        where.append("s.source_type = %s")
        params.append(source_type)
    if solution_type:
        where.append("s.solution_type = %s")
        params.append(solution_type)
    if organization_id:
        where.append("s.organization_id = %s")
        params.append(_parse_uuid(organization_id, "Organization"))
    if q and q.strip():
        like = f"%{q.strip()}%"
        where.append(
            "(coalesce(s.sanitized_public_title, s.title) ilike %s"
            " or coalesce(s.sanitized_public_summary, s.summary) ilike %s)"
        )
        params.extend([like, like])

    order_map = {
        "recent": "s.published_at desc nulls last, s.updated_at desc",
        "highest_rated": "s.average_rating desc, s.rating_count desc, s.published_at desc",
        "most_helpful": "s.helpful_count desc, s.average_rating desc, s.published_at desc",
    }
    params.append(limit)

    with service_context() as conn:
        rows = fetch_all(
            conn,
            f"""
            select s.*, o.display_name as org_display_name, o.country_code as org_country_code,
                   o.verification_status as org_verification_status
            from network.scam_solutions s
            left join enterprise.organizations o on o.id = s.organization_id
            where {' and '.join(where)}
            order by {order_map[sort]}
            limit %s
            """,
            params,
        )

    return {"data": [_serialize_public_solution(r) for r in rows]}


@router.get("/solutions/mine")
def list_my_solutions(request: Request, actor: Actor = Depends(get_actor)):
    """List solutions submitted by the current user (including pending/private drafts)."""
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select s.*, o.display_name as org_display_name, o.country_code as org_country_code,
                   o.verification_status as org_verification_status
            from network.scam_solutions s
            left join enterprise.organizations o on o.id = s.organization_id
            where s.submitted_by = %s
            order by s.updated_at desc
            limit 50
            """,
            (actor.user_id,),
        )
    return {"data": [_serialize_private_solution(r) for r in rows]}


@router.get("/solutions/{solution_ref_or_id}")
def get_solution_detail(solution_ref_or_id: str, request: Request):
    """Fetch solution detail, revision history, safe evidence summary, and approved comments."""
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)

    # Optional actor inspection for private draft access
    actor: Actor | None = None
    if request.headers.get("authorization", "").lower().startswith("bearer "):
        from app.api.dependencies import _bearer_token
        from app.core.permissions import load_actor
        from app.core.security import verify_access_token
        token = _bearer_token(request)
        claims = verify_access_token(token)
        with service_context() as conn:
            actor = load_actor(conn, claims.subject)

    is_ref = solution_ref_or_id.upper().startswith("SOL-")
    where_col = "s.solution_ref = %s" if is_ref else "s.id = %s"
    lookup_val = solution_ref_or_id.upper() if is_ref else _parse_uuid(solution_ref_or_id, "Solution")

    with service_context() as conn:
        sol = fetch_one(
            conn,
            f"""
            select s.*, o.display_name as org_display_name, o.country_code as org_country_code,
                   o.verification_status as org_verification_status
            from network.scam_solutions s
            left join enterprise.organizations o on o.id = s.organization_id
            where {where_col}
            """,
            (lookup_val,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )

        is_public = (
            sol["publication_status"] == "published" and sol["verification_status"] == "verified"
        )
        can_view_private = False
        if actor is not None:
            is_owner = sol["submitted_by"] == actor.user_id
            is_org_member = (
                sol["organization_id"] is not None
                and actor.membership(sol["organization_id"]) is not None
                and actor.membership(sol["organization_id"]).membership_status == "active"
            )
            is_reviewer = actor.has_role("moderator", "security_analyst", "platform_admin")
            can_view_private = is_owner or is_org_member or is_reviewer

        if not is_public and not can_view_private:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )

        rev_filter = "" if can_view_private else "and r.review_status = 'approved' and r.published_at is not null"
        revisions = fetch_all(
            conn,
            f"""
            select r.id, r.version_number, r.revision_type, r.title, r.summary,
                   r.change_reason, r.review_status, r.published_at, r.created_at
            from network.solution_revisions r
            where r.solution_id = %s {rev_filter}
            order by r.version_number desc
            """,
            (sol["id"],),
        )

        evidence_rows = fetch_all(
            conn,
            """
            select id, media_type, byte_size, scan_status, public_caption, created_at
            from network.solution_evidence
            where solution_id = %s and evidence_status = 'active'
            order by created_at asc
            """,
            (sol["id"],),
        )

        comments = fetch_all(
            conn,
            """
            select c.id, c.parent_comment_id, c.body, c.moderation_status,
                   c.created_at, p.display_name as author_name,
                   o.display_name as org_display_name
            from network.solution_comments c
            left join identity.profiles p on p.id = c.author_id
            left join enterprise.organizations o on o.id = c.organization_id
            where c.solution_id = %s and c.moderation_status = 'approved'
            order by c.created_at asc
            limit 100
            """,
            (sol["id"],),
        )

        case_trace = None
        if sol.get("exchange_case_id"):
            case_row = fetch_one(
                conn,
                "select id, workflow_stage, reported_at, investigating_at,"
                " organization_responded_at, solution_submitted_at, verified_at,"
                " published_at, resolved_at, resolution_summary"
                " from network.exchange_cases where id = %s",
                (sol["exchange_case_id"],),
            )
            if case_row:
                case_trace = {
                    "case_id": str(case_row["id"]),
                    "workflow_stage": case_row["workflow_stage"],
                    "resolution_summary": case_row["resolution_summary"],
                    "milestones": {
                        k: case_row[k].isoformat() if case_row[k] else None
                        for k in (
                            "reported_at", "investigating_at", "organization_responded_at",
                            "solution_submitted_at", "verified_at", "published_at", "resolved_at",
                        )
                    },
                }

    data = _serialize_private_solution(sol) if can_view_private else _serialize_public_solution(sol)
    data["revisions"] = [
        {
            "id": str(r["id"]),
            "version_number": r["version_number"],
            "revision_type": r["revision_type"],
            "title": r["title"],
            "summary": r["summary"],
            "change_reason": r["change_reason"],
            "review_status": r["review_status"],
            "published_at": r["published_at"].isoformat() if r["published_at"] else None,
            "created_at": r["created_at"].isoformat(),
        }
        for r in revisions
    ]
    data["evidence_summary"] = [
        {
            "id": str(e["id"]),
            "media_type": e["media_type"],
            "byte_size": e["byte_size"],
            "scan_status": e["scan_status"],
            "public_caption": e["public_caption"] or "Supporting evidence attachment (private storage)",
            "created_at": e["created_at"].isoformat(),
        }
        for e in evidence_rows
    ]
    data["comments"] = [
        {
            "id": str(c["id"]),
            "parent_comment_id": str(c["parent_comment_id"]) if c["parent_comment_id"] else None,
            "body": c["body"],
            "author_name": c["author_name"] or "Community Member",
            "organization_name": c["org_display_name"],
            "created_at": c["created_at"].isoformat(),
        }
        for c in comments
    ]
    data["case_trace"] = case_trace
    return {"data": data}


@router.post("/solutions/{solution_id}/share")
def share_solution(solution_id: str, request: Request):
    """Record a community share on a published solution and return its shareable path."""
    principal = request.client.host if request.client else "unknown"
    check_rate("public_read", principal, 120)
    sid = _parse_uuid(solution_id, "Solution")

    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            update network.scam_solutions
            set share_count = share_count + 1
            where id = %s and publication_status = 'published' and verification_status = 'verified'
            returning solution_ref, share_count
            """,
            (sid,),
        )
        row = cur.fetchone()
    if row is None:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message="Solution not found.",
            status_code=404,
        )
    return {
        "data": {
            "solution_ref": row[0],
            "share_count": row[1],
            "share_path": f"/exchange/{row[0]}",
        }
    }


@router.post("/solutions/{solution_id}/ratings")
def rate_solution(
    solution_id: str,
    payload: SolutionRatingCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Rate and mark helpfulness on a published solution (1 rating per user, upsert)."""
    sid = _parse_uuid(solution_id, "Solution")

    with service_context() as conn:
        cur = conn.cursor()
        sol = fetch_one(
            cur,
            "select id, submitted_by from network.scam_solutions"
            " where id = %s and publication_status = 'published' and verification_status = 'verified'"
            " for update",
            (sid,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )

        cur.execute(
            """
            insert into network.solution_ratings (solution_id, user_id, rating, is_helpful, feedback_note)
            values (%s, %s, %s, %s, %s)
            on conflict (solution_id, user_id) do update
                set rating = excluded.rating,
                    is_helpful = excluded.is_helpful,
                    feedback_note = excluded.feedback_note
            """,
            (sid, actor.user_id, payload.rating, payload.is_helpful, payload.feedback_note),
        )
        agg = fetch_one(
            cur,
            """
            select count(*) as cnt,
                   coalesce(sum(rating), 0) as total,
                   coalesce(round(avg(rating)::numeric, 2), 0.00) as avg_rating,
                   count(*) filter (where is_helpful) as helpful
            from network.solution_ratings
            where solution_id = %s
            """,
            (sid,),
        )
        cur.execute(
            """
            update network.scam_solutions
            set rating_count = %s, rating_sum = %s, average_rating = %s, helpful_count = %s
            where id = %s
            """,
            (agg["cnt"], agg["total"], agg["avg_rating"], agg["helpful"], sid),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="exchange.solution_rated",
            resource_type="scam_solution",
            resource_id=sid,
            request_id=response_id,
            metadata={"rating": payload.rating, "is_helpful": payload.is_helpful},
        )
    return {
        "data": {
            "solution_id": str(sid),
            "rating_count": agg["cnt"],
            "average_rating": float(agg["avg_rating"]),
            "helpful_count": agg["helpful"],
        }
    }


@router.post("/solutions/{solution_id}/comments", status_code=201)
def add_solution_comment(
    solution_id: str,
    payload: SolutionCommentCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Discuss a published solution. Comments with sensitive claims or links queue for review."""
    sid = _parse_uuid(solution_id, "Solution")
    org_uuid = None
    if payload.organization_id:
        org_uuid = _parse_uuid(payload.organization_id, "Organization")
        require_org_role(actor, org_uuid, ORG_ROLES_WRITE)

    parent_uuid = _parse_uuid(payload.parent_comment_id, "Parent comment") if payload.parent_comment_id else None
    has_sensitive, _flags = screen_sensitive_claims(payload.body)
    mod_status = "pending" if has_sensitive else "approved"

    with service_context() as conn:
        cur = conn.cursor()
        if org_uuid:
            verify_active_verified_org(cur, org_uuid)
        sol = fetch_one(
            cur,
            "select id, submitted_by, sanitized_public_title, title from network.scam_solutions"
            " where id = %s and publication_status = 'published' and verification_status = 'verified'",
            (sid,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )

        comment_id = uuid.uuid4()
        cur.execute(
            """
            insert into network.solution_comments
                (id, solution_id, author_id, organization_id, parent_comment_id,
                 body, contains_sensitive_claims, moderation_status)
            values (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (comment_id, sid, actor.user_id, org_uuid, parent_uuid, payload.body.strip(), has_sensitive, mod_status),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=org_uuid,
            action="exchange.comment_submitted",
            resource_type="solution_comment",
            resource_id=comment_id,
            request_id=response_id,
            metadata={"solution_id": str(sid), "moderation_status": mod_status},
        )
        if sol["submitted_by"] and sol["submitted_by"] != actor.user_id and mod_status == "approved":
            sol_title = sol.get("sanitized_public_title") or sol["title"]
            create_notification(
                cur,
                recipient_user_id=sol["submitted_by"],
                notification_type="comment_added",
                title="New discussion comment on your solution",
                body=f"A community member commented on '{sol_title}'.",
                resource_type="scam_solution",
                resource_id=sid,
            )

    return {
        "data": {
            "id": str(comment_id),
            "moderation_status": mod_status,
            "requires_human_review": has_sensitive,
        }
    }


# ---------------------------------------------------------------------------
# 2. Report Traceability & Solution Submission (Users, Researchers, Orgs)
# ---------------------------------------------------------------------------


@router.get("/reports/{report_id}/trace")
def get_report_exchange_trace(
    report_id: str,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    """Full traceable workflow view for a report (participants & reviewers only; PII-protected)."""
    rid = _parse_uuid(report_id, "Report")

    with service_context() as conn:
        report = fetch_one(
            conn,
            "select id, reporter_user_id, category, title, channel, region_code,"
            " is_ongoing, submission_status, visibility, submitted_at"
            " from network.reports where id = %s",
            (rid,),
        )
        if report is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Report not found.",
                status_code=404,
            )

        is_owner = report["reporter_user_id"] == actor.user_id
        is_reviewer = actor.has_role("moderator", "security_analyst", "platform_admin")

        ex_case = fetch_one(
            conn,
            "select * from network.exchange_cases where report_id = %s",
            (rid,),
        )
        assignments = []
        is_assigned_org = False
        if ex_case is not None:
            assignments = fetch_all(
                conn,
                """
                select a.id, a.organization_id, a.assignment_status, a.assigned_at,
                       o.display_name as org_display_name
                from network.exchange_case_assignments a
                join enterprise.organizations o on o.id = a.organization_id
                where a.exchange_case_id = %s
                order by a.assigned_at asc
                """,
                (ex_case["id"],),
            )
            assigned_org_ids = {a["organization_id"] for a in assignments}
            if ex_case.get("assigned_organization_id"):
                assigned_org_ids.add(ex_case["assigned_organization_id"])
            is_assigned_org = any(
                actor.membership(oid) and actor.membership(oid).membership_status == "active"
                for oid in assigned_org_ids
            )

        if not (is_owner or is_reviewer or is_assigned_org):
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Report not found.",
                status_code=404,
            )

        timeline = []
        responses = []
        solutions = []
        if ex_case is not None:
            timeline = fetch_all(
                conn,
                """
                select t.id, t.from_stage, t.to_stage, t.event_type, t.summary,
                       t.created_at, o.display_name as org_display_name
                from network.exchange_timeline_events t
                left join enterprise.organizations o on o.id = t.organization_id
                where t.exchange_case_id = %s
                order by t.created_at asc
                """,
                (ex_case["id"],),
            )
            responses = fetch_all(
                conn,
                """
                select r.id, r.organization_id, r.response_type, r.title, r.body,
                       r.corrective_actions, r.review_status, r.visibility,
                       r.contains_sensitive_claims, r.created_at,
                       o.display_name as org_display_name
                from network.organization_responses r
                join enterprise.organizations o on o.id = r.organization_id
                where r.exchange_case_id = %s
                order by r.created_at desc
                """,
                (ex_case["id"],),
            )
            solutions = fetch_all(
                conn,
                """
                select s.*, o.display_name as org_display_name, o.country_code as org_country_code,
                       o.verification_status as org_verification_status
                from network.scam_solutions s
                left join enterprise.organizations o on o.id = s.organization_id
                where s.report_id = %s
                order by s.created_at desc
                """,
                (rid,),
            )

    # Privacy guarantee: assigned org members only receive the victim-safe sanitized brief,
    # never raw reporter_user_id or unredacted report details.
    return {
        "data": {
            "report": {
                "id": str(report["id"]),
                "category": report["category"],
                "title": report["title"] if (is_owner or is_reviewer) else "Sanitized Investigation Case",
                "channel": report["channel"],
                "region_code": report["region_code"],
                "is_ongoing": report["is_ongoing"],
                "submission_status": report["submission_status"],
                "visibility": report["visibility"],
                "submitted_at": report["submitted_at"].isoformat(),
            },
            "case": {
                "id": str(ex_case["id"]),
                "workflow_stage": ex_case["workflow_stage"],
                "sanitized_case_brief": ex_case["sanitized_case_brief"],
                "resolution_summary": ex_case["resolution_summary"],
                "milestones": {
                    k: ex_case[k].isoformat() if ex_case[k] else None
                    for k in (
                        "reported_at", "investigating_at", "organization_responded_at",
                        "solution_submitted_at", "verified_at", "published_at", "resolved_at",
                    )
                },
            } if ex_case else None,
            "assignments": [
                {
                    "id": str(a["id"]),
                    "organization_id": str(a["organization_id"]),
                    "organization_name": a["org_display_name"],
                    "assignment_status": a["assignment_status"],
                    "assigned_at": a["assigned_at"].isoformat(),
                }
                for a in assignments
            ],
            "timeline": [
                {
                    "id": str(t["id"]),
                    "from_stage": t["from_stage"],
                    "to_stage": t["to_stage"],
                    "event_type": t["event_type"],
                    "summary": t["summary"],
                    "organization_name": t["org_display_name"],
                    "created_at": t["created_at"].isoformat(),
                }
                for t in timeline
            ],
            "organization_responses": [
                {
                    "id": str(r["id"]),
                    "organization_id": str(r["organization_id"]),
                    "organization_name": r["org_display_name"],
                    "response_type": r["response_type"],
                    "title": r["title"],
                    "body": r["body"],
                    "corrective_actions": r["corrective_actions"] or [],
                    "review_status": r["review_status"],
                    "visibility": r["visibility"],
                    "contains_sensitive_claims": bool(r["contains_sensitive_claims"]),
                    "created_at": r["created_at"].isoformat(),
                }
                for r in responses
            ],
            "solutions": [_serialize_private_solution(s) for s in solutions],
        }
    }


@router.post("/solutions", status_code=201)
def submit_solution(
    payload: SolutionCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Submit an organization solution or community/researcher solution (always queued for review)."""
    require(actor, "solution.submit")

    org_uuid = None
    if payload.organization_id:
        org_uuid = _parse_uuid(payload.organization_id, "Organization")
        require_org_role(actor, org_uuid, ORG_ROLES_WRITE)
        source_type = "organization_verified"
        role_label = "organization_member"
    else:
        source_type = "community_suggestion"
        role_label = (
            payload.submitter_role_label
            if payload.submitter_role_label in ("reporter", "community_member", "researcher")
            else "community_member"
        )

    report_uuid = _parse_uuid(payload.report_id, "Report") if payload.report_id else None
    threat_uuid = _parse_uuid(payload.threat_id, "Threat") if payload.threat_id else None

    has_sensitive, claim_flags = screen_sensitive_claims(
        payload.title,
        payload.summary,
        *payload.recovery_steps,
        *payload.prevention_steps,
        *payload.corrective_actions,
        user_flagged=payload.contains_sensitive_claims,
    )

    with service_context() as conn:
        cur = conn.cursor()
        if org_uuid:
            verify_active_verified_org(cur, org_uuid)

        ex_case_id = None
        reporter_id = None
        if report_uuid:
            rep = fetch_one(
                cur,
                "select id, reporter_user_id, category, title, description"
                " from network.reports where id = %s",
                (report_uuid,),
            )
            if rep is None:
                raise AppError(
                    code=ErrorCodes.RESOURCE_NOT_FOUND,
                    message="Report not found.",
                    status_code=404,
                )
            reporter_id = rep["reporter_user_id"]
            ex_case = ensure_exchange_case(
                cur,
                report_id=report_uuid,
                category=rep["category"],
                title=rep["title"],
                description=rep["description"],
                reporter_user_id=reporter_id,
                request_id=response_id,
            )
            ex_case_id = ex_case["id"]

        if threat_uuid:
            th = fetch_one(cur, "select id from network.threats where id = %s", (threat_uuid,))
            if th is None:
                raise AppError(
                    code=ErrorCodes.RESOURCE_NOT_FOUND,
                    message="Threat not found.",
                    status_code=404,
                )

        sol_id = uuid.uuid4()
        cur.execute(
            """
            insert into network.scam_solutions
                (id, exchange_case_id, report_id, threat_id, category, source_type,
                 solution_type, submitted_by, submitter_role_label, organization_id,
                 title, summary, recovery_steps, prevention_steps, corrective_actions,
                 contains_sensitive_claims, sensitive_claim_flags, requires_human_review,
                 verification_status, publication_status)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, true,
                    'pending_review', 'private')
            returning solution_ref, created_at
            """,
            (
                sol_id,
                ex_case_id,
                report_uuid,
                threat_uuid,
                payload.category,
                source_type,
                payload.solution_type,
                actor.user_id,
                role_label,
                org_uuid,
                payload.title.strip(),
                payload.summary.strip(),
                json.dumps([s.strip() for s in payload.recovery_steps if s.strip()]),
                json.dumps([s.strip() for s in payload.prevention_steps if s.strip()]),
                json.dumps([s.strip() for s in payload.corrective_actions if s.strip()]),
                has_sensitive,
                json.dumps(claim_flags),
            ),
        )
        sol_row = cur.fetchone()

        cur.execute(
            """
            insert into network.solution_revisions
                (solution_id, version_number, revision_type, title, summary,
                 recovery_steps, prevention_steps, corrective_actions, change_reason,
                 contains_sensitive_claims, review_status, submitted_by)
            values (%s, 1, 'initial', %s, %s, %s, %s, %s,
                    'Initial submission for V SURAKSHA verification.', %s, 'pending_review', %s)
            """,
            (
                sol_id,
                payload.title.strip(),
                payload.summary.strip(),
                json.dumps([s.strip() for s in payload.recovery_steps if s.strip()]),
                json.dumps([s.strip() for s in payload.prevention_steps if s.strip()]),
                json.dumps([s.strip() for s in payload.corrective_actions if s.strip()]),
                has_sensitive,
                actor.user_id,
            ),
        )

        if ex_case_id is not None:
            cur_stage = fetch_one(
                cur, "select workflow_stage from network.exchange_cases where id = %s", (ex_case_id,)
            )["workflow_stage"]
            if cur_stage in ("investigating", "organization_responded"):
                advance_exchange_stage(
                    cur,
                    exchange_case_id=ex_case_id,
                    target_stage="solution_submitted",
                    actor_user_id=actor.user_id,
                    organization_id=org_uuid,
                    request_id=response_id,
                    event_type="exchange.solution_submitted",
                    summary=f"Solution {sol_row[0]} submitted for V SURAKSHA verification.",
                    metadata={"solution_id": str(sol_id), "source_type": source_type},
                )
            else:
                record_timeline_event(
                    cur,
                    exchange_case_id=ex_case_id,
                    report_id=report_uuid,
                    from_stage=cur_stage,
                    to_stage=cur_stage,
                    event_type="exchange.solution_submitted",
                    actor_user_id=actor.user_id,
                    organization_id=org_uuid,
                    summary=f"Additional solution {sol_row[0]} submitted for review.",
                    metadata={"solution_id": str(sol_id), "source_type": source_type},
                )
            if reporter_id and reporter_id != actor.user_id:
                create_notification(
                    cur,
                    recipient_user_id=reporter_id,
                    organization_id=org_uuid,
                    notification_type="solution_submitted",
                    title="A solution was submitted for your report",
                    body=f"Solution {sol_row[0]} is queued for V SURAKSHA human verification.",
                    resource_type="network_report",
                    resource_id=report_uuid,
                )

        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=org_uuid,
            action="exchange.solution_submitted",
            resource_type="scam_solution",
            resource_id=sol_id,
            request_id=response_id,
            metadata={"source_type": source_type, "contains_sensitive_claims": has_sensitive},
        )
        write_outbox(
            cur,
            event_type="exchange.solution_submitted",
            aggregate_type="scam_solution",
            aggregate_id=sol_id,
            payload={"solution_id": str(sol_id), "source_type": source_type},
        )

    return {
        "data": {
            "id": str(sol_id),
            "solution_ref": sol_row[0],
            "source_type": source_type,
            "verification_status": "pending_review",
            "publication_status": "private",
            "contains_sensitive_claims": has_sensitive,
            "sensitive_claim_flags": claim_flags,
            "requires_human_review": True,
            "created_at": sol_row[1].isoformat(),
        }
    }


@router.post("/solutions/{solution_id}/evidence-intents", status_code=201)
def create_solution_evidence_intent(
    solution_id: str,
    payload: EvidenceIntentCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Authorize private evidence upload for a solution."""
    sid = _parse_uuid(solution_id, "Solution")
    if not payload.media_type.startswith(ALLOWED_MEDIA_PREFIXES):
        raise AppError(
            code="FILE_TYPE_NOT_ALLOWED",
            message="File type not allowed.",
            status_code=415,
        )

    with user_db(request) as conn:
        cur = conn.cursor()
        sol = fetch_one(
            cur,
            "select id, submitted_by, organization_id from network.scam_solutions where id = %s",
            (sid,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )
        is_owner = sol["submitted_by"] == actor.user_id
        is_org_writer = bool(
            sol["organization_id"]
            and actor.membership(sol["organization_id"])
            and actor.membership(sol["organization_id"]).membership_status == "active"
            and actor.membership(sol["organization_id"]).membership_role in ORG_ROLES_WRITE
        )
        if not (is_owner or is_org_writer):
            raise AppError(
                code=ErrorCodes.PERMISSION_DENIED,
                message="You cannot attach evidence to this solution.",
                status_code=403,
            )

        evidence_id = uuid.uuid4()
        object_path = f"solutions/{sid}/{evidence_id}/{secrets.token_urlsafe(16)}"
        cur.execute(
            """
            insert into network.solution_evidence
                (id, solution_id, uploaded_by, bucket_name, object_path,
                 original_filename, media_type, byte_size, sha256_hex)
            values (%s, %s, %s, 'private-evidence', %s, %s, %s, %s, %s)
            returning id
            """,
            (
                evidence_id, sid, actor.user_id, object_path,
                payload.original_filename, payload.media_type, payload.byte_size, payload.sha256_hex,
            ),
        )
        from app.services.storage import create_signed_upload_url
        upload_url = create_signed_upload_url("private-evidence", object_path)
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=sol["organization_id"],
            action="exchange.solution_evidence_requested",
            resource_type="solution_evidence",
            resource_id=evidence_id,
            request_id=response_id,
        )
    return {
        "data": {
            "evidence_id": str(evidence_id),
            "object_path": object_path,
            "bucket": "private-evidence",
            "upload_url": upload_url,
        }
    }


@router.post("/solutions/{solution_id}/evidence/{evidence_id}/complete")
def complete_solution_evidence(
    solution_id: str,
    evidence_id: str,
    _payload: EvidenceComplete,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    sid = _parse_uuid(solution_id, "Solution")
    eid = _parse_uuid(evidence_id, "Evidence")
    with user_db(request) as conn:
        cur = conn.cursor()
        row = fetch_one(
            cur,
            "select uploaded_by, object_path, scan_status"
            " from network.solution_evidence where id = %s and solution_id = %s",
            (eid, sid),
        )
        if row is None or row["uploaded_by"] != actor.user_id:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Evidence not found.",
                status_code=404,
            )
        from app.services.storage import verify_object_exists
        verify_object_exists("private-evidence", row["object_path"])
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="exchange.solution_evidence_completed",
            resource_type="solution_evidence",
            resource_id=eid,
            request_id=response_id,
        )
    return {"data": {"evidence_id": str(eid), "scan_status": row["scan_status"]}}


@router.post("/solutions/{solution_id}/corrections", status_code=201)
def submit_solution_correction(
    solution_id: str,
    payload: SolutionCorrectionCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Submit an update or post-publication correction (queued for human review)."""
    sid = _parse_uuid(solution_id, "Solution")

    has_sensitive, claim_flags = screen_sensitive_claims(
        payload.title,
        payload.summary,
        payload.change_reason,
        *payload.recovery_steps,
        *payload.prevention_steps,
        *payload.corrective_actions,
        user_flagged=payload.contains_sensitive_claims,
    )

    with service_context() as conn:
        cur = conn.cursor()
        sol = fetch_one(
            cur,
            "select id, submitted_by, organization_id, solution_ref"
            " from network.scam_solutions where id = %s for update",
            (sid,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )
        is_owner = sol["submitted_by"] == actor.user_id
        is_org_writer = bool(
            sol["organization_id"]
            and actor.membership(sol["organization_id"])
            and actor.membership(sol["organization_id"]).membership_status == "active"
            and actor.membership(sol["organization_id"]).membership_role in ORG_ROLES_WRITE
        )
        is_reviewer = actor.has_role("moderator", "security_analyst", "platform_admin")
        if not (is_owner or is_org_writer or is_reviewer):
            raise AppError(
                code=ErrorCodes.PERMISSION_DENIED,
                message="Only the solution author, owning organization, or reviewers can propose corrections.",
                status_code=403,
            )

        ver_row = fetch_one(
            cur,
            "select coalesce(max(version_number), 0) + 1 as next_ver"
            " from network.solution_revisions where solution_id = %s",
            (sid,),
        )
        next_ver = ver_row["next_ver"]
        rev_id = uuid.uuid4()
        cur.execute(
            """
            insert into network.solution_revisions
                (id, solution_id, version_number, revision_type, title, summary,
                 recovery_steps, prevention_steps, corrective_actions, change_reason,
                 contains_sensitive_claims, review_status, submitted_by)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending_review', %s)
            """,
            (
                rev_id,
                sid,
                next_ver,
                payload.revision_type,
                payload.title.strip(),
                payload.summary.strip(),
                json.dumps([s.strip() for s in payload.recovery_steps if s.strip()]),
                json.dumps([s.strip() for s in payload.prevention_steps if s.strip()]),
                json.dumps([s.strip() for s in payload.corrective_actions if s.strip()]),
                payload.change_reason.strip(),
                has_sensitive,
                actor.user_id,
            ),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=sol["organization_id"],
            action="exchange.correction_submitted",
            resource_type="solution_revision",
            resource_id=rev_id,
            request_id=response_id,
            metadata={
                "solution_id": str(sid),
                "version_number": next_ver,
                "revision_type": payload.revision_type,
                "sensitive_flags": claim_flags,
            },
        )
    return {
        "data": {
            "revision_id": str(rev_id),
            "solution_id": str(sid),
            "version_number": next_ver,
            "revision_type": payload.revision_type,
            "review_status": "pending_review",
            "contains_sensitive_claims": has_sensitive,
        }
    }


# ---------------------------------------------------------------------------
# 3. Organization Investigation & Response Workspace
# ---------------------------------------------------------------------------


@router.get("/organizations/{org_id}/cases")
def list_organization_assigned_cases(
    org_id: str,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    """List exchange cases assigned to this organization (sanitized briefs only; no raw victim PII)."""
    oid = _parse_uuid(org_id, "Organization")
    actor.active_membership(oid)

    with service_context() as conn:
        verify_active_verified_org(conn, oid)
        rows = fetch_all(
            conn,
            """
            select ec.id as case_id, ec.report_id, ec.workflow_stage,
                   ec.sanitized_case_brief, ec.reported_at, ec.updated_at,
                   r.category, r.channel, r.region_code, r.is_ongoing,
                   a.assignment_status, a.assigned_at
            from network.exchange_case_assignments a
            join network.exchange_cases ec on ec.id = a.exchange_case_id
            join network.reports r on r.id = ec.report_id
            where a.organization_id = %s
            order by ec.updated_at desc
            limit 50
            """,
            (oid,),
        )
    return {
        "data": [
            {
                "case_id": str(r["case_id"]),
                "report_id": str(r["report_id"]),
                "workflow_stage": r["workflow_stage"],
                "assignment_status": r["assignment_status"],
                "category": r["category"],
                "channel": r["channel"],
                "region_code": r["region_code"],
                "is_ongoing": r["is_ongoing"],
                "sanitized_case_brief": r["sanitized_case_brief"],
                "assigned_at": r["assigned_at"].isoformat(),
                "updated_at": r["updated_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/cases/{case_id}/start-investigation")
def start_investigation(
    case_id: str,
    request: Request,
    organization_id: str | None = None,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Authorized assigned org (or platform reviewer) starts investigating a reported case."""
    cid = _parse_uuid(case_id, "Exchange case")
    is_reviewer = actor.has_role("moderator", "security_analyst", "platform_admin")

    with service_context() as conn:
        cur = conn.cursor()
        ex_case = fetch_one(
            cur,
            "select id, report_id, workflow_stage, assigned_organization_id"
            " from network.exchange_cases where id = %s",
            (cid,),
        )
        if ex_case is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Exchange case not found.",
                status_code=404,
            )

        org_uuid = None
        if organization_id:
            org_uuid = _parse_uuid(organization_id, "Organization")
        elif ex_case["assigned_organization_id"]:
            org_uuid = ex_case["assigned_organization_id"]

        if not is_reviewer:
            if org_uuid is None:
                raise AppError(
                    code=ErrorCodes.PERMISSION_DENIED,
                    message="Organization membership required to investigate this case.",
                    status_code=403,
                )
            require_org_role(actor, org_uuid, ORG_ROLES_WRITE)
            verify_active_verified_org(cur, org_uuid)
            assignment = fetch_one(
                cur,
                "select id from network.exchange_case_assignments"
                " where exchange_case_id = %s and organization_id = %s",
                (cid, org_uuid),
            )
            if assignment is None:
                raise AppError(
                    code=ErrorCodes.TENANT_ACCESS_DENIED,
                    message="Case is not assigned to your organization.",
                    status_code=403,
                )

        if org_uuid:
            cur.execute(
                """
                update network.exchange_case_assignments
                set assignment_status = 'investigating', claimed_by = %s
                where exchange_case_id = %s and organization_id = %s
                """,
                (actor.user_id, cid, org_uuid),
            )

        updated = advance_exchange_stage(
            cur,
            exchange_case_id=cid,
            target_stage="investigating",
            actor_user_id=actor.user_id,
            organization_id=org_uuid,
            request_id=response_id,
            event_type="exchange.investigating",
            summary="Investigation started on reported scam case.",
        )

        # Keep underlying report submission_status coherent without regressing later states
        cur.execute(
            """
            update network.reports
            set submission_status = 'under_review'
            where id = %s and submission_status in ('submitted', 'ai_analyzed')
            """,
            (ex_case["report_id"],),
        )
        rep = fetch_one(
            cur, "select reporter_user_id from network.reports where id = %s", (ex_case["report_id"],)
        )
        if rep and rep["reporter_user_id"] and rep["reporter_user_id"] != actor.user_id:
            create_notification(
                cur,
                recipient_user_id=rep["reporter_user_id"],
                organization_id=org_uuid,
                notification_type="investigating",
                title="Investigation started on your report",
                body="An authorized team has begun investigating your reported scam.",
                resource_type="network_report",
                resource_id=ex_case["report_id"],
            )
    return {"data": {"case_id": str(updated["id"]), "workflow_stage": updated["workflow_stage"]}}


@router.post("/cases/{case_id}/responses", status_code=201)
def submit_organization_response(
    case_id: str,
    payload: OrganizationResponseCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Authorized verified organization submits an official response on an assigned case."""
    cid = _parse_uuid(case_id, "Exchange case")
    oid = _parse_uuid(payload.organization_id, "Organization")
    require_org_role(actor, oid, ORG_ROLES_WRITE)

    has_sensitive, claim_flags = screen_sensitive_claims(
        payload.title,
        payload.body,
        *payload.corrective_actions,
        user_flagged=payload.contains_sensitive_claims,
    )

    with service_context() as conn:
        cur = conn.cursor()
        org = verify_active_verified_org(cur, oid)
        ex_case = fetch_one(
            cur,
            "select id, report_id, workflow_stage from network.exchange_cases where id = %s for update",
            (cid,),
        )
        if ex_case is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Exchange case not found.",
                status_code=404,
            )

        assignment = fetch_one(
            cur,
            "select id from network.exchange_case_assignments"
            " where exchange_case_id = %s and organization_id = %s",
            (cid, oid),
        )
        if assignment is None:
            raise AppError(
                code=ErrorCodes.TENANT_ACCESS_DENIED,
                message="This case is not assigned to your organization.",
                status_code=403,
            )

        if STAGE_ORDER[ex_case["workflow_stage"]] < STAGE_ORDER["investigating"]:
            advance_exchange_stage(
                cur,
                exchange_case_id=cid,
                target_stage="investigating",
                actor_user_id=actor.user_id,
                organization_id=oid,
                request_id=response_id,
                event_type="exchange.investigating",
                summary=f"{org['display_name']} began investigating the case.",
            )

        resp_id = uuid.uuid4()
        cur.execute(
            """
            insert into network.organization_responses
                (id, exchange_case_id, report_id, organization_id, author_user_id,
                 response_type, title, body, corrective_actions,
                 contains_sensitive_claims, sensitive_claim_flags,
                 review_status, visibility)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending_review', 'case_participants')
            returning created_at
            """,
            (
                resp_id,
                cid,
                ex_case["report_id"],
                oid,
                actor.user_id,
                payload.response_type,
                payload.title.strip(),
                payload.body.strip(),
                json.dumps([a.strip() for a in payload.corrective_actions if a.strip()]),
                has_sensitive,
                json.dumps(claim_flags),
            ),
        )
        created_at = cur.fetchone()[0]

        cur.execute(
            """
            update network.exchange_case_assignments
            set assignment_status = 'responded'
            where exchange_case_id = %s and organization_id = %s
            """,
            (cid, oid),
        )

        updated_case = advance_exchange_stage(
            cur,
            exchange_case_id=cid,
            target_stage="organization_responded",
            actor_user_id=actor.user_id,
            organization_id=oid,
            request_id=response_id,
            event_type="exchange.org_responded",
            summary=f"{org['display_name']} submitted an official {payload.response_type} response.",
            metadata={"response_id": str(resp_id)},
            allow_same_or_later=True,
        )

        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=oid,
            action="exchange.org_responded",
            resource_type="organization_response",
            resource_id=resp_id,
            request_id=response_id,
            metadata={"case_id": str(cid), "contains_sensitive_claims": has_sensitive},
        )

        rep = fetch_one(
            cur, "select reporter_user_id from network.reports where id = %s", (ex_case["report_id"],)
        )
        if rep and rep["reporter_user_id"] and rep["reporter_user_id"] != actor.user_id:
            create_notification(
                cur,
                recipient_user_id=rep["reporter_user_id"],
                organization_id=oid,
                notification_type="organization_responded",
                title=f"{org['display_name']} responded to your scam report",
                body=f"Official response submitted: {payload.title.strip()}",
                resource_type="network_report",
                resource_id=ex_case["report_id"],
            )

    return {
        "data": {
            "id": str(resp_id),
            "exchange_case_id": str(cid),
            "workflow_stage": updated_case["workflow_stage"],
            "review_status": "pending_review",
            "contains_sensitive_claims": has_sensitive,
            "sensitive_claim_flags": claim_flags,
            "created_at": created_at.isoformat(),
        }
    }


# ---------------------------------------------------------------------------
# 4. V SURAKSHA Human Moderation, Assignment, Verification, Publication & Resolution
# ---------------------------------------------------------------------------


@router.get("/moderation/queue")
def get_exchange_moderation_queue(
    request: Request,
    actor: Actor = Depends(get_actor),
):
    """Unified V SURAKSHA reviewer queue for solutions, org responses, corrections, comments, and unassigned cases."""
    _require_reviewer(actor, "solution.moderate")

    with service_context() as conn:
        pending_solutions = fetch_all(
            conn,
            """
            select s.*, o.display_name as org_display_name, o.country_code as org_country_code,
                   o.verification_status as org_verification_status
            from network.scam_solutions s
            left join enterprise.organizations o on o.id = s.organization_id
            where s.verification_status in ('pending_review', 'changes_requested')
               or (s.verification_status = 'verified' and s.publication_status = 'private')
            order by s.contains_sensitive_claims desc, s.created_at asc
            limit 50
            """,
        )
        pending_responses = fetch_all(
            conn,
            """
            select r.id, r.exchange_case_id, r.report_id, r.organization_id, r.author_user_id,
                   r.response_type, r.title, r.body, r.contains_sensitive_claims, r.sensitive_claim_flags,
                   r.review_status, r.created_at, o.display_name as org_display_name
            from network.organization_responses r
            join enterprise.organizations o on o.id = r.organization_id
            where r.review_status = 'pending_review'
            order by r.contains_sensitive_claims desc, r.created_at asc
            limit 50
            """,
        )
        pending_revisions = fetch_all(
            conn,
            """
            select rv.id, rv.solution_id, rv.version_number, rv.revision_type, rv.title,
                   rv.summary, rv.change_reason, rv.contains_sensitive_claims, rv.submitted_by,
                   rv.created_at, s.solution_ref, s.organization_id
            from network.solution_revisions rv
            join network.scam_solutions s on s.id = rv.solution_id
            where rv.review_status = 'pending_review' and rv.version_number > 1
            order by rv.created_at asc
            limit 50
            """,
        )
        pending_comments = fetch_all(
            conn,
            """
            select c.id, c.solution_id, c.body, c.contains_sensitive_claims, c.moderation_status,
                   c.created_at, s.solution_ref
            from network.solution_comments c
            join network.scam_solutions s on s.id = c.solution_id
            where c.moderation_status in ('pending', 'flagged')
            order by c.created_at asc
            limit 50
            """,
        )
        open_cases = fetch_all(
            conn,
            """
            select ec.id as case_id, ec.report_id, ec.workflow_stage, ec.sanitized_case_brief,
                   ec.assigned_organization_id, ec.reported_at, r.category, r.title as report_title
            from network.exchange_cases ec
            join network.reports r on r.id = ec.report_id
            where ec.workflow_stage <> 'resolved'
            order by ec.reported_at desc
            limit 50
            """,
        )

    # Separation of duties: filter out items submitted by or belonging to the caller's own org
    active_org_ids = {
        m.organization_id for m in actor.memberships if m.membership_status == "active"
    }
    filtered_solutions = [
        _serialize_private_solution(s)
        for s in pending_solutions
        if s["submitted_by"] != actor.user_id and s.get("organization_id") not in active_org_ids
    ]
    filtered_responses = [
        {
            "id": str(r["id"]),
            "exchange_case_id": str(r["exchange_case_id"]),
            "report_id": str(r["report_id"]),
            "organization_id": str(r["organization_id"]),
            "organization_name": r["org_display_name"],
            "response_type": r["response_type"],
            "title": r["title"],
            "body": r["body"],
            "contains_sensitive_claims": bool(r["contains_sensitive_claims"]),
            "sensitive_claim_flags": r["sensitive_claim_flags"] or [],
            "review_status": r["review_status"],
            "created_at": r["created_at"].isoformat(),
        }
        for r in pending_responses
        if r["author_user_id"] != actor.user_id and r["organization_id"] not in active_org_ids
    ]
    filtered_revisions = [
        {
            "id": str(rv["id"]),
            "solution_id": str(rv["solution_id"]),
            "solution_ref": rv["solution_ref"],
            "version_number": rv["version_number"],
            "revision_type": rv["revision_type"],
            "title": rv["title"],
            "summary": rv["summary"],
            "change_reason": rv["change_reason"],
            "contains_sensitive_claims": bool(rv["contains_sensitive_claims"]),
            "created_at": rv["created_at"].isoformat(),
        }
        for rv in pending_revisions
        if rv["submitted_by"] != actor.user_id and rv.get("organization_id") not in active_org_ids
    ]

    return {
        "data": {
            "solutions": filtered_solutions,
            "organization_responses": filtered_responses,
            "revisions": filtered_revisions,
            "comments": [
                {
                    "id": str(c["id"]),
                    "solution_id": str(c["solution_id"]),
                    "solution_ref": c["solution_ref"],
                    "body": c["body"],
                    "contains_sensitive_claims": bool(c["contains_sensitive_claims"]),
                    "moderation_status": c["moderation_status"],
                    "created_at": c["created_at"].isoformat(),
                }
                for c in pending_comments
            ],
            "cases": [
                {
                    "case_id": str(c["case_id"]),
                    "report_id": str(c["report_id"]),
                    "workflow_stage": c["workflow_stage"],
                    "category": c["category"],
                    "report_title": c["report_title"],
                    "sanitized_case_brief": c["sanitized_case_brief"],
                    "assigned_organization_id": (
                        str(c["assigned_organization_id"]) if c["assigned_organization_id"] else None
                    ),
                    "reported_at": c["reported_at"].isoformat(),
                }
                for c in open_cases
            ],
        }
    }


@router.post("/cases/{case_id}/assign", status_code=201)
def assign_case_to_organization(
    case_id: str,
    payload: CaseAssignRequest,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Assign a scam report case to a verified organization with a victim-safe sanitized brief."""
    _require_reviewer(actor, "exchange.case.assign")
    cid = _parse_uuid(case_id, "Exchange case")
    oid = _parse_uuid(payload.organization_id, "Organization")

    with service_context() as conn:
        cur = conn.cursor()
        org = verify_active_verified_org(cur, oid)
        ex_case = fetch_one(
            cur,
            "select id, report_id, workflow_stage, sanitized_case_brief"
            " from network.exchange_cases where id = %s for update",
            (cid,),
        )
        if ex_case is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Exchange case not found.",
                status_code=404,
            )

        brief = (
            payload.sanitized_case_brief.strip()
            if payload.sanitized_case_brief
            else ex_case["sanitized_case_brief"]
        )
        cur.execute(
            """
            update network.exchange_cases
            set assigned_organization_id = coalesce(assigned_organization_id, %s),
                sanitized_case_brief = %s
            where id = %s
            """,
            (oid, brief, cid),
        )
        cur.execute(
            """
            insert into network.exchange_case_assignments
                (exchange_case_id, organization_id, assignment_status, assigned_by)
            values (%s, %s, %s, %s)
            on conflict (exchange_case_id, organization_id) do update
                set assignment_status = excluded.assignment_status
            returning id
            """,
            (cid, oid, "investigating" if payload.start_investigation else "assigned", actor.user_id),
        )
        assignment_id = cur.fetchone()[0]

        if payload.start_investigation and ex_case["workflow_stage"] == "reported":
            advance_exchange_stage(
                cur,
                exchange_case_id=cid,
                target_stage="investigating",
                actor_user_id=actor.user_id,
                organization_id=oid,
                request_id=response_id,
                event_type="exchange.case_assigned",
                summary=f"Case assigned to {org['display_name']} for investigation.",
                metadata={"organization_id": str(oid)},
            )
            cur.execute(
                """
                update network.reports set submission_status = 'under_review'
                where id = %s and submission_status in ('submitted', 'ai_analyzed')
                """,
                (ex_case["report_id"],),
            )
        else:
            record_timeline_event(
                cur,
                exchange_case_id=cid,
                report_id=ex_case["report_id"],
                from_stage=ex_case["workflow_stage"],
                to_stage=ex_case["workflow_stage"],
                event_type="exchange.case_assigned",
                actor_user_id=actor.user_id,
                organization_id=oid,
                summary=f"Case routed to {org['display_name']} for investigation.",
            )

        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=oid,
            action="exchange.case_assigned",
            resource_type="exchange_case_assignment",
            resource_id=assignment_id,
            request_id=response_id,
            metadata={"case_id": str(cid), "organization_id": str(oid)},
        )
        notify_organization_members(
            cur,
            organization_id=oid,
            notification_type="case_assigned",
            title="New scam investigation case assigned",
            body=f"V SURAKSHA assigned a sanitized scam case to {org['display_name']}.",
            resource_type="exchange_case",
            resource_id=cid,
        )

    stage_out = (
        "investigating"
        if (payload.start_investigation and ex_case["workflow_stage"] == "reported")
        else ex_case["workflow_stage"]
    )
    return {
        "data": {
            "assignment_id": str(assignment_id),
            "case_id": str(cid),
            "organization_id": str(oid),
            "workflow_stage": stage_out,
        }
    }


@router.post("/responses/{response_id}/review")
def review_organization_response(
    response_id: str,
    payload: OrganizationResponseReview,
    request: Request,
    req_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """V SURAKSHA human review of an organization's official response."""
    _require_reviewer(actor, "solution.moderate")
    rid = _parse_uuid(response_id, "Organization response")

    with service_context() as conn:
        cur = conn.cursor()
        resp = fetch_one(
            cur,
            "select * from network.organization_responses where id = %s for update",
            (rid,),
        )
        if resp is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Organization response not found.",
                status_code=404,
            )
        if resp["author_user_id"] == actor.user_id or (
            actor.membership(resp["organization_id"])
            and actor.membership(resp["organization_id"]).membership_status == "active"
        ):
            raise AppError(
                code=ErrorCodes.PERMISSION_DENIED,
                message="Conflict of interest: cannot review your own organization's response.",
                status_code=403,
            )

        status_map = {
            "verify": "verified",
            "request_changes": "changes_requested",
            "reject": "rejected",
        }
        new_status = status_map[payload.decision]
        visibility = (
            "public_sanitized"
            if (new_status == "verified" and payload.publish_publicly)
            else "case_participants"
        )

        cur.execute(
            """
            update network.organization_responses
            set review_status = %s,
                visibility = %s,
                reviewed_by = %s,
                reviewed_at = now(),
                review_notes = %s,
                published_at = case when %s = 'public_sanitized' then now() else null end
            where id = %s
            """,
            (new_status, visibility, actor.user_id, payload.review_notes, visibility, rid),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=resp["organization_id"],
            action="exchange.solution_reviewed",
            resource_type="organization_response",
            resource_id=rid,
            request_id=req_id,
            metadata={"decision": payload.decision, "visibility": visibility},
        )

    return {
        "data": {
            "id": str(rid),
            "review_status": new_status,
            "visibility": visibility,
        }
    }


@router.post("/solutions/{solution_id}/review")
def review_solution(
    solution_id: str,
    payload: SolutionReviewDecision,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """V SURAKSHA human verification of a submitted solution (never auto-publishes)."""
    _require_reviewer(actor, "solution.moderate")
    sid = _parse_uuid(solution_id, "Solution")

    with service_context() as conn:
        cur = conn.cursor()
        sol = fetch_one(
            cur,
            "select * from network.scam_solutions where id = %s for update",
            (sid,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )
        _check_solution_conflict(actor, sol)

        if sol["verification_status"] not in ("pending_review", "changes_requested"):
            raise AppError(
                code=ErrorCodes.INVALID_STATE_TRANSITION,
                message=f"Solution cannot be reviewed from '{sol['verification_status']}'.",
                status_code=409,
            )

        status_map = {
            "verify": "verified",
            "request_changes": "changes_requested",
            "reject": "rejected",
        }
        new_status = status_map[payload.decision]
        pub_title = payload.sanitized_public_title.strip() if payload.sanitized_public_title else sol["title"]
        pub_summary = payload.sanitized_public_summary.strip() if payload.sanitized_public_summary else sol["summary"]

        cur.execute(
            """
            update network.scam_solutions
            set verification_status = %s,
                verified_by = %s,
                verified_at = now(),
                verification_notes = %s,
                sanitized_public_title = case when %s = 'verified' then %s else sanitized_public_title end,
                sanitized_public_summary = case when %s = 'verified' then %s else sanitized_public_summary end
            where id = %s
            """,
            (
                new_status, actor.user_id, payload.verification_notes,
                new_status, pub_title, new_status, pub_summary, sid,
            ),
        )

        if new_status == "verified" and sol.get("exchange_case_id"):
            ex_case = fetch_one(
                cur,
                "select workflow_stage, report_id from network.exchange_cases where id = %s",
                (sol["exchange_case_id"],),
            )
            if ex_case and ex_case["workflow_stage"] == "solution_submitted":
                advance_exchange_stage(
                    cur,
                    exchange_case_id=sol["exchange_case_id"],
                    target_stage="verified",
                    actor_user_id=actor.user_id,
                    organization_id=sol.get("organization_id"),
                    request_id=response_id,
                    event_type="exchange.solution_verified",
                    summary=f"V SURAKSHA reviewer verified solution {sol['solution_ref']}.",
                    metadata={"solution_id": str(sid)},
                )
            elif ex_case:
                record_timeline_event(
                    cur,
                    exchange_case_id=sol["exchange_case_id"],
                    report_id=ex_case["report_id"],
                    from_stage=ex_case["workflow_stage"],
                    to_stage=ex_case["workflow_stage"],
                    event_type="exchange.solution_verified",
                    actor_user_id=actor.user_id,
                    organization_id=sol.get("organization_id"),
                    summary=f"V SURAKSHA reviewer verified additional solution {sol['solution_ref']}.",
                    metadata={"solution_id": str(sid)},
                )

        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=sol.get("organization_id"),
            action="exchange.solution_reviewed",
            resource_type="scam_solution",
            resource_id=sid,
            request_id=response_id,
            metadata={"decision": payload.decision, "verification_status": new_status},
        )
        if sol.get("submitted_by"):
            create_notification(
                cur,
                recipient_user_id=sol["submitted_by"],
                organization_id=sol.get("organization_id"),
                notification_type="solution_reviewed",
                title=f"Solution {sol['solution_ref']} review update: {new_status}",
                body=payload.verification_notes or f"Your solution status is now '{new_status}'.",
                resource_type="scam_solution",
                resource_id=sid,
            )

    return {
        "data": {
            "id": str(sid),
            "solution_ref": sol["solution_ref"],
            "verification_status": new_status,
            "publication_status": sol["publication_status"],
        }
    }


@router.post("/solutions/{solution_id}/publish")
def publish_solution(
    solution_id: str,
    payload: SolutionPublishDecision,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Separate human publication decision for verified solutions."""
    _require_reviewer(actor, "solution.publish")
    sid = _parse_uuid(solution_id, "Solution")

    with service_context() as conn:
        cur = conn.cursor()
        sol = fetch_one(
            cur,
            "select * from network.scam_solutions where id = %s for update",
            (sid,),
        )
        if sol is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Solution not found.",
                status_code=404,
            )
        _check_solution_conflict(actor, sol)

        if sol["verification_status"] != "verified":
            raise AppError(
                code=ErrorCodes.INVALID_STATE_TRANSITION,
                message="Only verified solutions can be published.",
                status_code=409,
            )
        if not payload.approve:
            return {"data": {"id": str(sid), "published": False}}
        if sol["publication_status"] == "published":
            raise AppError(
                code=ErrorCodes.INVALID_STATE_TRANSITION,
                message="Solution is already published.",
                status_code=409,
            )

        cur.execute(
            """
            update network.scam_solutions
            set publication_status = 'published',
                published_by = %s,
                published_at = now()
            where id = %s
            returning published_at
            """,
            (actor.user_id, sid),
        )
        published_at = cur.fetchone()[0]

        cur.execute(
            """
            update network.solution_revisions
            set review_status = 'approved',
                reviewed_by = %s,
                reviewed_at = now(),
                published_at = now(),
                review_notes = %s
            where solution_id = %s and version_number = 1
            """,
            (actor.user_id, payload.notes, sid),
        )

        if sol.get("exchange_case_id"):
            ex_case = fetch_one(
                cur,
                "select workflow_stage, report_id from network.exchange_cases where id = %s",
                (sol["exchange_case_id"],),
            )
            if ex_case and ex_case["workflow_stage"] == "verified":
                advance_exchange_stage(
                    cur,
                    exchange_case_id=sol["exchange_case_id"],
                    target_stage="published",
                    actor_user_id=actor.user_id,
                    organization_id=sol.get("organization_id"),
                    request_id=response_id,
                    event_type="exchange.solution_published",
                    summary=f"Sanitized solution {sol['solution_ref']} published to the Scam Solution Exchange.",
                    metadata={"solution_id": str(sid)},
                )
            elif ex_case:
                record_timeline_event(
                    cur,
                    exchange_case_id=sol["exchange_case_id"],
                    report_id=ex_case["report_id"],
                    from_stage=ex_case["workflow_stage"],
                    to_stage=ex_case["workflow_stage"],
                    event_type="exchange.solution_published",
                    actor_user_id=actor.user_id,
                    organization_id=sol.get("organization_id"),
                    summary=f"Additional solution {sol['solution_ref']} published.",
                    metadata={"solution_id": str(sid)},
                )
            rep = fetch_one(
                cur,
                "select reporter_user_id from network.reports where id = %s",
                (ex_case["report_id"],),
            ) if ex_case else None
            if rep and rep["reporter_user_id"]:
                create_notification(
                    cur,
                    recipient_user_id=rep["reporter_user_id"],
                    organization_id=sol.get("organization_id"),
                    notification_type="solution_published",
                    title=f"Solution {sol['solution_ref']} published for your report",
                    body="A verified, victim-safe solution is now live on the Scam Solution Exchange.",
                    resource_type="scam_solution",
                    resource_id=sid,
                )

        if sol.get("submitted_by"):
            create_notification(
                cur,
                recipient_user_id=sol["submitted_by"],
                organization_id=sol.get("organization_id"),
                notification_type="solution_published",
                title=f"Your solution {sol['solution_ref']} is now published",
                body="V SURAKSHA approved public publication of your verified solution.",
                resource_type="scam_solution",
                resource_id=sid,
            )

        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=sol.get("organization_id"),
            action="exchange.solution_published",
            resource_type="scam_solution",
            resource_id=sid,
            request_id=response_id,
            metadata={"solution_ref": sol["solution_ref"]},
        )
        write_outbox(
            cur,
            event_type="exchange.solution_published",
            aggregate_type="scam_solution",
            aggregate_id=sid,
            payload={"solution_id": str(sid), "solution_ref": sol["solution_ref"]},
        )

    return {
        "data": {
            "id": str(sid),
            "solution_ref": sol["solution_ref"],
            "publication_status": "published",
            "published": True,
            "published_at": published_at.isoformat(),
        }
    }


@router.post("/revisions/{revision_id}/review")
def review_solution_revision(
    revision_id: str,
    payload: RevisionReviewDecision,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Approve or reject a submitted update or post-publication correction."""
    _require_reviewer(actor, "solution.publish")
    rev_uuid = _parse_uuid(revision_id, "Revision")

    with service_context() as conn:
        cur = conn.cursor()
        rev = fetch_one(
            cur,
            "select * from network.solution_revisions where id = %s for update",
            (rev_uuid,),
        )
        if rev is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Revision not found.",
                status_code=404,
            )
        if rev["review_status"] != "pending_review":
            raise AppError(
                code=ErrorCodes.INVALID_STATE_TRANSITION,
                message="Revision has already been reviewed.",
                status_code=409,
            )

        sol = fetch_one(
            cur,
            "select * from network.scam_solutions where id = %s for update",
            (rev["solution_id"],),
        )
        if rev["submitted_by"] == actor.user_id or (
            sol.get("organization_id")
            and actor.membership(sol["organization_id"])
            and actor.membership(sol["organization_id"]).membership_status == "active"
        ):
            raise AppError(
                code=ErrorCodes.PERMISSION_DENIED,
                message="Conflict of interest: cannot approve your own revision.",
                status_code=403,
            )

        if payload.decision == "approve":
            cur.execute(
                """
                update network.solution_revisions
                set review_status = 'approved',
                    reviewed_by = %s,
                    reviewed_at = now(),
                    published_at = now(),
                    review_notes = %s
                where id = %s
                """,
                (actor.user_id, payload.review_notes, rev_uuid),
            )
            cur.execute(
                """
                update network.scam_solutions
                set title = %s,
                    summary = %s,
                    sanitized_public_title = %s,
                    sanitized_public_summary = %s,
                    recovery_steps = %s,
                    prevention_steps = %s,
                    corrective_actions = %s,
                    current_version = %s
                where id = %s
                """,
                (
                    rev["title"],
                    rev["summary"],
                    rev["title"],
                    rev["summary"],
                    json.dumps(rev["recovery_steps"] or []),
                    json.dumps(rev["prevention_steps"] or []),
                    json.dumps(rev["corrective_actions"] or []),
                    rev["version_number"],
                    sol["id"],
                ),
            )
            if sol.get("exchange_case_id") and sol.get("report_id"):
                cur_stage = fetch_one(
                    cur, "select workflow_stage from network.exchange_cases where id = %s",
                    (sol["exchange_case_id"],),
                )["workflow_stage"]
                record_timeline_event(
                    cur,
                    exchange_case_id=sol["exchange_case_id"],
                    report_id=sol["report_id"],
                    from_stage=cur_stage,
                    to_stage=cur_stage,
                    event_type="exchange.correction_approved",
                    actor_user_id=actor.user_id,
                    organization_id=sol.get("organization_id"),
                    summary=f"Approved {rev['revision_type']} v{rev['version_number']} for {sol['solution_ref']}.",
                    metadata={"revision_id": str(rev_uuid)},
                )
            if rev["submitted_by"]:
                create_notification(
                    cur,
                    recipient_user_id=rev["submitted_by"],
                    notification_type="solution_corrected",
                    title=f"Correction v{rev['version_number']} approved for {sol['solution_ref']}",
                    body=f"Your {rev['revision_type']} is now live on the Scam Solution Exchange.",
                    resource_type="scam_solution",
                    resource_id=sol["id"],
                )
            new_status = "approved"
        else:
            cur.execute(
                """
                update network.solution_revisions
                set review_status = 'rejected',
                    reviewed_by = %s,
                    reviewed_at = now(),
                    review_notes = %s
                where id = %s
                """,
                (actor.user_id, payload.review_notes, rev_uuid),
            )
            new_status = "rejected"

        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            organization_id=sol.get("organization_id"),
            action="exchange.correction_reviewed",
            resource_type="solution_revision",
            resource_id=rev_uuid,
            request_id=response_id,
            metadata={"decision": payload.decision, "version_number": rev["version_number"]},
        )

    return {
        "data": {
            "revision_id": str(rev_uuid),
            "solution_id": str(sol["id"]),
            "version_number": rev["version_number"],
            "review_status": new_status,
        }
    }


@router.post("/comments/{comment_id}/moderate")
def moderate_solution_comment(
    comment_id: str,
    payload: CommentModerationDecision,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Approve or reject a flagged/pending community discussion comment."""
    _require_reviewer(actor, "solution.moderate")
    cid = _parse_uuid(comment_id, "Comment")
    new_status = "approved" if payload.decision == "approve" else "rejected"

    with service_context() as conn:
        cur = conn.cursor()
        comment = fetch_one(
            cur, "select id, solution_id, author_id from network.solution_comments where id = %s", (cid,)
        )
        if comment is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Comment not found.",
                status_code=404,
            )
        cur.execute(
            """
            update network.solution_comments
            set moderation_status = %s, moderated_by = %s, moderated_at = now()
            where id = %s
            """,
            (new_status, actor.user_id, cid),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="exchange.comment_moderated",
            resource_type="solution_comment",
            resource_id=cid,
            request_id=response_id,
            metadata={"moderation_status": new_status},
        )
    return {"data": {"id": str(cid), "moderation_status": new_status}}


@router.post("/cases/{case_id}/resolve")
def resolve_exchange_case(
    case_id: str,
    payload: CaseResolvePayload,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Resolve a published scam case and sync underlying report status to resolved."""
    _require_reviewer(actor, "solution.moderate")
    cid = _parse_uuid(case_id, "Exchange case")

    with service_context() as conn:
        cur = conn.cursor()
        ex_case = fetch_one(
            cur,
            "select id, report_id, workflow_stage, assigned_organization_id"
            " from network.exchange_cases where id = %s for update",
            (cid,),
        )
        if ex_case is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Exchange case not found.",
                status_code=404,
            )

        updated = advance_exchange_stage(
            cur,
            exchange_case_id=cid,
            target_stage="resolved",
            actor_user_id=actor.user_id,
            organization_id=ex_case["assigned_organization_id"],
            request_id=response_id,
            event_type="exchange.case_resolved",
            summary=payload.resolution_summary.strip()[:500],
        )
        cur.execute(
            "update network.exchange_cases set resolution_summary = %s where id = %s",
            (payload.resolution_summary.strip(), cid),
        )
        cur.execute(
            """
            update network.exchange_case_assignments
            set assignment_status = 'completed'
            where exchange_case_id = %s and assignment_status in ('assigned', 'investigating', 'responded')
            """,
            (cid,),
        )
        # Keep underlying network.reports status aligned cleanly
        cur.execute(
            """
            update network.reports
            set submission_status = 'resolved'
            where id = %s and submission_status in ('under_review', 'verified')
            """,
            (ex_case["report_id"],),
        )

        rep = fetch_one(
            cur, "select reporter_user_id from network.reports where id = %s", (ex_case["report_id"],)
        )
        if rep and rep["reporter_user_id"]:
            create_notification(
                cur,
                recipient_user_id=rep["reporter_user_id"],
                organization_id=ex_case["assigned_organization_id"],
                notification_type="case_resolved",
                title="Your reported scam case has been resolved",
                body=payload.resolution_summary.strip(),
                resource_type="network_report",
                resource_id=ex_case["report_id"],
            )

    return {
        "data": {
            "case_id": str(updated["id"]),
            "report_id": str(updated["report_id"]),
            "workflow_stage": updated["workflow_stage"],
            "resolution_summary": payload.resolution_summary.strip(),
        }
    }
