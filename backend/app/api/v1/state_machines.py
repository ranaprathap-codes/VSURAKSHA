"""Report workflow state machine (canonical-register §1) and transition guards.

Backend-controlled transitions only; the frontend never enforces workflow rules.
Publication (visibility=public_sanitized) is a separate decision from verification.
"""

REPORT_TRANSITIONS = {
    # from -> {to, permitted global roles}
    "submitted": {"ai_analyzed", "under_review", "rejected"},
    "ai_analyzed": {"under_review", "rejected"},
    "under_review": {
        "more_information_required", "verified", "rejected", "duplicate", "restricted",
    },
    "more_information_required": {"under_review", "rejected"},
    "verified": {"resolved", "archived"},
    "rejected": {"archived"},
    "duplicate": {"archived"},
    "restricted": {"under_review", "archived"},
    "resolved": {"archived"},
}

REVIEWER_ROLES = ("moderator", "security_analyst")


def can_transition(current: str, target: str) -> bool:
    return target in REPORT_TRANSITIONS.get(current, set())


def transition(conn, *, report_id: str, target: str, actor_id, request_id: str,
               reason_code: str, notes: str | None, actor_roles: set[str]) -> dict:
    """Validate + apply a submission_status transition, recording the decision.

    Runs inside the caller's service transaction. Returns the updated report.
    """
    from app.core.database import fetch_one
    from app.core.errors import AppError, ErrorCodes
    from app.services.audit import write_audit, write_outbox

    report = fetch_one(
        conn,
        "select id, reporter_user_id, submission_status, visibility, category"
        " from network.reports where id = %s for update",
        (report_id,),
    )
    if report is None:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Report not found.", status_code=404)

    current = report["submission_status"]
    original_current = current

    # Canonical path: triage/verification decisions pass through under_review
    # (canonical-register §1.1). The final decision metadata records the true origin.
    if target in ("verified", "more_information_required", "duplicate", "restricted") and current != "under_review":
        if current not in ("submitted", "ai_analyzed", "more_information_required", "restricted"):
            raise AppError(
                code=ErrorCodes.INVALID_STATE_TRANSITION,
                message=f"Cannot transition report to '{target}' from '{current}'.",
                status_code=409,
            )
        cur = conn.cursor()
        cur.execute(
            "update network.reports set submission_status = 'under_review' where id = %s",
            (report_id,),
        )
        current = "under_review"

    if not can_transition(current, target):
        raise AppError(
            code=ErrorCodes.INVALID_STATE_TRANSITION,
            message=f"Cannot transition report from '{current}' to '{target}'.",
            status_code=409,
        )

    decision_map = {
        "under_review": "escalate",
        "verified": "accept_for_publication",
        "rejected": "reject",
        "duplicate": "mark_duplicate",
        "restricted": "restrict",
        "more_information_required": "request_more_information",
        "escalated": "escalate",
        "resolved": "accept_for_publication",
        "archived": "restrict",
    }
    decision_value = decision_map.get(target)
    if decision_value is None:
        raise AppError(
            code=ErrorCodes.INVALID_STATE_TRANSITION,
            message="State requires a different workflow operation.",
            status_code=409,
        )

    # Open (or reuse) the review case for this report.
    case = fetch_one(
        conn,
        "select id from verification.review_cases where report_id = %s order by created_at desc limit 1",
        (report_id,),
    )
    if case is None:
        cur = conn.cursor()
        cur.execute(
            "insert into verification.review_cases (report_id, assigned_reviewer_id, status)"
            " values (%s, %s, 'in_review') returning id",
            (report_id, actor_id),
        )
        case_id = cur.fetchone()[0]
        write_audit(
            cur, actor_id=actor_id, actor_type="user", action="review.case_opened",
            resource_type="report", resource_id=report_id, request_id=request_id,
        )
    else:
        case_id = case["id"]

    cur = conn.cursor()
    cur.execute(
        """
        insert into verification.review_decisions
            (review_case_id, reviewer_id, decision, reason_code, review_notes)
        values (%s, %s, %s, %s, %s) returning id
        """,
        (case_id, actor_id, decision_value, reason_code, notes),
    )
    decision_id = cur.fetchone()[0]

    cur.execute(
        "update network.reports set submission_status = %s where id = %s",
        (target, report_id),
    )
    case_status = (
        "closed"
        if target in ("verified", "rejected", "duplicate", "resolved", "archived")
        else ("in_review" if target == "under_review" else "more_information_required")
    )
    cur.execute(
        "update verification.review_cases set status = %s where id = %s",
        (case_status, case_id),
    )

    write_audit(
        cur, actor_id=actor_id, actor_type="user", action="review.decision_recorded",
        resource_type="review_decision", resource_id=decision_id,
        request_id=request_id, reason_code=reason_code,
        metadata={"from": original_current, "to": target, "decision": decision_value},
    )
    write_outbox(
        cur, event_type="report.review_decided", aggregate_type="report",
        aggregate_id=report_id,
        payload={"from": original_current, "to": target, "decision_id": str(decision_id)},
    )
    return fetch_one(
        conn, "select id, submission_status, visibility from network.reports where id = %s",
        (report_id,),
    )


def publish(conn, *, report_id: str, actor_id, request_id: str, reason_code: str,
            notes: str | None) -> dict:
    """Separate publication decision (WF-006 §8.3): verified -> public_sanitized."""
    from app.core.database import fetch_one
    from app.core.errors import AppError, ErrorCodes
    from app.services.audit import write_audit, write_outbox

    report = fetch_one(
        conn,
        "select id, submission_status, visibility from network.reports where id = %s for update",
        (report_id,),
    )
    if report is None:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                       message="Report not found.", status_code=404)
    if report["submission_status"] != "verified":
        raise AppError(
            code=ErrorCodes.INVALID_STATE_TRANSITION,
            message="Only verified reports can be approved for publication.",
            status_code=409,
        )
    if report["visibility"] == "public_sanitized":
        raise AppError(
            code=ErrorCodes.INVALID_STATE_TRANSITION,
            message="Report is already published.",
            status_code=409,
        )

    cur = conn.cursor()
    cur.execute(
        "update network.reports set visibility = 'public_sanitized', published_at = now()"
        " where id = %s",
        (report_id,),
    )
    write_audit(
        cur, actor_id=actor_id, actor_type="user", action="review.publication_approved",
        resource_type="report", resource_id=report_id, request_id=request_id,
        reason_code=reason_code, metadata={"notes": notes},
    )
    write_outbox(
        cur, event_type="report.published", aggregate_type="report",
        aggregate_id=report_id, payload={"report_id": str(report_id)},
    )
    return fetch_one(
        conn, "select id, submission_status, visibility, published_at"
              " from network.reports where id = %s",
        (report_id,),
    )
