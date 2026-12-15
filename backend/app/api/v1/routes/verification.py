"""Verification & Coordinated Vulnerability Disclosure routes."""

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_WRITE, Actor, require
from app.services.audit import write_audit, write_outbox
from app.services.storage import create_signed_upload_url

router = APIRouter(tags=["verification", "disclosures"])


def _is_uuid(val: str | None) -> bool:
    if not val:
        return False
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, TypeError):
        return False


def _require_moderator(actor: Actor) -> None:
    require(actor, "report.moderate")
    if not actor.has_role("moderator", "security_analyst", "platform_admin"):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Reviewer role required.", status_code=403)


# ---------------------------------------------------------------------------
# Appeals
# ---------------------------------------------------------------------------


class AppealCreate(BaseModel):
    review_case_id: str | None = None
    report_id: str | None = None
    reason: str = Field(min_length=10, max_length=4000)


class AppealDecision(BaseModel):
    decision: str = Field(pattern="^(upheld|overturned|more_information_required|closed)$")
    notes: str | None = Field(default=None, max_length=4000)


@router.post("/verification/appeals", status_code=201)
def submit_appeal(
    payload: AppealCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    case_id = payload.review_case_id
    with service_context() as conn:
        cur = conn.cursor()
        if case_id:
            if not _is_uuid(case_id):
                raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid review_case_id.", status_code=422)
            case = fetch_one(
                cur,
                """
                select rc.id, rc.report_id, r.reporter_user_id
                from verification.review_cases rc
                join network.reports r on r.id = rc.report_id
                where rc.id = %s
                """,
                (case_id,),
            )
        elif payload.report_id and _is_uuid(payload.report_id):
            case = fetch_one(
                cur,
                """
                select rc.id, rc.report_id, r.reporter_user_id
                from verification.review_cases rc
                join network.reports r on r.id = rc.report_id
                where rc.report_id = %s
                order by rc.created_at desc
                limit 1
                """,
                (payload.report_id,),
            )
            if case is None:
                rep = fetch_one(cur, "select id, reporter_user_id from network.reports where id = %s", (payload.report_id,))
                if rep is None:
                    raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)
                if rep["reporter_user_id"] != actor.user_id and not actor.has_role("platform_admin"):
                    raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Only report owner can appeal.", status_code=403)
                cur.execute(
                    "insert into verification.review_cases (report_id, status) values (%s, 'pending') returning id",
                    (payload.report_id,),
                )
                case = {"id": cur.fetchone()[0], "report_id": rep["id"], "reporter_user_id": rep["reporter_user_id"]}
        else:
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Provide review_case_id or report_id.", status_code=422)

        if case is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Review case not found.", status_code=404)
        if case["reporter_user_id"] != actor.user_id and not actor.has_role("moderator", "security_analyst", "platform_admin"):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Only the reporter can appeal this case.", status_code=403)

        cur.execute(
            """
            insert into verification.appeals (review_case_id, submitted_by, reason, status)
            values (%s, %s, %s, 'submitted')
            returning id, review_case_id, status, created_at
            """,
            (case["id"], actor.user_id, payload.reason.strip()),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="appeal.submitted",
            resource_type="appeal",
            resource_id=row[0],
            request_id=response_id,
            metadata={"review_case_id": str(row[1])},
        )
    return {
        "data": {
            "id": str(row[0]),
            "review_case_id": str(row[1]),
            "status": row[2],
            "created_at": row[3].isoformat(),
        }
    }


@router.get("/verification/appeals")
def list_appeals(actor: Actor = Depends(get_actor)):
    is_mod = actor.has_role("moderator", "security_analyst", "platform_admin") and actor.has_perm("report.moderate")
    with service_context() as conn:
        if is_mod:
            rows = fetch_all(
                conn,
                """
                select a.id, a.review_case_id, a.submitted_by, a.reason, a.status,
                       a.assigned_reviewer_id, a.created_at, a.resolved_at,
                       rc.report_id, r.title as report_title
                from verification.appeals a
                join verification.review_cases rc on rc.id = a.review_case_id
                join network.reports r on r.id = rc.report_id
                order by a.created_at desc
                limit 100
                """,
            )
        else:
            rows = fetch_all(
                conn,
                """
                select a.id, a.review_case_id, a.submitted_by, a.reason, a.status,
                       a.assigned_reviewer_id, a.created_at, a.resolved_at,
                       rc.report_id, r.title as report_title
                from verification.appeals a
                join verification.review_cases rc on rc.id = a.review_case_id
                join network.reports r on r.id = rc.report_id
                where a.submitted_by = %s
                order by a.created_at desc
                limit 100
                """,
                (actor.user_id,),
            )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "review_case_id": str(r["review_case_id"]),
                "report_id": str(r["report_id"]),
                "report_title": r["report_title"],
                "submitted_by": str(r["submitted_by"]),
                "reason": r["reason"],
                "status": r["status"],
                "assigned_reviewer_id": str(r["assigned_reviewer_id"]) if r["assigned_reviewer_id"] else None,
                "created_at": r["created_at"].isoformat(),
                "resolved_at": r["resolved_at"].isoformat() if r["resolved_at"] else None,
            }
            for r in rows
        ]
    }


@router.post("/verification/appeals/{appeal_id}/decide")
def decide_appeal(
    appeal_id: str,
    payload: AppealDecision,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_moderator(actor)
    if not _is_uuid(appeal_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Appeal not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        app = fetch_one(
            cur,
            """
            select a.id, a.review_case_id, a.submitted_by, rc.report_id
            from verification.appeals a
            join verification.review_cases rc on rc.id = a.review_case_id
            where a.id = %s
            for update
            """,
            (appeal_id,),
        )
        if app is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Appeal not found.", status_code=404)
        if app["submitted_by"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Conflict of interest.", status_code=403)
        resolved = payload.decision in ("upheld", "overturned", "closed")
        cur.execute(
            """
            update verification.appeals
            set status = %s,
                assigned_reviewer_id = %s,
                resolved_at = case when %s then now() else resolved_at end
            where id = %s
            returning id, status, resolved_at
            """,
            (payload.decision, actor.user_id, resolved, appeal_id),
        )
        row = cur.fetchone()
        if payload.decision == "overturned":
            cur.execute(
                "update network.reports set submission_status = 'under_review' where id = %s",
                (app["report_id"],),
            )
            cur.execute(
                "update verification.review_cases set status = 'in_review' where id = %s",
                (app["review_case_id"],),
            )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="appeal.decided",
            resource_type="appeal",
            resource_id=row[0],
            request_id=response_id,
            metadata={"decision": payload.decision, "notes": payload.notes},
        )
    return {
        "data": {
            "id": str(row[0]),
            "status": row[1],
            "resolved_at": row[2].isoformat() if row[2] else None,
        }
    }


# ---------------------------------------------------------------------------
# Trusted Sources & Authority Referrals
# ---------------------------------------------------------------------------


class TrustedSourceCreate(BaseModel):
    source_name: str = Field(min_length=2, max_length=200)
    source_type: str = Field(pattern="^(official|partner|community|researcher)$")
    source_url: str = Field(pattern="^https?://.+")


class TrustedSourceUpdate(BaseModel):
    verification_status: str = Field(pattern="^(pending|approved|rejected|retired)$")


@router.get("/verification/sources")
def list_trusted_sources(actor: Actor = Depends(get_actor)):
    is_mod = actor.has_role("moderator", "security_analyst", "platform_admin")
    with service_context() as conn:
        if is_mod:
            rows = fetch_all(conn, "select * from verification.trusted_sources order by created_at desc")
        else:
            rows = fetch_all(
                conn,
                "select * from verification.trusted_sources where verification_status = 'approved' order by created_at desc",
            )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "source_name": r["source_name"],
                "source_type": r["source_type"],
                "source_url": r["source_url"],
                "verification_status": r["verification_status"],
                "approved_at": r["approved_at"].isoformat() if r["approved_at"] else None,
            }
            for r in rows
        ]
    }


@router.post("/verification/sources", status_code=201)
def create_trusted_source(
    payload: TrustedSourceCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_moderator(actor)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into verification.trusted_sources
                (source_name, source_type, source_url, verification_status)
            values (%s, %s, %s, 'pending')
            returning id, source_name, source_type, source_url, verification_status, created_at
            """,
            (payload.source_name.strip(), payload.source_type, payload.source_url.strip()),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="trusted_source.updated",
            resource_type="trusted_source",
            resource_id=row[0],
            request_id=response_id,
            metadata={"status": "pending", "source_name": row[1]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "source_name": row[1],
            "source_type": row[2],
            "source_url": row[3],
            "verification_status": row[4],
            "created_at": row[5].isoformat(),
        }
    }


@router.patch("/verification/sources/{source_id}")
def update_trusted_source(
    source_id: str,
    payload: TrustedSourceUpdate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_moderator(actor)
    if not _is_uuid(source_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Source not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            update verification.trusted_sources
            set verification_status = %s,
                approved_by = case when %s = 'approved' then %s else approved_by end,
                approved_at = case when %s = 'approved' then now() else approved_at end,
                updated_at = now()
            where id = %s
            returning id, source_name, verification_status, approved_at
            """,
            (payload.verification_status, payload.verification_status, actor.user_id, payload.verification_status, source_id),
        )
        row = cur.fetchone()
        if row is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Trusted source not found.", status_code=404)
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="trusted_source.updated",
            resource_type="trusted_source",
            resource_id=row[0],
            request_id=response_id,
            metadata={"verification_status": row[2]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "source_name": row[1],
            "verification_status": row[2],
            "approved_at": row[3].isoformat() if row[3] else None,
        }
    }


class ReferralCreate(BaseModel):
    report_id: str
    referral_type: str = Field(pattern="^(cybercrime_portal|bank_fraud_team|sector_cert|other)$")
    destination_reference: str = Field(min_length=2, max_length=200)


class ReferralUpdate(BaseModel):
    referral_status: str = Field(pattern="^(proposed|approved|submitted|acknowledged|closed)$")


@router.get("/verification/referrals")
def list_referrals(actor: Actor = Depends(get_actor)):
    _require_moderator(actor)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select ar.*, r.title as report_title
            from verification.authority_referrals ar
            join network.reports r on r.id = ar.report_id
            order by ar.created_at desc
            limit 100
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "report_id": str(r["report_id"]),
                "report_title": r["report_title"],
                "referral_type": r["referral_type"],
                "destination_reference": r["destination_reference"],
                "referral_status": r["referral_status"],
                "approved_by": str(r["approved_by"]) if r["approved_by"] else None,
                "submitted_at": r["submitted_at"].isoformat() if r["submitted_at"] else None,
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/verification/referrals", status_code=201)
def create_referral(
    payload: ReferralCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_moderator(actor)
    if not _is_uuid(payload.report_id):
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid report_id.", status_code=422)
    with service_context() as conn:
        cur = conn.cursor()
        rep = fetch_one(cur, "select id from network.reports where id = %s", (payload.report_id,))
        if rep is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)
        cur.execute(
            """
            insert into verification.authority_referrals
                (report_id, referral_type, destination_reference, approved_by, referral_status)
            values (%s, %s, %s, %s, 'approved')
            returning id, report_id, referral_type, destination_reference, referral_status, created_at
            """,
            (payload.report_id, payload.referral_type, payload.destination_reference.strip(), actor.user_id),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="referral.created",
            resource_type="authority_referral",
            resource_id=row[0],
            request_id=response_id,
            metadata={"report_id": str(row[1]), "referral_type": row[2]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "report_id": str(row[1]),
            "referral_type": row[2],
            "destination_reference": row[3],
            "referral_status": row[4],
            "created_at": row[5].isoformat(),
        }
    }


@router.patch("/verification/referrals/{referral_id}")
def update_referral(
    referral_id: str,
    payload: ReferralUpdate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_moderator(actor)
    if not _is_uuid(referral_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Referral not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            update verification.authority_referrals
            set referral_status = %s,
                submitted_at = case when %s = 'submitted' and submitted_at is null then now() else submitted_at end
            where id = %s
            returning id, referral_status, submitted_at
            """,
            (payload.referral_status, payload.referral_status, referral_id),
        )
        row = cur.fetchone()
        if row is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Referral not found.", status_code=404)
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="referral.updated",
            resource_type="authority_referral",
            resource_id=row[0],
            request_id=response_id,
            metadata={"referral_status": row[1]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "referral_status": row[1],
            "submitted_at": row[2].isoformat() if row[2] else None,
        }
    }


# ---------------------------------------------------------------------------
# Coordinated Vulnerability Disclosure (private by default)
# ---------------------------------------------------------------------------


class DisclosureAssetIn(BaseModel):
    asset_identifier: str = Field(min_length=2, max_length=200)
    asset_type: str = Field(pattern="^(web_application|api|mobile_app|infrastructure|other)$")
    authorization_scope: str | None = Field(default=None, max_length=500)


class DisclosureCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=20, max_length=40000)
    severity: str = Field(pattern="^(informational|low|medium|high|critical)$")
    affected_organization_id: str | None = None
    assets: list[DisclosureAssetIn] = Field(default_factory=list)


class DisclosureEvidenceIntent(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    media_type: str = Field(min_length=3, max_length=120)
    byte_size: int = Field(gt=0, le=25 * 1024 * 1024)
    file_hash: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")


class DisclosureTriageIn(BaseModel):
    decision: str = Field(pattern="^(accepted|rejected|needs_information)$")
    severity_assessment: str = Field(pattern="^(informational|low|medium|high|critical)$")
    notes: str = Field(default="", max_length=4000)


class DisclosureAssignIn(BaseModel):
    assigned_to: str


class DisclosureRemediationIn(BaseModel):
    status: str = Field(pattern="^(notified|in_progress|fixed|wont_fix|deferred)$")
    remediation_summary: str = Field(min_length=5, max_length=4000)


class DisclosureRetestIn(BaseModel):
    result: str = Field(pattern="^(pass|fail|inconclusive)$")
    notes: str = Field(default="", max_length=4000)


class DisclosurePublicationIn(BaseModel):
    approval_status: str = Field(pattern="^(approved|rejected)$")
    publication_scope: str = Field(min_length=3, max_length=2000)


def _can_read_disclosure(actor: Actor, row: dict) -> bool:
    if row["researcher_id"] == actor.user_id:
        return True
    if actor.has_perm("disclosure.manage") or actor.has_role("platform_admin", "security_analyst"):
        return True
    if row["affected_organization_id"] and actor.has_org_role(row["affected_organization_id"], ORG_ROLES_WRITE):
        return True
    return False


@router.post("/disclosures", status_code=201)
def submit_disclosure(
    payload: DisclosureCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    org_uuid = None
    if payload.affected_organization_id:
        if not _is_uuid(payload.affected_organization_id):
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid affected_organization_id.", status_code=422)
        org_uuid = uuid.UUID(payload.affected_organization_id)

    with service_context() as conn:
        cur = conn.cursor()
        if org_uuid:
            org = fetch_one(cur, "select id from enterprise.organizations where id = %s", (org_uuid,))
            if org is None:
                raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Affected organization not found.", status_code=404)
        cur.execute(
            """
            insert into disclosure.disclosure_reports
                (researcher_id, affected_organization_id, title, description, severity, status)
            values (%s, %s, %s, %s, %s, 'submitted')
            returning id, status, submitted_at
            """,
            (actor.user_id, org_uuid, payload.title.strip(), payload.description.strip(), payload.severity),
        )
        row = cur.fetchone()
        disc_id = row[0]
        for a in payload.assets:
            cur.execute(
                """
                insert into disclosure.disclosure_assets
                    (disclosure_report_id, asset_identifier, asset_type, authorization_scope)
                values (%s, %s, %s, %s)
                """,
                (
                    disc_id,
                    a.asset_identifier.strip(),
                    a.asset_type,
                    (a.authorization_scope or "responsible_disclosure_authorized").strip(),
                ),
            )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="disclosure.submitted",
            organization_id=org_uuid,
            resource_type="disclosure_report",
            resource_id=disc_id,
            request_id=response_id,
            metadata={"severity": payload.severity},
        )
        write_outbox(
            cur,
            event_type="disclosure.submitted",
            aggregate_type="disclosure_report",
            aggregate_id=disc_id,
            payload={"severity": payload.severity},
        )
    return {
        "data": {
            "id": str(disc_id),
            "title": payload.title.strip(),
            "severity": payload.severity,
            "status": row[1],
            "submitted_at": row[2].isoformat(),
        }
    }


@router.get("/disclosures")
def list_disclosures(
    status: str | None = Query(default=None),
    actor: Actor = Depends(get_actor),
):
    is_manager = actor.has_perm("disclosure.manage") or actor.has_role("platform_admin", "security_analyst")
    org_ids = [m.organization_id for m in actor.memberships]
    with service_context() as conn:
        if is_manager:
            rows = fetch_all(
                conn,
                """
                select d.*, o.display_name as organization_name
                from disclosure.disclosure_reports d
                left join enterprise.organizations o on o.id = d.affected_organization_id
                where (%s is null or d.status = %s)
                order by d.created_at desc
                limit 100
                """,
                (status, status),
            )
        else:
            rows = fetch_all(
                conn,
                """
                select d.*, o.display_name as organization_name
                from disclosure.disclosure_reports d
                left join enterprise.organizations o on o.id = d.affected_organization_id
                where (d.researcher_id = %s or (%s::uuid[] is not null and d.affected_organization_id = any(%s::uuid[])))
                  and (%s is null or d.status = %s)
                order by d.created_at desc
                limit 100
                """,
                (actor.user_id, org_ids or None, org_ids or None, status, status),
            )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "researcher_id": str(r["researcher_id"]),
                "affected_organization_id": str(r["affected_organization_id"]) if r["affected_organization_id"] else None,
                "organization_name": r["organization_name"],
                "title": r["title"],
                "severity": r["severity"],
                "status": r["status"],
                "submitted_at": r["submitted_at"].isoformat(),
                "updated_at": r["updated_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/disclosures/{disclosure_id}")
def get_disclosure(disclosure_id: str, actor: Actor = Depends(get_actor)):
    if not _is_uuid(disclosure_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
    with service_context() as conn:
        row = fetch_one(
            conn,
            """
            select d.*, o.display_name as organization_name
            from disclosure.disclosure_reports d
            left join enterprise.organizations o on o.id = d.affected_organization_id
            where d.id = %s
            """,
            (disclosure_id,),
        )
        if row is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        if not _can_read_disclosure(actor, row):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized to view this disclosure.", status_code=403)
        assets = fetch_all(conn, "select * from disclosure.disclosure_assets where disclosure_report_id = %s", (disclosure_id,))
        triage = fetch_all(
            conn,
            "select * from disclosure.disclosure_triage_events where disclosure_report_id = %s order by created_at asc",
            (disclosure_id,),
        )
        remediation = fetch_all(
            conn,
            "select * from disclosure.disclosure_remediation_events where disclosure_report_id = %s order by created_at asc",
            (disclosure_id,),
        )
        retests = fetch_all(
            conn,
            "select * from disclosure.disclosure_retests where disclosure_report_id = %s order by tested_at asc",
            (disclosure_id,),
        )
        pub_approvals = fetch_all(
            conn,
            "select * from disclosure.disclosure_publication_approvals where disclosure_report_id = %s order by approved_at asc",
            (disclosure_id,),
        )
    return {
        "data": {
            "id": str(row["id"]),
            "researcher_id": str(row["researcher_id"]),
            "affected_organization_id": str(row["affected_organization_id"]) if row["affected_organization_id"] else None,
            "organization_name": row["organization_name"],
            "title": row["title"],
            "description": row["description"],
            "severity": row["severity"],
            "status": row["status"],
            "submitted_at": row["submitted_at"].isoformat(),
            "assets": [
                {
                    "id": str(a["id"]),
                    "asset_identifier": a["asset_identifier"],
                    "asset_type": a["asset_type"],
                    "authorization_scope": a["authorization_scope"],
                }
                for a in assets
            ],
            "triage_events": [
                {
                    "id": str(t["id"]),
                    "decision": t["decision"],
                    "severity_assessment": t["severity_assessment"],
                    "notes": t["notes"],
                    "created_at": t["created_at"].isoformat(),
                }
                for t in triage
            ],
            "remediation_events": [
                {
                    "id": str(m["id"]),
                    "status": m["status"],
                    "remediation_summary": m["remediation_summary"],
                    "completed_at": m["completed_at"].isoformat() if m["completed_at"] else None,
                    "created_at": m["created_at"].isoformat(),
                }
                for m in remediation
            ],
            "retests": [
                {
                    "id": str(rt["id"]),
                    "result": rt["result"],
                    "notes": rt["notes"],
                    "tested_at": rt["tested_at"].isoformat(),
                }
                for rt in retests
            ],
            "publication_approvals": [
                {
                    "id": str(p["id"]),
                    "approval_status": p["approval_status"],
                    "publication_scope": p["publication_scope"],
                    "approved_at": p["approved_at"].isoformat(),
                }
                for p in pub_approvals
            ],
        }
    }


@router.post("/disclosures/{disclosure_id}/evidence-intents", status_code=201)
def create_disclosure_evidence_intent(
    disclosure_id: str,
    payload: DisclosureEvidenceIntent,
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(disclosure_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
    ev_id = uuid.uuid4()
    obj_path = f"disclosures/{disclosure_id}/{ev_id}/evidence"
    with service_context() as conn:
        cur = conn.cursor()
        disc = fetch_one(cur, "select id, researcher_id from disclosure.disclosure_reports where id = %s", (disclosure_id,))
        if disc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        if disc["researcher_id"] != actor.user_id and not actor.has_perm("disclosure.manage"):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        cur.execute(
            """
            insert into disclosure.disclosure_evidence
                (id, disclosure_report_id, uploaded_by, bucket_name, object_path,
                 original_filename, media_type, byte_size, file_hash, scan_status)
            values (%s, %s, %s, 'disclosure-evidence', %s, %s, %s, %s, %s, 'pending')
            """,
            (
                ev_id,
                disclosure_id,
                actor.user_id,
                obj_path,
                payload.filename,
                payload.media_type,
                payload.byte_size,
                payload.file_hash,
            ),
        )
    signed_url = create_signed_upload_url("disclosure-evidence", obj_path)
    return {
        "data": {
            "evidence_id": str(ev_id),
            "bucket": "disclosure-evidence",
            "object_path": obj_path,
            "signed_upload_url": signed_url,
        }
    }


@router.post("/disclosures/{disclosure_id}/triage")
def triage_disclosure(
    disclosure_id: str,
    payload: DisclosureTriageIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not (actor.has_perm("disclosure.manage") or actor.has_role("security_analyst", "platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Disclosure triage permission required.", status_code=403)
    if not _is_uuid(disclosure_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        disc = fetch_one(cur, "select id, researcher_id from disclosure.disclosure_reports where id = %s for update", (disclosure_id,))
        if disc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        if disc["researcher_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Conflict of interest.", status_code=403)
        cur.execute(
            """
            insert into disclosure.disclosure_triage_events
                (disclosure_report_id, reviewer_id, decision, severity_assessment, notes)
            values (%s, %s, %s, %s, %s)
            returning id
            """,
            (disclosure_id, actor.user_id, payload.decision, payload.severity_assessment, payload.notes or None),
        )
        triage_id = cur.fetchone()[0]
        cur.execute(
            "update disclosure.disclosure_reports set status = %s, severity = %s, updated_at = now() where id = %s",
            (payload.decision, payload.severity_assessment, disclosure_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="disclosure.triaged",
            resource_type="disclosure_report",
            resource_id=uuid.UUID(disclosure_id),
            request_id=response_id,
            metadata={"decision": payload.decision, "severity": payload.severity_assessment, "triage_id": str(triage_id)},
        )
    return {"data": {"id": disclosure_id, "status": payload.decision, "severity": payload.severity_assessment}}


@router.post("/disclosures/{disclosure_id}/assign")
def assign_disclosure(
    disclosure_id: str,
    payload: DisclosureAssignIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not (actor.has_perm("disclosure.manage") or actor.has_role("security_analyst", "platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Disclosure manage permission required.", status_code=403)
    if not _is_uuid(disclosure_id) or not _is_uuid(payload.assigned_to):
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid identifier.", status_code=422)
    with service_context() as conn:
        cur = conn.cursor()
        disc = fetch_one(cur, "select id from disclosure.disclosure_reports where id = %s for update", (disclosure_id,))
        if disc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        cur.execute(
            """
            insert into disclosure.disclosure_assignments
                (disclosure_report_id, assigned_to, assigned_by, status)
            values (%s, %s, %s, 'active')
            returning id
            """,
            (disclosure_id, payload.assigned_to, actor.user_id),
        )
        cur.execute(
            "update disclosure.disclosure_reports set status = 'assigned', updated_at = now() where id = %s",
            (disclosure_id,),
        )
    return {"data": {"id": disclosure_id, "status": "assigned", "assigned_to": payload.assigned_to}}


@router.post("/disclosures/{disclosure_id}/remediate")
def remediate_disclosure(
    disclosure_id: str,
    payload: DisclosureRemediationIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(disclosure_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        disc = fetch_one(
            cur,
            "select id, affected_organization_id from disclosure.disclosure_reports where id = %s for update",
            (disclosure_id,),
        )
        if disc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        is_org_member = (
            disc["affected_organization_id"] is not None
            and actor.has_org_role(disc["affected_organization_id"], ORG_ROLES_WRITE)
        )
        if not (is_org_member or actor.has_perm("disclosure.manage") or actor.has_role("platform_admin")):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized to update remediation.", status_code=403)
        cur.execute(
            """
            insert into disclosure.disclosure_remediation_events
                (disclosure_report_id, organization_id, status, remediation_summary, completed_at)
            values (%s, %s, %s, %s, case when %s in ('fixed','wont_fix') then now() else null end)
            returning id
            """,
            (
                disclosure_id,
                disc["affected_organization_id"],
                payload.status,
                payload.remediation_summary.strip(),
                payload.status,
            ),
        )
        next_report_status = (
            "ready_for_retest"
            if payload.status == "fixed"
            else ("organization_notified" if payload.status == "notified" else "remediation_in_progress")
        )
        cur.execute(
            "update disclosure.disclosure_reports set status = %s, updated_at = now() where id = %s",
            (next_report_status, disclosure_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="disclosure.remediated",
            organization_id=disc["affected_organization_id"],
            resource_type="disclosure_report",
            resource_id=uuid.UUID(disclosure_id),
            request_id=response_id,
            metadata={"remediation_status": payload.status, "report_status": next_report_status},
        )
    return {"data": {"id": disclosure_id, "status": next_report_status, "remediation_status": payload.status}}


@router.post("/disclosures/{disclosure_id}/retest")
def retest_disclosure(
    disclosure_id: str,
    payload: DisclosureRetestIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not (actor.has_perm("disclosure.manage") or actor.has_role("security_analyst", "platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Disclosure manage permission required.", status_code=403)
    if not _is_uuid(disclosure_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        disc = fetch_one(cur, "select id, researcher_id from disclosure.disclosure_reports where id = %s for update", (disclosure_id,))
        if disc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        if disc["researcher_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Conflict of interest.", status_code=403)
        cur.execute(
            """
            insert into disclosure.disclosure_retests (disclosure_report_id, reviewer_id, result, notes, tested_at)
            values (%s, %s, %s, %s, now())
            returning id
            """,
            (disclosure_id, actor.user_id, payload.result, payload.notes or None),
        )
        next_status = "resolved" if payload.result == "pass" else "remediation_in_progress"
        cur.execute(
            "update disclosure.disclosure_reports set status = %s, updated_at = now() where id = %s",
            (next_status, disclosure_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="disclosure.retested",
            resource_type="disclosure_report",
            resource_id=uuid.UUID(disclosure_id),
            request_id=response_id,
            metadata={"result": payload.result, "status": next_status},
        )
    return {"data": {"id": disclosure_id, "retest_result": payload.result, "status": next_status}}


@router.post("/disclosures/{disclosure_id}/publication-approval")
def decide_disclosure_publication(
    disclosure_id: str,
    payload: DisclosurePublicationIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not (actor.has_perm("disclosure.manage") or actor.has_role("platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Disclosure publication approval required.", status_code=403)
    if not _is_uuid(disclosure_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        disc = fetch_one(cur, "select id, researcher_id from disclosure.disclosure_reports where id = %s for update", (disclosure_id,))
        if disc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Disclosure not found.", status_code=404)
        if disc["researcher_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Conflict of interest.", status_code=403)
        cur.execute(
            """
            insert into disclosure.disclosure_publication_approvals
                (disclosure_report_id, approved_by, publication_scope, approval_status)
            values (%s, %s, %s, %s)
            """,
            (disclosure_id, actor.user_id, payload.publication_scope.strip(), payload.approval_status),
        )
        next_status = "approved_for_publication" if payload.approval_status == "approved" else "remain_private"
        cur.execute(
            "update disclosure.disclosure_reports set status = %s, updated_at = now() where id = %s",
            (next_status, disclosure_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="disclosure.publication_decided",
            resource_type="disclosure_report",
            resource_id=uuid.UUID(disclosure_id),
            request_id=response_id,
            metadata={"approval_status": payload.approval_status},
        )
    return {"data": {"id": disclosure_id, "approval_status": payload.approval_status, "status": next_status}}
