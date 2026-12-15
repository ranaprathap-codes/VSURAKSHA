"""Audit events, transactional outbox and idempotency (WF-006 §21, DOC-13 §12).

Writes go through SECURITY DEFINER functions (migration 020) so RLS-bound
user-context transactions can record audit atomically while the audit tables
themselves keep deny-by-default client access. The action catalogue is
validated server-side by the functions; this module mirrors it to fail fast.
"""

AUDIT_ACTIONS = {
    "report.submitted", "report.updated", "evidence.requested", "evidence.completed",
    "evidence.scanned", "review.case_opened", "review.decision_recorded",
    "review.publication_approved", "appeal.submitted", "appeal.decided",
    "trusted_source.updated", "referral.created", "referral.updated",
    "disclosure.submitted", "disclosure.triaged", "disclosure.remediated",
    "disclosure.retested", "disclosure.publication_decided",
    "intelligence.analyzed", "intelligence.relationship_reviewed",
    "awareness.attempt_evaluated", "awareness.badge_earned", "awareness.reward_claimed",
    "awareness.content_managed", "token.earned",
    "lab.run_started", "lab.command_executed", "lab.snapshot_created", "lab.run_reset",
    "simulation.event_recorded", "simulation.completed",
    "org.created", "org.verified", "org.member_invited", "org.member_role_changed",
    "org.member_removed", "enterprise.incident_created", "enterprise.incident_updated",
    "enterprise.setting_updated",
    "assessment.requested", "assessment.scope_approved", "assurance.agent_registered",
    "assurance.package_issued", "assurance.envelope_received", "assurance.scored",
    "assurance.reviewed", "assurance.certification_decided", "assurance.consent_updated",
    "admin.role_granted", "admin.role_revoked", "admin.audit_exported",
    "exchange.case_assigned", "exchange.stage_changed", "exchange.org_responded",
    "exchange.solution_submitted", "exchange.solution_evidence_requested",
    "exchange.solution_evidence_completed", "exchange.solution_reviewed",
    "exchange.solution_published", "exchange.correction_submitted",
    "exchange.correction_reviewed", "exchange.solution_rated",
    "exchange.comment_submitted", "exchange.comment_moderated",
    "network.collaboration_submitted",
}


def write_audit(cur, *, actor_id, actor_type, action, outcome="success",
                organization_id=None, resource_type=None, resource_id=None,
                request_id=None, reason_code=None, metadata=None):
    if action not in AUDIT_ACTIONS:
        raise ValueError(f"audit action not in catalogue: {action}")
    cur.execute(
        "select audit.write_event(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            actor_id, actor_type, action, outcome, organization_id,
            resource_type, resource_id, request_id, reason_code,
            _jsonb(metadata),
        ),
    )
    return cur.fetchone()[0]


def write_outbox(cur, *, event_type, aggregate_type, aggregate_id, payload=None):
    cur.execute(
        "select audit.write_outbox_event(%s, %s, %s, %s)",
        (event_type, aggregate_type, aggregate_id, _jsonb(payload)),
    )
    return cur.fetchone()[0]


def idempotency_probe(cur, *, actor_id, endpoint, idempotency_key):
    """Return {'request_digest', 'result_reference'} when a completed
    reservation exists, else None."""
    cur.execute(
        "select request_digest, result_reference from audit.lookup_idempotency(%s, %s, %s)",
        (actor_id, endpoint, idempotency_key),
    )
    row = cur.fetchone()
    if row is None:
        return None
    return {"request_digest": row[0], "result_reference": row[1]}


def idempotency_reserve(cur, *, actor_id, endpoint, idempotency_key, request_digest):
    """Reserve the key. Returns a stored result reference when replaying."""
    cur.execute(
        "select audit.reserve_idempotency(%s, %s, %s, %s)",
        (actor_id, endpoint, idempotency_key, request_digest),
    )
    return cur.fetchone()[0]


def idempotency_complete(cur, *, actor_id, endpoint, idempotency_key, result_reference):
    cur.execute(
        "select audit.complete_idempotency(%s, %s, %s, %s)",
        (actor_id, endpoint, idempotency_key, result_reference),
    )


def _jsonb(value):
    import json
    return json.dumps(value) if value is not None else None
