"""Scam Solution Exchange domain services: screening, workflow, timeline & notifications.

Enforces:
- 7-stage traceable workflow:
  reported -> investigating -> organization_responded -> solution_submitted
  -> verified -> published -> resolved
- Victim PII redaction when generating sanitized briefs for organizations.
- Deterministic sensitive-claim detection requiring human review.
- Atomic timeline, audit, outbox and in-app notification writes.
"""

import json
import re
import uuid

from app.core.database import fetch_all, fetch_one
from app.core.errors import AppError, ErrorCodes
from app.services.audit import write_audit, write_outbox

WORKFLOW_STAGES = (
    "reported",
    "investigating",
    "organization_responded",
    "solution_submitted",
    "verified",
    "published",
    "resolved",
)

STAGE_ORDER = {stage: idx for idx, stage in enumerate(WORKFLOW_STAGES)}

# Allowed forward stage transitions (adjacent or structured fast-paths where
# community/org evidence allows progressing without skipping human verification).
EXCHANGE_STAGE_TRANSITIONS = {
    "reported": {"investigating"},
    "investigating": {"organization_responded", "solution_submitted"},
    "organization_responded": {"solution_submitted"},
    "solution_submitted": {"verified"},
    "verified": {"published"},
    "published": {"resolved"},
    "resolved": set(),
}

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{8,14}\d)(?!\d)")
_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_UPI_RE = re.compile(r"\b[A-Za-z0-9._-]{3,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|sbi|icici|hdfcbank)\b", re.IGNORECASE)
_SENSITIVE_TERMS_RE = re.compile(
    r"\b(?:data\s+breach|leaked\s+database|insider\s+fraud|bank\s+negligence|"
    r"regulatory\s+violation|lawsuit|criminal\s+complaint|refund\s+guarantee|"
    r"compensation\s+claim|named\s+employee|stolen\s+kyc|compromised\s+server)\b",
    re.IGNORECASE,
)


def screen_sensitive_claims(*texts: str | None, user_flagged: bool = False) -> tuple[bool, list[str]]:
    """Detect PII, external links, or sensitive allegations requiring human review."""
    flags: list[str] = []
    if user_flagged:
        flags.append("submitter_flagged_sensitive")

    combined = "\n".join(t for t in texts if t)
    if not combined:
        return bool(flags), flags

    if _EMAIL_RE.search(combined):
        flags.append("contains_email_address")
    if _PHONE_RE.search(combined):
        flags.append("contains_phone_number")
    if _UPI_RE.search(combined):
        flags.append("contains_payment_handle")
    if _URL_RE.search(combined):
        flags.append("contains_external_url")
    if _SENSITIVE_TERMS_RE.search(combined):
        flags.append("contains_sensitive_allegation")

    return bool(flags), sorted(set(flags))


def sanitize_for_case_brief(title: str, description: str, category: str) -> str:
    """Create a victim-safe sanitized summary for investigating organizations."""
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", description)
    redacted = _UPI_RE.sub("[REDACTED_HANDLE]", redacted)
    redacted = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    redacted = _URL_RE.sub("[REDACTED_URL]", redacted)
    snippet = " ".join(redacted.split())[:600]
    return f"[{category}] {title.strip()} — {snippet}"


def ensure_exchange_case(
    cur,
    *,
    report_id: uuid.UUID,
    category: str,
    title: str,
    description: str,
    reporter_user_id: uuid.UUID | None,
    request_id: str,
) -> dict:
    """Ensure an exchange case exists for a report (idempotent)."""
    existing = fetch_one(
        cur,
        "select id, report_id, workflow_stage, assigned_organization_id"
        " from network.exchange_cases where report_id = %s",
        (report_id,),
    )
    if existing is not None:
        return existing

    case_id = uuid.uuid4()
    brief = sanitize_for_case_brief(title, description, category)
    cur.execute(
        """
        insert into network.exchange_cases (id, report_id, workflow_stage, sanitized_case_brief)
        values (%s, %s, 'reported', %s)
        returning id, report_id, workflow_stage, assigned_organization_id
        """,
        (case_id, report_id, brief),
    )
    row = cur.fetchone()
    record_timeline_event(
        cur,
        exchange_case_id=case_id,
        report_id=report_id,
        from_stage=None,
        to_stage="reported",
        event_type="report.submitted",
        actor_user_id=reporter_user_id,
        summary="Scam report submitted and registered in the Scam Solution Exchange.",
    )
    write_audit(
        cur,
        actor_id=reporter_user_id,
        actor_type="user" if reporter_user_id else "system",
        action="exchange.stage_changed",
        resource_type="exchange_case",
        resource_id=case_id,
        request_id=request_id,
        metadata={"from": None, "to": "reported", "report_id": str(report_id)},
    )
    return {
        "id": row[0],
        "report_id": row[1],
        "workflow_stage": row[2],
        "assigned_organization_id": row[3],
    }


def record_timeline_event(
    cur,
    *,
    exchange_case_id: uuid.UUID,
    report_id: uuid.UUID,
    from_stage: str | None,
    to_stage: str,
    event_type: str,
    summary: str,
    actor_user_id: uuid.UUID | None = None,
    organization_id: uuid.UUID | None = None,
    metadata: dict | None = None,
) -> uuid.UUID:
    event_id = uuid.uuid4()
    cur.execute(
        """
        insert into network.exchange_timeline_events
            (id, exchange_case_id, report_id, from_stage, to_stage, event_type,
             actor_user_id, organization_id, summary, metadata)
        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        returning id
        """,
        (
            event_id,
            exchange_case_id,
            report_id,
            from_stage,
            to_stage,
            event_type,
            actor_user_id,
            organization_id,
            summary[:500],
            json.dumps(metadata or {}),
        ),
    )
    return cur.fetchone()[0]


def create_notification(
    cur,
    *,
    recipient_user_id: uuid.UUID,
    notification_type: str,
    title: str,
    body: str,
    organization_id: uuid.UUID | None = None,
    resource_type: str | None = None,
    resource_id: uuid.UUID | None = None,
) -> uuid.UUID:
    notif_id = uuid.uuid4()
    cur.execute(
        """
        insert into network.notifications
            (id, recipient_user_id, organization_id, notification_type,
             title, body, resource_type, resource_id)
        values (%s, %s, %s, %s, %s, %s, %s, %s)
        returning id
        """,
        (
            notif_id,
            recipient_user_id,
            organization_id,
            notification_type,
            title[:200],
            body[:1000],
            resource_type,
            resource_id,
        ),
    )
    write_outbox(
        cur,
        event_type=f"notification.{notification_type}",
        aggregate_type=resource_type or "notification",
        aggregate_id=resource_id or notif_id,
        payload={
            "notification_id": str(notif_id),
            "recipient_user_id": str(recipient_user_id),
            "notification_type": notification_type,
        },
    )
    return notif_id


def notify_organization_members(
    cur,
    *,
    organization_id: uuid.UUID,
    notification_type: str,
    title: str,
    body: str,
    resource_type: str | None = None,
    resource_id: uuid.UUID | None = None,
    exclude_user_id: uuid.UUID | None = None,
) -> None:
    members = fetch_all(
        cur,
        """
        select user_id from enterprise.organization_members
        where organization_id = %s
          and membership_status = 'active'
          and membership_role in ('owner', 'admin', 'analyst')
        """,
        (organization_id,),
    )
    for m in members:
        if exclude_user_id and m["user_id"] == exclude_user_id:
            continue
        create_notification(
            cur,
            recipient_user_id=m["user_id"],
            organization_id=organization_id,
            notification_type=notification_type,
            title=title,
            body=body,
            resource_type=resource_type,
            resource_id=resource_id,
        )


def advance_exchange_stage(
    cur,
    *,
    exchange_case_id: uuid.UUID,
    target_stage: str,
    actor_user_id: uuid.UUID | None,
    request_id: str,
    summary: str,
    organization_id: uuid.UUID | None = None,
    event_type: str = "exchange.stage_changed",
    metadata: dict | None = None,
    allow_same_or_later: bool = False,
) -> dict:
    """Validate and advance an exchange case along the 7-stage workflow."""
    case = fetch_one(
        cur,
        "select id, report_id, workflow_stage, assigned_organization_id"
        " from network.exchange_cases where id = %s for update",
        (exchange_case_id,),
    )
    if case is None:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message="Exchange case not found.",
            status_code=404,
        )

    current = case["workflow_stage"]
    if current == target_stage:
        if not allow_same_or_later:
            raise AppError(
                code=ErrorCodes.INVALID_STATE_TRANSITION,
                message=f"Exchange case is already at '{target_stage}'.",
                status_code=409,
            )
        return case

    if STAGE_ORDER[target_stage] < STAGE_ORDER[current]:
        if allow_same_or_later:
            return case
        raise AppError(
            code=ErrorCodes.INVALID_STATE_TRANSITION,
            message=f"Cannot regress exchange case from '{current}' to '{target_stage}'.",
            status_code=409,
        )

    if target_stage not in EXCHANGE_STAGE_TRANSITIONS.get(current, set()):
        raise AppError(
            code=ErrorCodes.INVALID_STATE_TRANSITION,
            message=f"Cannot transition exchange case from '{current}' to '{target_stage}'.",
            status_code=409,
        )

    ts_col_map = {
        "investigating": "investigating_at",
        "organization_responded": "organization_responded_at",
        "solution_submitted": "solution_submitted_at",
        "verified": "verified_at",
        "published": "published_at",
        "resolved": "resolved_at",
    }
    ts_col = ts_col_map[target_stage]

    if target_stage == "resolved":
        cur.execute(
            f"update network.exchange_cases set workflow_stage = %s, {ts_col} = now(),"
            " resolved_by = %s where id = %s",
            (target_stage, actor_user_id, exchange_case_id),
        )
    else:
        cur.execute(
            f"update network.exchange_cases set workflow_stage = %s, {ts_col} = now()"
            " where id = %s",
            (target_stage, exchange_case_id),
        )

    record_timeline_event(
        cur,
        exchange_case_id=exchange_case_id,
        report_id=case["report_id"],
        from_stage=current,
        to_stage=target_stage,
        event_type=event_type,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        summary=summary,
        metadata=metadata,
    )
    write_audit(
        cur,
        actor_id=actor_user_id,
        actor_type="user" if actor_user_id else "system",
        organization_id=organization_id,
        action="exchange.stage_changed",
        resource_type="exchange_case",
        resource_id=exchange_case_id,
        request_id=request_id,
        metadata={"from": current, "to": target_stage, **(metadata or {})},
    )
    write_outbox(
        cur,
        event_type="exchange.stage_changed",
        aggregate_type="exchange_case",
        aggregate_id=exchange_case_id,
        payload={
            "exchange_case_id": str(exchange_case_id),
            "report_id": str(case["report_id"]),
            "from_stage": current,
            "to_stage": target_stage,
        },
    )

    return fetch_one(
        cur,
        "select id, report_id, workflow_stage, assigned_organization_id"
        " from network.exchange_cases where id = %s",
        (exchange_case_id,),
    )


def verify_active_verified_org(cur, organization_id: uuid.UUID) -> dict:
    """Ensure the organization itself is verified & active (anti-spoofing guard)."""
    org = fetch_one(
        cur,
        "select id, display_name, organization_status, verification_status"
        " from enterprise.organizations where id = %s",
        (organization_id,),
    )
    if org is None:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message="Organization not found.",
            status_code=404,
        )
    if org["organization_status"] != "verified" or org["verification_status"] != "verified":
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Only verified organizations may investigate or publish official responses.",
            status_code=403,
        )
    return org
