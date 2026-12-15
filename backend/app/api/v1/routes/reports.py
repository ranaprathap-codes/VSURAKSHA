"""Reports and evidence routes (api-contract §9.2, DOC-14 §8.2/§10)."""

import json
import secrets
import uuid

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies import get_actor, get_request_id, json_body_digest, user_db
from app.api.v1.schemas import (
    CommentCreate,
    EvidenceComplete,
    EvidenceIntentCreate,
    ModerationDecisionCreate,
    ReportCreate,
    ReportUpdate,
)
from app.api.v1.state_machines import transition
from app.core.config import settings
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, require
from app.core.rate_limit import check_rate
from app.services.ai_pipeline import run_report_analysis
from app.services.audit import (
    idempotency_complete,
    idempotency_probe,
    idempotency_reserve,
    write_audit,
    write_outbox,
)
from app.services.exchange import (
    ensure_exchange_case,
    record_timeline_event,
    screen_sensitive_claims,
)

router = APIRouter(tags=["reports"])

ALLOWED_MEDIA_PREFIXES = ("image/", "application/pdf", "text/plain")

REPORT_SELECT_COLUMNS = (
    "id, reporter_user_id, category, title, description, channel, region_code,"
    " is_ongoing, consent_flags, submission_status, visibility, occurred_at,"
    " submitted_at, published_at, updated_at"
)


def _serialize_report(row: dict) -> dict:
    out = dict(row)
    out["id"] = str(out["id"])
    if out.get("reporter_user_id"):
        out["reporter_user_id"] = str(out["reporter_user_id"])
    for k in ("occurred_at", "submitted_at", "published_at", "updated_at"):
        if out.get(k) and hasattr(out[k], "isoformat"):
            out[k] = out[k].isoformat()
    return out


def _report_for_actor(cur, report_id, actor: Actor):
    row = fetch_one(
        cur,
        f"select {REPORT_SELECT_COLUMNS} from network.reports where id = %s",
        (report_id,),
    )
    if row is None:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Report not found.", status_code=404)
    is_owner = row["reporter_user_id"] == actor.user_id
    is_reviewer = actor.has_role("moderator", "security_analyst", "platform_admin")
    if not (is_owner or is_reviewer):
        # Conceal existence of private resources (api-contract §6.2).
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Report not found.", status_code=404)
    return row, is_owner


@router.post("/reports", status_code=201)
def create_report(
    payload: ReportCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    require(actor, "report.create")
    if not check_rate("report", str(actor.user_id), settings.rate_limit_report_per_minute):
        raise AppError(code=ErrorCodes.RATE_LIMIT_EXCEEDED,
                       message="Too many reports submitted. Try later.", status_code=429)

    idem_key = request.headers.get("idempotency-key")
    digest = json_body_digest(payload.model_dump(mode="json"))

    with user_db(request) as conn:
        cur = conn.cursor()
        if idem_key:
            if len(idem_key) < 8 or len(idem_key) > 120:
                raise AppError(code=ErrorCodes.VALIDATION_ERROR,
                               message="Idempotency-Key must be 8-120 characters.",
                               status_code=422)
            probe = idempotency_probe(
                cur, actor_id=actor.user_id, endpoint="POST /reports",
                idempotency_key=idem_key,
            )
            if probe is not None:
                if probe["request_digest"] != digest:
                    raise AppError(
                        code="IDEMPOTENCY_KEY_REUSED",
                        message="Idempotency key was already used with a different request.",
                        status_code=409,
                    )
                return {
                    "data": {
                        "id": probe["result_reference"],
                        "status": "submitted",
                        "replayed": True,
                    }
                }

        report_id = uuid.uuid4()
        cur.execute(
            f"""
            insert into network.reports
                (id, reporter_user_id, category, title, description, channel,
                 region_code, is_ongoing, consent_flags, occurred_at)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            returning {REPORT_SELECT_COLUMNS}
            """,
            (
                report_id, actor.user_id, payload.category, payload.title.strip(),
                payload.description.strip(), payload.channel, payload.region_code,
                payload.is_ongoing,
                json.dumps(payload.consent_flags),
                payload.occurred_at,
            ),
        )
        created_row = fetch_one(cur, f"select {REPORT_SELECT_COLUMNS} from network.reports where id = %s", (report_id,))

        write_audit(
            cur, actor_id=actor.user_id, actor_type="user", action="report.submitted",
            resource_type="report", resource_id=report_id, request_id=response_id,
        )
        write_outbox(
            cur, event_type="report.submitted", aggregate_type="report",
            aggregate_id=report_id,
            payload={"report_id": str(report_id), "category": payload.category},
        )
        if idem_key:
            # First writer wins; a concurrent identical retry resolves to this id.
            idempotency_reserve(
                cur, actor_id=actor.user_id, endpoint="POST /reports",
                idempotency_key=idem_key, request_digest=digest,
            )
            idempotency_complete(
                cur, actor_id=actor.user_id, endpoint="POST /reports",
                idempotency_key=idem_key, result_reference=str(report_id),
            )

    exchange_case_id = None
    proposed_solution_id = None
    ai_triage = None
    with service_context() as svc_conn:
        svc_cur = svc_conn.cursor()
        ex_case = ensure_exchange_case(
            svc_cur,
            report_id=report_id,
            category=payload.category,
            title=payload.title,
            description=payload.description,
            reporter_user_id=actor.user_id,
            request_id=response_id,
        )
        exchange_case_id = str(ex_case["id"])
        ai_triage = run_report_analysis(
            svc_cur,
            report_id=report_id,
            requested_by=actor.user_id,
            request_id=response_id,
            advance_status=False,
        )

        if payload.proposed_solution is not None:
            ps = payload.proposed_solution
            has_sensitive, claim_flags = screen_sensitive_claims(
                ps.title,
                ps.summary,
                *ps.recovery_steps,
                *ps.prevention_steps,
                user_flagged=ps.contains_sensitive_claims,
            )
            sol_id = uuid.uuid4()
            svc_cur.execute(
                """
                insert into network.scam_solutions
                    (id, exchange_case_id, report_id, category, source_type, solution_type,
                     submitted_by, submitter_role_label, title, summary,
                     recovery_steps, prevention_steps, contains_sensitive_claims,
                     sensitive_claim_flags, requires_human_review,
                     verification_status, publication_status)
                values (%s, %s, %s, %s, 'community_suggestion', %s, %s, 'reporter',
                        %s, %s, %s, %s, %s, %s, true, 'pending_review', 'private')
                """,
                (
                    sol_id,
                    ex_case["id"],
                    report_id,
                    payload.category,
                    ps.solution_type,
                    actor.user_id,
                    ps.title.strip(),
                    ps.summary.strip(),
                    json.dumps([s.strip() for s in ps.recovery_steps if s.strip()]),
                    json.dumps([s.strip() for s in ps.prevention_steps if s.strip()]),
                    has_sensitive,
                    json.dumps(claim_flags),
                ),
            )
            svc_cur.execute(
                """
                insert into network.solution_revisions
                    (solution_id, version_number, revision_type, title, summary,
                     recovery_steps, prevention_steps, change_reason,
                     contains_sensitive_claims, review_status, submitted_by)
                values (%s, 1, 'initial', %s, %s, %s, %s,
                        'Initial reporter-proposed mitigation submitted with scam report.',
                        %s, 'pending_review', %s)
                """,
                (
                    sol_id,
                    ps.title.strip(),
                    ps.summary.strip(),
                    json.dumps([s.strip() for s in ps.recovery_steps if s.strip()]),
                    json.dumps([s.strip() for s in ps.prevention_steps if s.strip()]),
                    has_sensitive,
                    actor.user_id,
                ),
            )
            record_timeline_event(
                svc_cur,
                exchange_case_id=ex_case["id"],
                report_id=report_id,
                from_stage="reported",
                to_stage="reported",
                event_type="exchange.solution_submitted",
                actor_user_id=actor.user_id,
                summary="Reporter attached an initial community suggestion pending review.",
                metadata={"solution_id": str(sol_id)},
            )
            write_audit(
                svc_cur,
                actor_id=actor.user_id,
                actor_type="user",
                action="exchange.solution_submitted",
                resource_type="scam_solution",
                resource_id=sol_id,
                request_id=response_id,
                metadata={"source_type": "community_suggestion", "with_report": True},
            )
            proposed_solution_id = str(sol_id)

    serialized = _serialize_report(created_row)
    return {
        "data": {
            **serialized,
            "exchange_case_id": exchange_case_id,
            "workflow_stage": "reported",
            "proposed_solution_id": proposed_solution_id,
            "ai_triage": {
                "classification": ai_triage["classification"],
                "severity": ai_triage["severity"],
                "confidence_score": ai_triage["confidence_score"],
                "novelty_score": ai_triage["novelty_score"],
                "duplicate_score": ai_triage["duplicate_score"],
                "suspicious_report_score": ai_triage["suspicious_report_score"],
                "evidence_reuse_score": ai_triage["evidence_reuse_score"],
                "review_priority_score": ai_triage["review_priority_score"],
                "is_emerging_pattern": ai_triage["is_emerging_pattern"],
            } if ai_triage else None,
        },
        "meta": {"request_id": response_id},
    }


@router.get("/reports/mine")
def list_my_reports(
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = None,
):
    with user_db(request) as conn:
        cur = conn.cursor()
        params: list = [actor.user_id]
        cursor_clause = ""
        if cursor:
            cursor_clause = " and submitted_at < %s"
            params.append(cursor)
        params.append(limit)
        rows = fetch_all(
            cur,
            f"""
            select {REPORT_SELECT_COLUMNS}
            from network.reports
            where reporter_user_id = %s""" + cursor_clause + """
            order by submitted_at desc, id desc
            limit %s
            """,
            params,
        )
        serialized = [_serialize_report(r) for r in rows]
    has_more = len(serialized) == limit
    return {
        "data": serialized,
        "meta": {"request_id": response_id},
        "pagination": {"next_cursor": serialized[-1]["submitted_at"] if has_more else None,
                       "has_more": has_more},
    }


@router.get("/reports/{report_id}")
def get_report(
    report_id: str,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(report_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Report not found.", status_code=404)
    with user_db(request) as conn:
        cur = conn.cursor()
        row, _ = _report_for_actor(cur, report_id, actor)
        row = _serialize_report(row)
        ex_case = fetch_one(
            cur,
            "select id, workflow_stage, assigned_organization_id, resolution_summary"
            " from network.exchange_cases where report_id = %s",
            (report_id,),
        )
        if ex_case:
            row["exchange_case"] = {
                "id": str(ex_case["id"]),
                "workflow_stage": ex_case["workflow_stage"],
                "assigned_organization_id": (
                    str(ex_case["assigned_organization_id"])
                    if ex_case["assigned_organization_id"]
                    else None
                ),
                "resolution_summary": ex_case["resolution_summary"],
            }
        else:
            row["exchange_case"] = None
        return {"data": row}


@router.patch("/reports/{report_id}")
def update_report(
    report_id: str,
    payload: ReportUpdate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    with user_db(request) as conn:
        cur = conn.cursor()
        row, is_owner = _report_for_actor(cur, report_id, actor)
        if not is_owner:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                           message="Only the reporter may edit a submission.",
                           status_code=403)
        if row["submission_status"] not in ("submitted", "more_information_required"):
            raise AppError(code=ErrorCodes.INVALID_STATE_TRANSITION,
                           message="Report can no longer be edited.", status_code=409)

        fields, params = [], []
        for column in ("title", "description", "channel", "region_code",
                       "is_ongoing", "occurred_at"):
            value = getattr(payload, column)
            if value is not None:
                fields.append(f"{column} = %s")
                params.append(value)
        if not fields:
            raise AppError(code=ErrorCodes.VALIDATION_ERROR,
                           message="No fields to update.", status_code=422)
        params.append(report_id)
        cur.execute(f"update network.reports set {', '.join(fields)} where id = %s", params)

        write_audit(
            cur, actor_id=actor.user_id, actor_type="user", action="report.updated",
            resource_type="report", resource_id=uuid.UUID(report_id),
            request_id=response_id,
        )
        return {"data": {"id": report_id, "updated": True}}


@router.post("/reports/{report_id}/evidence-intents", status_code=201)
def create_evidence_intent(
    report_id: str,
    payload: EvidenceIntentCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(report_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Report not found.", status_code=404)
    if not payload.media_type.startswith(ALLOWED_MEDIA_PREFIXES):
        raise AppError(code="FILE_TYPE_NOT_ALLOWED",
                       message="File type not allowed.", status_code=415)

    with user_db(request) as conn:
        cur = conn.cursor()
        row = fetch_one(cur, "select reporter_user_id from network.reports where id = %s",
                        (report_id,))
        if row is None or row["reporter_user_id"] != actor.user_id:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Report not found.", status_code=404)

        evidence_id = uuid.uuid4()
        object_path = (
            f"reports/{report_id}/{evidence_id}/{secrets.token_urlsafe(16)}"
        )
        cur.execute(
            """
            insert into network.report_evidence
                (id, report_id, uploaded_by, bucket_name, object_path,
                 original_filename, media_type, byte_size, sha256_hex)
            values (%s, %s, %s, 'private-evidence', %s, %s, %s, %s, %s)
            returning id
            """,
            (evidence_id, report_id, actor.user_id, object_path,
             payload.original_filename, payload.media_type, payload.byte_size,
             payload.sha256_hex),
        )

        upload_url = None
        from app.services.storage import create_signed_upload_url
        upload_url = create_signed_upload_url("private-evidence", object_path)

        write_audit(
            cur, actor_id=actor.user_id, actor_type="user", action="evidence.requested",
            resource_type="report_evidence", resource_id=evidence_id,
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


@router.post("/reports/{report_id}/evidence/{evidence_id}/complete")
def complete_evidence(
    report_id: str,
    evidence_id: str,
    _payload: EvidenceComplete,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    with user_db(request) as conn:
        cur = conn.cursor()
        row = fetch_one(
            cur,
            "select uploaded_by, object_path, byte_size, scan_status"
            " from network.report_evidence where id = %s and report_id = %s",
            (evidence_id, report_id),
        )
        if row is None or row["uploaded_by"] != actor.user_id:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Evidence not found.", status_code=404)

        from app.services.storage import verify_object_exists
        verify_object_exists("private-evidence", row["object_path"])

        # Malware scanning is asynchronous; evidence stays pending until clean.
        write_audit(
            cur, actor_id=actor.user_id, actor_type="user", action="evidence.completed",
            resource_type="report_evidence", resource_id=uuid.UUID(evidence_id),
            request_id=response_id,
        )
        return {"data": {"evidence_id": evidence_id, "scan_status": row["scan_status"]}}


@router.post("/reports/{report_id}/comments", status_code=201)
def add_comment(
    report_id: str,
    payload: CommentCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    with user_db(request) as conn:
        cur = conn.cursor()
        visible = fetch_one(
            cur,
            "select id from network.reports where id = %s and (visibility = 'public_sanitized'"
            " or reporter_user_id = %s)",
            (report_id, actor.user_id),
        )
        if visible is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Report not found.", status_code=404)
        cur.execute(
            "insert into network.comments (report_id, author_id, body) values (%s, %s, %s)"
            " returning id",
            (report_id, actor.user_id, payload.body),
        )
        comment_id = cur.fetchone()[0]
        return {"data": {"id": str(comment_id), "moderation_status": "pending"}}


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except (ValueError, TypeError):
        return False


@router.get("/reports/{report_id}/evidence")
def list_report_evidence(
    report_id: str,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    """List evidence metadata for a report (owner or reviewer only)."""
    if not _is_uuid(report_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)
    with user_db(request) as conn:
        cur = conn.cursor()
        _report_for_actor(cur, report_id, actor)
        rows = fetch_all(
            cur,
            """
            select id, original_filename, media_type, byte_size, sha256_hex,
                   scan_status, evidence_status, created_at
            from network.report_evidence
            where report_id = %s and evidence_status <> 'deleted'
            order by created_at asc
            """,
            (report_id,),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "original_filename": r["original_filename"],
                "media_type": r["media_type"],
                "byte_size": r["byte_size"],
                "sha256_hex": r["sha256_hex"],
                "scan_status": r["scan_status"],
                "evidence_status": r["evidence_status"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/moderation/reports")
def list_moderation_reports(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Oldest-first moderation queue compatible with frontend admin/review page."""
    require(actor, "report.moderate")
    if not actor.has_role("moderator", "security_analyst", "platform_admin"):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Reviewer role required.", status_code=403)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            f"""
            select {REPORT_SELECT_COLUMNS}
            from network.reports
            where submission_status in ('submitted', 'ai_analyzed', 'under_review', 'more_information_required')
              and (reporter_user_id is null or reporter_user_id <> %s)
            order by submitted_at asc, id asc
            limit %s
            """,
            (actor.user_id, limit),
        )
    return {"data": [_serialize_report(r) for r in rows], "meta": {"request_id": response_id}}


@router.post("/reports/{report_id}/decisions")
def record_report_decision_compat(
    report_id: str,
    payload: ModerationDecisionCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Record a human moderation decision (compatible with admin/review/[caseId] UI)."""
    require(actor, "report.moderate")
    if not actor.has_role("moderator", "security_analyst", "platform_admin"):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Reviewer role required.", status_code=403)
    if not _is_uuid(report_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)

    with service_context() as conn:
        rep = fetch_one(conn, "select reporter_user_id from network.reports where id = %s", (report_id,))
        if rep is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Report not found.", status_code=404)
        if rep["reporter_user_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Reporters cannot review their own reports.", status_code=403)
        transition(
            conn,
            report_id=report_id,
            target=payload.decision,
            actor_id=actor.user_id,
            request_id=response_id,
            reason_code=f"MOD_{payload.decision.upper()}",
            notes=payload.reason.strip(),
            actor_roles=set(actor.global_roles),
        )
        updated = fetch_one(conn, f"select {REPORT_SELECT_COLUMNS} from network.reports where id = %s", (report_id,))
    return {"data": _serialize_report(updated), "meta": {"request_id": response_id}}
