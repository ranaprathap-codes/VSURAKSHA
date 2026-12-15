"""Assurance & V-SEC Certification routes."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, Query
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_MANAGE, Actor
from app.services.assurance import (
    calculate_vsec_score,
    canonical_json,
    compute_package_signature,
    next_certificate_reference,
    verify_envelope_signature,
)
from app.services.audit import write_audit, write_outbox

router = APIRouter(tags=["assurance"])

ORG_ASSESSMENT_ROLES = {"owner", "admin", "analyst", "assessment_contact"}


def _parse_uuid(val: str, name: str = "id") -> uuid.UUID:
    try:
        return uuid.UUID(str(val))
    except (ValueError, TypeError) as exc:
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message=f"Invalid {name}.", status_code=422) from exc


def _load_assessment_for_actor(cur, assessment_id: uuid.UUID, actor: Actor, *, write: bool = False) -> dict:
    row = fetch_one(
        cur,
        f"select * from assurance.assessments where id = %s {'for update' if write else ''}",
        (assessment_id,),
    )
    if row is None:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Assessment not found.", status_code=404)
    is_staff = actor.has_perm("assurance.assessment.read") or actor.has_perm("assurance.assessment.review") or actor.has_role("security_analyst", "platform_admin")
    allowed_org = ORG_ASSESSMENT_ROLES if not write else {"owner", "admin", "assessment_contact", "analyst"}
    if not (is_staff or actor.has_org_role(row["organization_id"], allowed_org)):
        raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Not authorized for this assessment.", status_code=403)
    return row


class AssessmentCreate(BaseModel):
    organization_id: str
    assessment_profile_id: str | None = None
    product_name: str = Field(min_length=2, max_length=160)
    product_version: str = Field(default="1.0", min_length=1, max_length=60)
    scope_description: str = Field(min_length=10, max_length=8000)
    authorized_assets: list[str] = Field(min_length=1)
    excluded_assets: list[str] = Field(default_factory=list)
    authorization_reference: str | None = Field(default=None, max_length=120)


class AgentRegister(BaseModel):
    agent_identifier: str = Field(min_length=6, max_length=120)
    agent_version: str = Field(default="1.0.0", min_length=1, max_length=40)
    transport_mode: str = Field(default="offline_signed_package", pattern="^(offline_signed_package|outbound_mtls)$")
    mtls_fingerprint_sha256: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    certificate_reference: str | None = Field(default=None, max_length=200)
    capabilities: list[str] = Field(default_factory=lambda: ["http_probe", "tls_audit", "phishing_resilience"])


class PackageIssueIn(BaseModel):
    package_version: str = Field(default="1.0.0", min_length=1, max_length=40)
    valid_hours: int = Field(default=72, ge=1, le=720)


class MetricScoreIn(BaseModel):
    criterion_code: str = Field(pattern="^[A-Z0-9_]{2,60}$")
    metric_name: str = Field(pattern="^[a-z0-9_.]{2,80}$")
    metric_value: float = Field(ge=0.0, le=10.0)
    metric_unit: str = Field(default="score_10", max_length=40)
    evidence_reference: str | None = Field(default=None, max_length=200)


class ResultEnvelopeIn(BaseModel):
    agent_id: str
    scenario_package_id: str
    nonce: str = Field(min_length=8, max_length=160)
    sequence_number: int = Field(default=1, ge=1)
    package_digest: str = Field(pattern="^(sha256:)?[0-9a-f]{64}$")
    hmac_signature: str | None = None
    metrics: list[MetricScoreIn] = Field(min_length=1)


class ReviewIn(BaseModel):
    review_type: str = Field(default="independent", pattern="^(technical|methodology|independent)$")
    decision: str = Field(pattern="^(approve|request_remediation|reject|defer)$")
    notes: str = Field(min_length=5, max_length=8000)
    conflicts_declared: bool = False


class CertifyIn(BaseModel):
    decision: str = Field(pattern="^(approve|reject|defer|request_more_evidence)$")
    decision_reason: str = Field(min_length=10, max_length=4000)
    scope_summary: str = Field(min_length=10, max_length=2000)
    valid_days: int = Field(default=365, ge=30, le=1095)


class ConsentIn(BaseModel):
    status: str = Field(pattern="^(granted|declined|published|withdrawn)$")
    publication_scope: dict = Field(default_factory=lambda: {"show_score": True, "show_band": True, "show_product": True})
    consent_version: str = Field(default="1.0", max_length=20)


@router.get("/assurance/methodology")
def get_methodology():
    with service_context() as conn:
        meth = fetch_all(
            conn,
            "select id, version, methodology_name, status, effective_from from assurance.methodology_versions where status = 'active' order by effective_from desc",
        )
        criteria = fetch_all(
            conn,
            """
            select c.id, c.methodology_version_id, c.criterion_code, c.criterion_name,
                   c.weight, c.minimum_threshold, c.is_mandatory
            from assurance.assessment_criteria c
            join assurance.methodology_versions m on m.id = c.methodology_version_id
            where m.status = 'active'
            order by c.weight desc
            """,
        )
        profiles = fetch_all(
            conn,
            "select id, profile_name, industry_type, description, status from assurance.assessment_profiles order by created_at desc",
        )
    return {
        "data": {
            "methodologies": [
                {
                    "id": str(m["id"]),
                    "version": m["version"],
                    "methodology_name": m["methodology_name"],
                    "status": m["status"],
                }
                for m in meth
            ],
            "criteria": [
                {
                    "id": str(c["id"]),
                    "criterion_code": c["criterion_code"],
                    "criterion_name": c["criterion_name"],
                    "weight": float(c["weight"]),
                    "minimum_threshold": float(c["minimum_threshold"]) if c["minimum_threshold"] is not None else None,
                    "is_mandatory": c["is_mandatory"],
                }
                for c in criteria
            ],
            "profiles": [
                {
                    "id": str(p["id"]),
                    "profile_name": p["profile_name"],
                    "industry_type": p["industry_type"],
                    "description": p["description"],
                    "status": p["status"],
                }
                for p in profiles
            ],
        }
    }


@router.post("/assurance/assessments", status_code=201)
def create_assessment(
    payload: AssessmentCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(payload.organization_id, "organization_id")
    if not actor.has_org_role(oid, ORG_ASSESSMENT_ROLES):
        raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Organization member role required.", status_code=403)

    with service_context() as conn:
        cur = conn.cursor()
        org = fetch_one(cur, "select id, display_name from enterprise.organizations where id = %s", (oid,))
        if org is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Organization not found.", status_code=404)

        if payload.assessment_profile_id:
            pid = _parse_uuid(payload.assessment_profile_id, "assessment_profile_id")
            profile = fetch_one(cur, "select id from assurance.assessment_profiles where id = %s", (pid,))
        else:
            profile = fetch_one(cur, "select id from assurance.assessment_profiles order by created_at desc limit 1")
        if profile is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="No assessment profile configured.", status_code=404)

        meth = fetch_one(
            cur,
            "select id from assurance.methodology_versions where status = 'active' order by effective_from desc limit 1",
        )
        if meth is None:
            raise AppError(code=ErrorCodes.INTERNAL_ERROR, message="No active V-SEC methodology found.", status_code=500)

        assess_id = uuid.uuid4()
        cur.execute(
            """
            insert into assurance.assessments
                (id, organization_id, assessment_profile_id, methodology_version_id,
                 product_name, product_version, status, requested_by, started_at)
            values (%s, %s, %s, %s, %s, %s, 'scope_review', %s, now())
            returning id, status, created_at
            """,
            (
                assess_id,
                oid,
                profile["id"],
                meth["id"],
                payload.product_name.strip(),
                payload.product_version.strip(),
                actor.user_id,
            ),
        )
        row = cur.fetchone()
        import json
        cur.execute(
            """
            insert into assurance.assessment_scopes
                (assessment_id, scope_description, authorized_assets, excluded_assets, authorization_reference)
            values (%s, %s, %s, %s, %s)
            """,
            (
                assess_id,
                payload.scope_description.strip(),
                json.dumps(payload.authorized_assets),
                json.dumps(payload.excluded_assets),
                (payload.authorization_reference or f"AUTH-{str(assess_id)[:8].upper()}").strip(),
            ),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assessment.requested",
            organization_id=oid,
            resource_type="assessment",
            resource_id=assess_id,
            request_id=response_id,
            metadata={"product_name": payload.product_name.strip()},
        )
    return {
        "data": {
            "id": str(row[0]),
            "organization_id": str(oid),
            "product_name": payload.product_name.strip(),
            "product_version": payload.product_version.strip(),
            "status": row[1],
            "created_at": row[2].isoformat(),
        }
    }


@router.get("/assurance/assessments")
def list_assessments(
    organization_id: str | None = Query(default=None),
    actor: Actor = Depends(get_actor),
):
    is_staff = actor.has_perm("assurance.assessment.read") or actor.has_role("security_analyst", "platform_admin")
    org_ids = [m.organization_id for m in actor.memberships]
    filter_oid = _parse_uuid(organization_id, "organization_id") if organization_id else None
    with service_context() as conn:
        if is_staff and filter_oid is None:
            rows = fetch_all(
                conn,
                """
                select a.*, o.display_name as organization_name
                from assurance.assessments a
                join enterprise.organizations o on o.id = a.organization_id
                order by a.created_at desc
                limit 100
                """,
            )
        else:
            if filter_oid is not None and not is_staff and not actor.has_org_role(filter_oid, ORG_ASSESSMENT_ROLES | {"viewer"}):
                raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Not authorized for this organization.", status_code=403)
            rows = fetch_all(
                conn,
                """
                select a.*, o.display_name as organization_name
                from assurance.assessments a
                join enterprise.organizations o on o.id = a.organization_id
                where (%s::uuid is not null and a.organization_id = %s)
                   or (%s::uuid is null and %s::uuid[] is not null and a.organization_id = any(%s::uuid[]))
                order by a.created_at desc
                limit 100
                """,
                (filter_oid, filter_oid, filter_oid, org_ids or None, org_ids or None),
            )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "organization_id": str(r["organization_id"]),
                "organization_name": r["organization_name"],
                "product_name": r["product_name"],
                "product_version": r["product_version"],
                "status": r["status"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/assurance/assessments/{assessment_id}")
def get_assessment_detail(assessment_id: str, actor: Actor = Depends(get_actor)):
    aid = _parse_uuid(assessment_id, "assessment_id")
    with service_context() as conn:
        cur = conn.cursor()
        assess = _load_assessment_for_actor(cur, aid, actor)
        org = fetch_one(cur, "select display_name, verification_status from enterprise.organizations where id = %s", (assess["organization_id"],))
        scope = fetch_one(cur, "select * from assurance.assessment_scopes where assessment_id = %s order by created_at desc limit 1", (aid,))
        agents = fetch_all(cur, "select id, agent_identifier, agent_version, transport_mode, mtls_fingerprint_sha256, status, last_heartbeat_at from assurance.assessment_agents where assessment_id = %s order by created_at desc", (aid,))
        packages = fetch_all(cur, "select id, package_version, package_digest, hmac_signature, valid_from, expires_at, status from assurance.scenario_packages where assessment_id = %s order by created_at desc", (aid,))
        scores = fetch_all(cur, "select id, score, score_band, score_payload, calculated_at from assurance.score_snapshots where assessment_id = %s order by calculated_at desc", (aid,))
        reviews = fetch_all(cur, "select id, reviewer_id, review_type, decision, notes, conflicts_declared, created_at from assurance.assessment_reviews where assessment_id = %s order by created_at desc", (aid,))
        certs = fetch_all(cur, "select id, certification_reference, status, issued_at, expires_at, scope_summary from assurance.certifications where assessment_id = %s order by created_at desc", (aid,))
        consent = fetch_one(cur, "select status, publication_scope, consented_at, withdrawn_at from assurance.publication_consents where assessment_id = %s", (aid,))
    return {
        "data": {
            "id": str(assess["id"]),
            "organization_id": str(assess["organization_id"]),
            "organization_name": org["display_name"] if org else None,
            "product_name": assess["product_name"],
            "product_version": assess["product_version"],
            "status": assess["status"],
            "scope": {
                "scope_description": scope["scope_description"],
                "authorized_assets": scope["authorized_assets"],
                "excluded_assets": scope["excluded_assets"],
                "approved_at": scope["approved_at"].isoformat() if scope and scope["approved_at"] else None,
            } if scope else None,
            "agents": [
                {
                    "id": str(ag["id"]),
                    "agent_identifier": ag["agent_identifier"],
                    "agent_version": ag["agent_version"],
                    "transport_mode": ag["transport_mode"],
                    "mtls_fingerprint_sha256": ag["mtls_fingerprint_sha256"],
                    "status": ag["status"],
                    "last_heartbeat_at": ag["last_heartbeat_at"].isoformat() if ag["last_heartbeat_at"] else None,
                }
                for ag in agents
            ],
            "packages": [
                {
                    "id": str(pk["id"]),
                    "package_version": pk["package_version"],
                    "package_digest": pk["package_digest"],
                    "hmac_signature": pk["hmac_signature"],
                    "status": pk["status"],
                    "valid_from": pk["valid_from"].isoformat(),
                    "expires_at": pk["expires_at"].isoformat(),
                }
                for pk in packages
            ],
            "scores": [
                {
                    "id": str(sc["id"]),
                    "score": float(sc["score"]),
                    "score_band": sc["score_band"],
                    "payload": sc["score_payload"],
                    "calculated_at": sc["calculated_at"].isoformat(),
                }
                for sc in scores
            ],
            "reviews": [
                {
                    "id": str(rv["id"]),
                    "reviewer_id": str(rv["reviewer_id"]),
                    "review_type": rv["review_type"],
                    "decision": rv["decision"],
                    "notes": rv["notes"],
                    "conflicts_declared": rv["conflicts_declared"],
                    "created_at": rv["created_at"].isoformat(),
                }
                for rv in reviews
            ],
            "certifications": [
                {
                    "id": str(ct["id"]),
                    "certification_reference": ct["certification_reference"],
                    "status": ct["status"],
                    "issued_at": ct["issued_at"].isoformat(),
                    "expires_at": ct["expires_at"].isoformat(),
                    "scope_summary": ct["scope_summary"],
                }
                for ct in certs
            ],
            "publication_consent": {
                "status": consent["status"],
                "publication_scope": consent["publication_scope"],
                "consented_at": consent["consented_at"].isoformat() if consent["consented_at"] else None,
                "withdrawn_at": consent["withdrawn_at"].isoformat() if consent["withdrawn_at"] else None,
            } if consent else None,
        }
    }


@router.post("/assurance/assessments/{assessment_id}/approve-scope")
def approve_assessment_scope(
    assessment_id: str,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not (actor.has_perm("assurance.assessment.review") or actor.has_role("security_analyst", "platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Assurance reviewer permission required.", status_code=403)
    aid = _parse_uuid(assessment_id, "assessment_id")
    with service_context() as conn:
        cur = conn.cursor()
        assess = fetch_one(cur, "select * from assurance.assessments where id = %s for update", (aid,))
        if assess is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Assessment not found.", status_code=404)
        cur.execute(
            "update assurance.assessment_scopes set approved_by = %s, approved_at = now() where assessment_id = %s",
            (actor.user_id, aid),
        )
        cur.execute(
            "update assurance.assessments set status = 'approved_for_execution', updated_at = now() where id = %s",
            (aid,),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assessment.scope_approved",
            organization_id=assess["organization_id"],
            resource_type="assessment",
            resource_id=aid,
            request_id=response_id,
        )
    return {"data": {"id": str(aid), "status": "approved_for_execution"}}


@router.post("/assurance/assessments/{assessment_id}/agents", status_code=201)
def register_assessment_agent(
    assessment_id: str,
    payload: AgentRegister,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    aid = _parse_uuid(assessment_id, "assessment_id")
    if payload.transport_mode == "outbound_mtls" and not payload.mtls_fingerprint_sha256:
        raise AppError(
            code=ErrorCodes.VALIDATION_ERROR,
            message="mtls_fingerprint_sha256 (64 lowercase hex chars) is required for outbound_mtls.",
            status_code=422,
        )
    with service_context() as conn:
        cur = conn.cursor()
        assess = _load_assessment_for_actor(cur, aid, actor, write=True)
        import json
        cur.execute(
            """
            insert into assurance.assessment_agents
                (assessment_id, organization_id, agent_identifier, agent_version,
                 certificate_reference, capabilities, status, transport_mode,
                 mtls_fingerprint_sha256, last_seen_at, last_heartbeat_at)
            values (%s, %s, %s, %s, %s, %s, 'active', %s, %s, now(), now())
            returning id, status, created_at
            """,
            (
                aid,
                assess["organization_id"],
                payload.agent_identifier.strip(),
                payload.agent_version.strip(),
                payload.certificate_reference,
                json.dumps(payload.capabilities),
                payload.transport_mode,
                payload.mtls_fingerprint_sha256,
            ),
        )
        row = cur.fetchone()
        if assess["status"] in ("approved_for_execution", "agent_setup"):
            cur.execute("update assurance.assessments set status = 'agent_verified', updated_at = now() where id = %s", (aid,))
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assurance.agent_registered",
            organization_id=assess["organization_id"],
            resource_type="assessment_agent",
            resource_id=row[0],
            request_id=response_id,
            metadata={"transport_mode": payload.transport_mode, "agent_identifier": payload.agent_identifier.strip()},
        )
    return {
        "data": {
            "id": str(row[0]),
            "assessment_id": str(aid),
            "agent_identifier": payload.agent_identifier.strip(),
            "transport_mode": payload.transport_mode,
            "status": row[1],
            "created_at": row[2].isoformat(),
        }
    }


@router.post("/assurance/agents/{agent_id}/heartbeat")
def agent_heartbeat(
    agent_id: str,
    x_agent_mtls_fingerprint: str | None = Header(default=None, alias="X-Agent-mTLS-Fingerprint"),
    actor: Actor = Depends(get_actor),
):
    ag_id = _parse_uuid(agent_id, "agent_id")
    with service_context() as conn:
        cur = conn.cursor()
        agent = fetch_one(cur, "select * from assurance.assessment_agents where id = %s for update", (ag_id,))
        if agent is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Agent not found.", status_code=404)
        if not (actor.has_org_role(agent["organization_id"], ORG_ASSESSMENT_ROLES) or actor.has_role("platform_admin", "security_analyst")):
            raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Not authorized for this agent.", status_code=403)
        if agent["transport_mode"] == "outbound_mtls" and x_agent_mtls_fingerprint:
            if x_agent_mtls_fingerprint.strip().lower() != (agent["mtls_fingerprint_sha256"] or "").lower():
                raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="mTLS client certificate fingerprint mismatch.", status_code=403)
        cur.execute(
            "update assurance.assessment_agents set last_heartbeat_at = now(), last_seen_at = now(), updated_at = now() where id = %s returning last_heartbeat_at",
            (ag_id,),
        )
        hb = cur.fetchone()[0]
        packages = fetch_all(
            cur,
            "select id, package_version, package_digest, hmac_signature, package_payload, expires_at from assurance.scenario_packages where assessment_id = %s and status = 'issued' and expires_at > now()",
            (agent["assessment_id"],),
        )
    return {
        "data": {
            "agent_id": str(ag_id),
            "status": agent["status"],
            "last_heartbeat_at": hb.isoformat(),
            "pending_packages": [
                {
                    "id": str(p["id"]),
                    "package_version": p["package_version"],
                    "package_digest": p["package_digest"],
                    "hmac_signature": p["hmac_signature"],
                    "package_payload": p["package_payload"],
                    "expires_at": p["expires_at"].isoformat(),
                }
                for p in packages
            ],
        }
    }


@router.post("/assurance/assessments/{assessment_id}/packages", status_code=201)
def issue_offline_package(
    assessment_id: str,
    payload: PackageIssueIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    aid = _parse_uuid(assessment_id, "assessment_id")
    with service_context() as conn:
        cur = conn.cursor()
        assess = _load_assessment_for_actor(cur, aid, actor, write=True)
        scope = fetch_one(cur, "select authorized_assets, approved_at from assurance.assessment_scopes where assessment_id = %s order by created_at desc limit 1", (aid,))
        if scope is None or scope["approved_at"] is None:
            raise AppError(code=ErrorCodes.INVALID_STATE_TRANSITION, message="Assessment scope must be approved before issuing packages.", status_code=409)
        criteria = fetch_all(
            cur,
            "select criterion_code, weight, minimum_threshold from assurance.assessment_criteria where methodology_version_id = %s",
            (assess["methodology_version_id"],),
        )
        valid_from = datetime.now(UTC)
        expires_at = valid_from + timedelta(hours=payload.valid_hours)
        package_payload = {
            "assessment_id": str(aid),
            "organization_id": str(assess["organization_id"]),
            "product_name": assess["product_name"],
            "product_version": assess["product_version"],
            "authorized_assets": scope["authorized_assets"],
            "criteria": [
                {"code": c["criterion_code"], "weight": float(c["weight"]), "minimum_threshold": float(c["minimum_threshold"]) if c["minimum_threshold"] else None}
                for c in criteria
            ],
            "valid_from": valid_from.isoformat(),
            "expires_at": expires_at.isoformat(),
        }
        pkg_digest, hmac_sig = compute_package_signature(package_payload)
        cur.execute(
            """
            insert into assurance.scenario_packages
                (assessment_id, package_version, package_digest, signature_reference,
                 hmac_signature, package_payload, valid_from, expires_at, status)
            values (%s, %s, %s, %s, %s, %s, %s, %s, 'issued')
            returning id
            """,
            (
                aid,
                payload.package_version,
                pkg_digest,
                f"hmac-sha256:{hmac_sig[:16]}",
                hmac_sig,
                canonical_json(package_payload),
                valid_from,
                expires_at,
            ),
        )
        pkg_id = cur.fetchone()[0]
        cur.execute(
            "update assurance.assessments set status = 'assessment_scheduled', updated_at = now() where id = %s",
            (aid,),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assurance.package_issued",
            organization_id=assess["organization_id"],
            resource_type="scenario_package",
            resource_id=pkg_id,
            request_id=response_id,
            metadata={"package_digest": pkg_digest},
        )
    return {
        "data": {
            "id": str(pkg_id),
            "assessment_id": str(aid),
            "package_digest": pkg_digest,
            "hmac_signature": hmac_sig,
            "package_payload": package_payload,
            "valid_from": valid_from.isoformat(),
            "expires_at": expires_at.isoformat(),
            "status": "issued",
        }
    }


@router.post("/assurance/assessments/{assessment_id}/results", status_code=201)
def ingest_assessment_results(
    assessment_id: str,
    payload: ResultEnvelopeIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    aid = _parse_uuid(assessment_id, "assessment_id")
    ag_id = _parse_uuid(payload.agent_id, "agent_id")
    pkg_id = _parse_uuid(payload.scenario_package_id, "scenario_package_id")

    with service_context() as conn:
        cur = conn.cursor()
        assess = _load_assessment_for_actor(cur, aid, actor, write=True)
        agent = fetch_one(cur, "select id, status, organization_id from assurance.assessment_agents where id = %s and assessment_id = %s", (ag_id, aid))
        if agent is None or agent["status"] == "revoked":
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Active agent not found for assessment.", status_code=404)
        pkg = fetch_one(cur, "select id, package_digest, expires_at, status from assurance.scenario_packages where id = %s and assessment_id = %s", (pkg_id, aid))
        if pkg is None or pkg["status"] in ("revoked", "expired"):
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Valid scenario package not found.", status_code=404)
        if pkg["expires_at"] <= datetime.now(UTC):
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Scenario package has expired.", status_code=409)

        clean_digest = payload.package_digest.removeprefix("sha256:")
        if clean_digest != pkg["package_digest"]:
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="package_digest does not match issued package.", status_code=422)

        # Replay protection via assurance.agent_nonces
        cur.execute(
            """
            insert into assurance.agent_nonces (agent_id, nonce, expires_at)
            values (%s, %s, %s)
            on conflict (agent_id, nonce) do nothing
            returning id
            """,
            (ag_id, payload.nonce.strip(), datetime.now(UTC) + timedelta(days=7)),
        )
        if cur.fetchone() is None:
            raise AppError(code=ErrorCodes.DUPLICATE_REQUEST, message="Nonce replay detected: envelope rejected.", status_code=409)

        result_digest = hashlib.sha256(
            canonical_json([m.model_dump() for m in payload.metrics]).encode()
        ).hexdigest()
        if payload.hmac_signature:
            if not verify_envelope_signature(clean_digest, result_digest, payload.nonce.strip(), payload.sequence_number, payload.hmac_signature):
                raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Envelope HMAC signature verification failed.", status_code=403)

        run_row = fetch_one(cur, "select coalesce(max(run_number), 0) + 1 as next_num from assurance.assessment_runs where assessment_id = %s", (aid,))
        next_num = int(run_row["next_num"]) if run_row else 1
        cur.execute(
            """
            insert into assurance.assessment_runs
                (assessment_id, agent_id, scenario_package_id, run_number, nonce_reference, status, started_at, completed_at)
            values (%s, %s, %s, %s, %s, 'completed', now(), now())
            returning id
            """,
            (aid, ag_id, pkg_id, next_num, payload.nonce.strip()),
        )
        run_id = cur.fetchone()[0]
        cur.execute(
            """
            insert into assurance.result_envelopes
                (assessment_run_id, agent_id, package_digest, result_digest,
                 signature_reference, protocol_version, sequence_number, validation_status)
            values (%s, %s, %s, %s, %s, 'vsec-1.0', %s, 'valid')
            returning id
            """,
            (run_id, ag_id, clean_digest, result_digest, payload.hmac_signature or "org-session-signed", payload.sequence_number),
        )
        env_id = cur.fetchone()[0]

        criteria = fetch_all(
            cur,
            "select id, criterion_code from assurance.assessment_criteria where methodology_version_id = %s",
            (assess["methodology_version_id"],),
        )
        crit_map = {c["criterion_code"]: c["id"] for c in criteria}
        for m in payload.metrics:
            cid = crit_map.get(m.criterion_code)
            if cid is None:
                raise AppError(code=ErrorCodes.VALIDATION_ERROR, message=f"Unknown criterion_code: {m.criterion_code}", status_code=422)
            cur.execute(
                """
                insert into assurance.assessment_metrics
                    (assessment_run_id, criterion_id, metric_name, metric_value, metric_unit, evidence_reference)
                values (%s, %s, %s, %s, %s, %s)
                """,
                (run_id, cid, m.metric_name, m.metric_value, m.metric_unit, m.evidence_reference),
            )

        snapshot = calculate_vsec_score(cur, assessment_id=aid, methodology_version_id=assess["methodology_version_id"])
        cur.execute("update assurance.assessments set status = 'review_pending', updated_at = now() where id = %s", (aid,))
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assurance.envelope_received",
            organization_id=assess["organization_id"],
            resource_type="result_envelope",
            resource_id=env_id,
            request_id=response_id,
            metadata={"run_number": next_num, "result_digest": result_digest},
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="system",
            action="assurance.scored",
            organization_id=assess["organization_id"],
            resource_type="score_snapshot",
            resource_id=uuid.UUID(snapshot["id"]),
            request_id=response_id,
            metadata={"score": snapshot["score"], "score_band": snapshot["score_band"]},
        )
    return {
        "data": {
            "run_id": str(run_id),
            "envelope_id": str(env_id),
            "validation_status": "valid",
            "score_snapshot": snapshot,
            "assessment_status": "review_pending",
        }
    }


@router.post("/assurance/assessments/{assessment_id}/reviews", status_code=201)
def review_assessment(
    assessment_id: str,
    payload: ReviewIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not (actor.has_perm("assurance.assessment.review") or actor.has_role("security_analyst", "platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Independent assurance reviewer role required.", status_code=403)
    aid = _parse_uuid(assessment_id, "assessment_id")
    with service_context() as conn:
        cur = conn.cursor()
        assess = fetch_one(cur, "select * from assurance.assessments where id = %s for update", (aid,))
        if assess is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Assessment not found.", status_code=404)
        if assess["requested_by"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Requester cannot conduct independent review.", status_code=403)
        if payload.conflicts_declared and payload.decision == "approve":
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Reviewer with declared conflict cannot approve.", status_code=403)
        cur.execute(
            """
            insert into assurance.assessment_reviews
                (assessment_id, reviewer_id, review_type, decision, notes, conflicts_declared)
            values (%s, %s, %s, %s, %s, %s)
            returning id, created_at
            """,
            (aid, actor.user_id, payload.review_type, payload.decision, payload.notes.strip(), payload.conflicts_declared),
        )
        row = cur.fetchone()
        next_status = "decision_pending" if payload.decision == "approve" else ("remediation_required" if payload.decision == "request_remediation" else "suspended")
        cur.execute("update assurance.assessments set status = %s, updated_at = now() where id = %s", (next_status, aid))
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assurance.reviewed",
            organization_id=assess["organization_id"],
            resource_type="assessment_review",
            resource_id=row[0],
            request_id=response_id,
            metadata={"review_type": payload.review_type, "decision": payload.decision},
        )
    return {"data": {"id": str(row[0]), "assessment_status": next_status, "decision": payload.decision}}


@router.post("/assurance/assessments/{assessment_id}/certify", status_code=201)
def decide_certification(
    assessment_id: str,
    payload: CertifyIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Human-approved certification decision (requires independent review before approval)."""
    if not (actor.has_perm("assurance.certification.approve") or actor.has_role("platform_admin")):
        raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Certification authority permission required.", status_code=403)
    aid = _parse_uuid(assessment_id, "assessment_id")
    with service_context() as conn:
        cur = conn.cursor()
        assess = fetch_one(cur, "select * from assurance.assessments where id = %s for update", (aid,))
        if assess is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Assessment not found.", status_code=404)
        if assess["requested_by"] == actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Conflict of interest: requester cannot certify.", status_code=403)

        cert_data = None
        if payload.decision == "approve":
            indep = fetch_one(
                cur,
                "select id from assurance.assessment_reviews where assessment_id = %s and decision = 'approve' and conflicts_declared = false order by created_at desc limit 1",
                (aid,),
            )
            if indep is None:
                raise AppError(
                    code=ErrorCodes.INVALID_STATE_TRANSITION,
                    message="An approved review without conflicts is required before certification.",
                    status_code=409,
                )
            snap = fetch_one(
                cur,
                "select id, score, score_band from assurance.score_snapshots where assessment_id = %s order by calculated_at desc limit 1",
                (aid,),
            )
            if snap is None:
                raise AppError(code=ErrorCodes.INVALID_STATE_TRANSITION, message="Assessment has not been scored.", status_code=409)

            cert_ref = next_certificate_reference(cur)
            issued_at = datetime.now(UTC)
            expires_at = issued_at + timedelta(days=payload.valid_days)
            cur.execute(
                """
                insert into assurance.certifications
                    (assessment_id, organization_id, certification_reference, product_name,
                     scope_summary, issued_at, expires_at, status)
                values (%s, %s, %s, %s, %s, %s, %s, 'active')
                returning id
                """,
                (aid, assess["organization_id"], cert_ref, assess["product_name"], payload.scope_summary.strip(), issued_at, expires_at),
            )
            cert_id = cur.fetchone()[0]
            cur.execute(
                """
                insert into assurance.certification_events (certification_id, event_type, actor, reason)
                values (%s, 'issued', %s, %s)
                """,
                (cert_id, actor.user_id, payload.decision_reason.strip()),
            )
            existing_consent = fetch_one(
                cur,
                "select id from assurance.publication_consents where assessment_id = %s",
                (aid,),
            )
            if existing_consent is None:
                cur.execute(
                    """
                    insert into assurance.publication_consents
                        (assessment_id, organization_id, status, publication_scope)
                    values (%s, %s, 'not_requested', '{}'::jsonb)
                    """,
                    (aid, assess["organization_id"]),
                )
            cert_data = {
                "id": str(cert_id),
                "certification_reference": cert_ref,
                "status": "active",
                "issued_at": issued_at.isoformat(),
                "expires_at": expires_at.isoformat(),
            }
            cur.execute("update assurance.assessments set status = 'completed', completed_at = now(), updated_at = now() where id = %s", (aid,))
        else:
            next_status = "remediation_required" if payload.decision == "request_more_evidence" else "suspended"
            cur.execute("update assurance.assessments set status = %s, updated_at = now() where id = %s", (next_status, aid))

        cur.execute(
            """
            insert into assurance.certification_decisions
                (assessment_id, decision, decision_reason, decision_reference, created_by)
            values (%s, %s, %s, %s, %s)
            returning id
            """,
            (aid, payload.decision, payload.decision_reason.strip(), cert_data["certification_reference"] if cert_data else None, actor.user_id),
        )
        dec_id = cur.fetchone()[0]
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assurance.certification_decided",
            organization_id=assess["organization_id"],
            resource_type="certification_decision",
            resource_id=dec_id,
            request_id=response_id,
            metadata={"decision": payload.decision, "certification_reference": cert_data["certification_reference"] if cert_data else None},
        )
        write_outbox(
            cur,
            event_type="assurance.certification_decided",
            aggregate_type="assessment",
            aggregate_id=aid,
            payload={"decision": payload.decision},
        )
    return {"data": {"decision_id": str(dec_id), "decision": payload.decision, "certification": cert_data}}


@router.patch("/assurance/assessments/{assessment_id}/consent")
def update_publication_consent(
    assessment_id: str,
    payload: ConsentIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    aid = _parse_uuid(assessment_id, "assessment_id")
    with service_context() as conn:
        cur = conn.cursor()
        assess = fetch_one(cur, "select * from assurance.assessments where id = %s", (aid,))
        if assess is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Assessment not found.", status_code=404)
        if not actor.has_org_role(assess["organization_id"], ORG_ROLES_MANAGE):
            raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Organization owner or admin must manage publication consent.", status_code=403)
        import json
        existing_consent = fetch_one(
            cur,
            "select id, consented_at from assurance.publication_consents where assessment_id = %s order by created_at desc limit 1 for update",
            (aid,),
        )
        if payload.status in ("granted", "published"):
            if existing_consent is None:
                cur.execute(
                    """
                    insert into assurance.publication_consents
                        (assessment_id, organization_id, consented_by, publication_scope, consent_version, status, consented_at, withdrawn_at)
                    values (%s, %s, %s, %s, %s, %s, now(), null)
                    returning status, consented_at
                    """,
                    (aid, assess["organization_id"], actor.user_id, json.dumps(payload.publication_scope), payload.consent_version, payload.status),
                )
            else:
                cur.execute(
                    """
                    update assurance.publication_consents
                    set consented_by = %s,
                        publication_scope = %s,
                        consent_version = %s,
                        status = %s,
                        consented_at = coalesce(consented_at, now()),
                        withdrawn_at = null,
                        updated_at = now()
                    where id = %s
                    returning status, consented_at
                    """,
                    (actor.user_id, json.dumps(payload.publication_scope), payload.consent_version, payload.status, existing_consent["id"]),
                )
        elif payload.status == "withdrawn":
            if existing_consent is None:
                cur.execute(
                    """
                    insert into assurance.publication_consents
                        (assessment_id, organization_id, consented_by, publication_scope, consent_version, status, consented_at, withdrawn_at)
                    values (%s, %s, %s, '{}'::jsonb, %s, 'withdrawn', null, now())
                    returning status, withdrawn_at
                    """,
                    (aid, assess["organization_id"], actor.user_id, payload.consent_version),
                )
            else:
                cur.execute(
                    """
                    update assurance.publication_consents
                    set status = 'withdrawn',
                        consented_at = null,
                        withdrawn_at = now(),
                        updated_at = now()
                    where id = %s
                    returning status, withdrawn_at
                    """,
                    (existing_consent["id"],),
                )
        else:
            if existing_consent is None:
                cur.execute(
                    """
                    insert into assurance.publication_consents
                        (assessment_id, organization_id, consented_by, publication_scope, consent_version, status, consented_at, withdrawn_at)
                    values (%s, %s, %s, '{}'::jsonb, %s, %s, null, null)
                    returning status, consented_at
                    """,
                    (aid, assess["organization_id"], actor.user_id, payload.consent_version, payload.status),
                )
            else:
                cur.execute(
                    """
                    update assurance.publication_consents
                    set status = %s,
                        consented_at = null,
                        withdrawn_at = null,
                        updated_at = now()
                    where id = %s
                    returning status, consented_at
                    """,
                    (payload.status, existing_consent["id"]),
                )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="assurance.consent_updated",
            organization_id=assess["organization_id"],
            resource_type="assessment",
            resource_id=aid,
            request_id=response_id,
            metadata={"consent_status": payload.status},
        )
    return {"data": {"assessment_id": str(aid), "consent_status": row[0]}}


@router.get("/certifications")
def list_public_certifications(limit: int = Query(default=50, ge=1, le=100)):
    """Public verifier: lists ONLY explicitly consented certifications."""
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select c.id, c.certification_reference, c.product_name, c.scope_summary,
                   c.status, c.issued_at, c.expires_at, o.display_name as organization_name,
                   o.website, pc.publication_scope,
                   ss.score, ss.score_band
            from assurance.certifications c
            join enterprise.organizations o on o.id = c.organization_id
            join assurance.publication_consents pc on pc.assessment_id = c.assessment_id
            left join lateral (
                select score, score_band
                from assurance.score_snapshots
                where assessment_id = c.assessment_id
                order by calculated_at desc
                limit 1
            ) ss on true
            where pc.status in ('granted', 'published')
            order by c.issued_at desc
            limit %s
            """,
            (limit,),
        )
    out = []
    for r in rows:
        scope = r["publication_scope"] or {}
        item = {
            "id": str(r["id"]),
            "certification_reference": r["certification_reference"],
            "organization_name": r["organization_name"],
            "website": r["website"],
            "product_name": r["product_name"],
            "scope_summary": r["scope_summary"],
            "status": r["status"],
            "issued_at": r["issued_at"].isoformat(),
            "expires_at": r["expires_at"].isoformat(),
        }
        if scope.get("show_score", True) and r["score"] is not None:
            item["vsec_score"] = float(r["score"])
        if scope.get("show_band", True) and r["score_band"] is not None:
            item["score_band"] = r["score_band"]
        out.append(item)
    return {"data": out}


@router.get("/certifications/{certificate_ref}")
def verify_public_certificate(certificate_ref: str):
    """Public verifier lookup by VSC-XXXXXX reference or UUID (respecting explicit consent)."""
    with service_context() as conn:
        cond = "c.certification_reference = %s"
        arg = certificate_ref.strip().upper()
        try:
            uuid.UUID(certificate_ref)
            cond = "c.id = %s"
            arg = certificate_ref
        except ValueError:
            pass
        r = fetch_one(
            conn,
            f"""
            select c.*, o.display_name as organization_name, o.website,
                   pc.status as consent_status, pc.publication_scope,
                   ss.score, ss.score_band
            from assurance.certifications c
            join enterprise.organizations o on o.id = c.organization_id
            left join assurance.publication_consents pc on pc.assessment_id = c.assessment_id
            left join lateral (
                select score, score_band
                from assurance.score_snapshots
                where assessment_id = c.assessment_id
                order by calculated_at desc
                limit 1
            ) ss on true
            where {cond}
            """,
            (arg,),
        )
    if r is None or r["consent_status"] not in ("granted", "published"):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Public certification not found.", status_code=404)
    scope = r["publication_scope"] or {}
    return {
        "data": {
            "id": str(r["id"]),
            "certification_reference": r["certification_reference"],
            "organization_name": r["organization_name"],
            "website": r["website"],
            "product_name": r["product_name"],
            "scope_summary": r["scope_summary"],
            "status": r["status"],
            "issued_at": r["issued_at"].isoformat(),
            "expires_at": r["expires_at"].isoformat(),
            "vsec_score": float(r["score"]) if scope.get("show_score", True) and r["score"] is not None else None,
            "score_band": r["score_band"] if scope.get("show_band", True) else None,
        }
    }
