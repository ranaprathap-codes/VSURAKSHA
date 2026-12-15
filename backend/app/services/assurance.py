"""Assurance & V-SEC scoring/signing service (HMAC offline packages, nonce replay check, weighted V-SEC 1.0)."""

from __future__ import annotations

import hashlib
import hmac
import json

from app.core.config import settings
from app.core.database import fetch_all, fetch_one


def _signing_secret() -> bytes:
    secret = settings.supabase_jwt_secret or "vsuraksha-local-assurance-dev-signing-key"
    return hashlib.sha256(f"assurance:{secret}".encode()).digest()


def canonical_json(data: dict | list) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def compute_package_signature(package_payload: dict) -> tuple[str, str]:
    digest = hashlib.sha256(canonical_json(package_payload).encode()).hexdigest()
    sig = hmac.new(_signing_secret(), digest.encode(), hashlib.sha256).hexdigest()
    return digest, sig


def compute_envelope_signature(package_digest: str, result_digest: str, nonce: str, sequence_number: int) -> str:
    msg = f"{package_digest}:{result_digest}:{nonce}:{sequence_number}"
    return hmac.new(_signing_secret(), msg.encode(), hashlib.sha256).hexdigest()


def verify_envelope_signature(
    package_digest: str,
    result_digest: str,
    nonce: str,
    sequence_number: int,
    provided_signature: str,
) -> bool:
    expected = compute_envelope_signature(package_digest, result_digest, nonce, sequence_number)
    return hmac.compare_digest(expected, provided_signature.strip().lower())


def score_band_for(score: float) -> str:
    if score >= 9.0:
        return "excellent"
    if score >= 7.5:
        return "strong"
    if score >= 6.0:
        return "good"
    if score >= 4.5:
        return "improvement_required"
    return "significant_weaknesses"


def calculate_vsec_score(cur, *, assessment_id, methodology_version_id) -> dict:
    """Compute weighted V-SEC (0..10) score snapshot from recorded assessment metrics."""
    criteria = fetch_all(
        cur,
        """
        select id, criterion_code, criterion_name, weight, minimum_threshold, is_mandatory
        from assurance.assessment_criteria
        where methodology_version_id = %s
        order by weight desc
        """,
        (methodology_version_id,),
    )
    latest_metrics = fetch_all(
        cur,
        """
        select m.criterion_id, avg(m.metric_value) as avg_val
        from assurance.assessment_metrics m
        join assurance.assessment_runs r on r.id = m.assessment_run_id
        where r.assessment_id = %s and m.criterion_id is not null
        group by m.criterion_id
        """,
        (assessment_id,),
    )
    by_criterion = {str(m["criterion_id"]): float(m["avg_val"]) for m in latest_metrics}

    total_weight = sum(float(c["weight"]) for c in criteria) or 100.0
    weighted_sum = 0.0
    breakdown = []
    mandatory_failures = []
    for c in criteria:
        cid = str(c["id"])
        raw_val = min(10.0, max(0.0, by_criterion.get(cid, 0.0)))
        weight = float(c["weight"])
        weighted_contribution = raw_val * (weight / total_weight)
        weighted_sum += weighted_contribution
        min_thresh = float(c["minimum_threshold"]) if c["minimum_threshold"] is not None else None
        passed_min = True if min_thresh is None else raw_val >= min_thresh
        if c["is_mandatory"] and not passed_min:
            mandatory_failures.append(c["criterion_code"])
        breakdown.append(
            {
                "criterion_code": c["criterion_code"],
                "criterion_name": c["criterion_name"],
                "weight": weight,
                "score": round(raw_val, 2),
                "weighted_contribution": round(weighted_contribution, 3),
                "minimum_threshold": min_thresh,
                "is_mandatory": bool(c["is_mandatory"]),
                "meets_threshold": passed_min,
            }
        )

    final_score = round(min(10.0, max(0.0, weighted_sum)), 2)
    band = score_band_for(final_score)
    payload = {
        "methodology": "V-SEC 1.0 (Provisional)",
        "total_score": final_score,
        "score_band": band,
        "mandatory_failures": mandatory_failures,
        "eligible_for_certification": len(mandatory_failures) == 0 and final_score >= 6.0,
        "breakdown": breakdown,
    }
    cur.execute(
        """
        insert into assurance.score_snapshots
            (assessment_id, methodology_version_id, calculation_version, score, score_band, score_payload)
        values (%s, %s, 'vsec-1.0', %s, %s, %s)
        returning id, calculated_at
        """,
        (assessment_id, methodology_version_id, final_score, band, json.dumps(payload)),
    )
    snap = cur.fetchone()
    return {
        "id": str(snap[0]),
        "score": final_score,
        "score_band": band,
        "payload": payload,
        "calculated_at": snap[1].isoformat(),
    }


def next_certificate_reference(cur) -> str:
    row = fetch_one(
        cur,
        "select coalesce(max(substring(certification_reference from 5)::int), 0) + 1 as next_num from assurance.certifications",
    )
    num = int(row["next_num"]) if row and row["next_num"] else 1
    return f"VSC-{num:06d}"
