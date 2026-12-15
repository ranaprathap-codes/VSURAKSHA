"""Reviewer routes: queue, decisions, publication (api-contract §9.5, DOC-14 §8.4).

Human verification only — AI results never decide a case (WF-006 §2.6).
Separation of duties: a reviewer cannot act on their own submission (VS-SEC-005 §6.5).
"""

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.api.v1.schemas import PublicationDecision, ReviewDecisionCreate, VerifyPayload
from app.api.v1.state_machines import publish, transition
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, require
from app.services.audit import write_audit

router = APIRouter(prefix="/reviewer", tags=["reviewer"])


def _require_reviewer(actor: Actor) -> None:
    require(actor, "report.moderate")
    if not actor.has_role("moderator", "security_analyst", "platform_admin"):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                       message="Reviewer role required.", status_code=403)


@router.get("/queue")
def review_queue(request: Request, actor: Actor = Depends(get_actor)):
    _require_reviewer(actor)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select c.id, c.report_id, c.status, c.priority, c.created_at,
                   r.category, r.title, r.submission_status,
                   r.reporter_user_id
            from verification.review_cases c
            join network.reports r on r.id = c.report_id
            where c.status in ('pending', 'assigned', 'in_review',
                               'more_information_required')
              and (c.assigned_reviewer_id is null or c.assigned_reviewer_id = %s)
            order by c.created_at
            limit 50
            """,
            (actor.user_id,),
        )
    # Separation of duties: reviewers must not moderate their own submissions.
    data = [
        {
            "case_id": str(r["id"]),
            "report_id": str(r["report_id"]),
            "category": r["category"],
            "title": r["title"],
            "report_status": r["submission_status"],
            "case_status": r["status"],
            "priority": r["priority"],
            "created_at": r["created_at"].isoformat(),
        }
        for r in rows
        if r["reporter_user_id"] != actor.user_id
    ]
    return {"data": data}


@router.get("/cases/{case_id}")
def review_case(case_id: str, request: Request, actor: Actor = Depends(get_actor)):
    _require_reviewer(actor)
    with service_context() as conn:
        case = fetch_one(
            conn,
            """
            select c.id, c.report_id, c.status, c.priority, c.created_at,
                   r.reporter_user_id, r.title, r.description, r.category,
                   r.submission_status, r.visibility
            from verification.review_cases c
            join network.reports r on r.id = c.report_id
            where c.id = %s
            """,
            (case_id,),
        )
    if case is None:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Review case not found.", status_code=404)
    if case["reporter_user_id"] == actor.user_id:
        raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                       message="Conflict of interest: you submitted this report.",
                       status_code=403)
    return {
        "data": {
            "case_id": str(case["id"]),
            "report_id": str(case["report_id"]),
            "title": case["title"],
            "description": case["description"],
            "category": case["category"],
            "report_status": case["submission_status"],
            "case_status": case["status"],
            "priority": case["priority"],
            "created_at": case["created_at"].isoformat(),
        }
    }


@router.post("/reports/{report_id}/verify")
def verify_report(
    report_id: str,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
    payload: VerifyPayload | None = None,
):
    """Verify a report (transition to 'verified'). Publication stays separate.

    The first reviewer action auto-creates the review case (state_machines.transition).
    """
    _require_reviewer(actor)
    reason_code = (payload.reason_code if payload else None) or "VERIFIED_BY_REVIEWER"
    notes = payload.review_notes if payload else None
    with service_context() as conn:
        report = fetch_one(
            conn, "select reporter_user_id from network.reports where id = %s",
            (report_id,),
        )
        if report is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Report not found.", status_code=404)
        if report["reporter_user_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                           message="Conflict of interest.", status_code=403)
        result = transition(
            conn, report_id=report_id, target="verified",
            actor_id=actor.user_id, request_id=response_id,
            reason_code=reason_code, notes=notes,
            actor_roles=set(actor.global_roles),
        )
    return {"data": result}


@router.post("/cases/{case_id}/decisions")
def record_decision(
    case_id: str,
    payload: ReviewDecisionCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_reviewer(actor)
    target_map = {
        "request_more_information": "more_information_required",
        "reject": "rejected",
        "mark_duplicate": "duplicate",
        "restrict": "restricted",
        "escalate": "escalated",
    }
    target = target_map[payload.decision]
    with service_context() as conn:
        case = fetch_one(
            conn,
            "select report_id from verification.review_cases where id = %s",
            (case_id,),
        )
        if case is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Review case not found.", status_code=404)
        # Conflict check: reviewer must not decide their own submission.
        report = fetch_one(
            conn, "select reporter_user_id from network.reports where id = %s",
            (case["report_id"],),
        )
        if report and report["reporter_user_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                           message="Conflict of interest.", status_code=403)

        result = transition(
            conn, report_id=str(case["report_id"]), target=target,
            actor_id=actor.user_id, request_id=response_id,
            reason_code=payload.reason_code, notes=payload.review_notes,
            actor_roles=set(actor.global_roles),
        )
        # Verification is separate from publication: only the state moved here.
    return {"data": result}


@router.post("/reports/{report_id}/publication")
def approve_publication(
    report_id: str,
    payload: PublicationDecision,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Separate publication approval (FR VER-007, WF-006 §8.3)."""
    require(actor, "report.publish")
    with service_context() as conn:
        report = fetch_one(
            conn, "select reporter_user_id from network.reports where id = %s",
            (report_id,),
        )
        if report is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Report not found.", status_code=404)
        if report["reporter_user_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                           message="Conflict of interest.", status_code=403)
        if not payload.approve:
            return {"data": {"id": report_id, "published": False}}
        result = publish(
            conn, report_id=report_id, actor_id=actor.user_id,
            request_id=response_id, reason_code=payload.reason_code,
            notes=payload.review_notes,
        )
    return {"data": {**result, "published": True}}


class EvidenceScanUpdate(BaseModel):
    scan_status: str = Field(pattern="^(pending|clean|quarantined|failed)$")
    evidence_status: str | None = Field(default=None, pattern="^(active|restricted|deleted)$")
    notes: str | None = Field(default=None, max_length=1000)


@router.patch("/evidence/{evidence_id}/scan")
def update_evidence_scan_status(
    evidence_id: str,
    payload: EvidenceScanUpdate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    _require_reviewer(actor)
    if not _is_uuid(evidence_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Evidence not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        ev = fetch_one(
            cur,
            """
            select e.id, e.report_id, e.uploaded_by, e.scan_status, e.evidence_status, r.reporter_user_id
            from network.report_evidence e
            join network.reports r on r.id = e.report_id
            where e.id = %s
            for update
            """,
            (evidence_id,),
        )
        if ev is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Evidence not found.", status_code=404)
        if ev["uploaded_by"] == actor.user_id or ev["reporter_user_id"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Conflict of interest.", status_code=403)
        next_ev_status = payload.evidence_status or (
            "restricted" if payload.scan_status in ("quarantined", "failed") else ev["evidence_status"]
        )
        cur.execute(
            """
            update network.report_evidence
            set scan_status = %s, evidence_status = %s
            where id = %s
            returning id, report_id, scan_status, evidence_status
            """,
            (payload.scan_status, next_ev_status, evidence_id),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="evidence.scanned",
            resource_type="report_evidence",
            resource_id=row[0],
            request_id=response_id,
            metadata={"scan_status": payload.scan_status, "notes": payload.notes},
        )
    return {
        "data": {
            "id": str(row[0]),
            "report_id": str(row[1]),
            "scan_status": row[2],
            "evidence_status": row[3],
        }
    }


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except (ValueError, TypeError):
        return False
