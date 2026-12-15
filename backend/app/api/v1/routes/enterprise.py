"""Enterprise module: organizations, memberships, invites, private incidents, analytics & settings."""

import hashlib
import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_MANAGE, ORG_ROLES_WRITE, Actor
from app.services.audit import write_audit

router = APIRouter(prefix="/enterprise", tags=["enterprise"])

ALL_ORG_ROLES = {"owner", "admin", "analyst", "viewer", "assessment_contact"}


def _parse_uuid(val: str, name: str = "id") -> uuid.UUID:
    try:
        return uuid.UUID(str(val))
    except (ValueError, TypeError) as exc:
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message=f"Invalid {name}.", status_code=422) from exc


def _require_org_membership(actor: Actor, org_id: uuid.UUID, allowed_roles: set[str] = ALL_ORG_ROLES) -> None:
    if not actor.has_org_role(org_id, allowed_roles):
        raise AppError(
            code=ErrorCodes.TENANT_ACCESS_DENIED,
            message="Organization membership or sufficient tenant role required.",
            status_code=403,
        )


class OrgCreate(BaseModel):
    legal_name: str = Field(min_length=2, max_length=200)
    display_name: str = Field(min_length=2, max_length=120)
    registration_identifier: str | None = Field(default=None, max_length=120)
    country_code: str = Field(min_length=2, max_length=2, pattern="^[A-Za-z]{2}$")
    website: str = Field(pattern="^https?://.+")


class InviteCreate(BaseModel):
    invited_email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    membership_role: str = Field(pattern="^(admin|analyst|viewer|assessment_contact)$")
    expires_in_hours: int = Field(default=72, ge=1, le=720)


class InviteAccept(BaseModel):
    invite_token: str = Field(min_length=16, max_length=200)


class MemberUpdate(BaseModel):
    membership_role: str | None = Field(default=None, pattern="^(owner|admin|analyst|viewer|assessment_contact)$")
    membership_status: str | None = Field(default=None, pattern="^(active|suspended|removed)$")


class InternalIncidentCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=5, max_length=20000)
    incident_category: str = Field(pattern="^(phishing|impersonation|account_takeover|payment_fraud|data_exposure|malware|social_engineering|other)$")
    severity: str = Field(pattern="^(informational|low|medium|high|critical)$")
    occurred_at: datetime | None = None


class InternalIncidentUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(open|investigating|contained|resolved|closed)$")
    severity: str | None = Field(default=None, pattern="^(informational|low|medium|high|critical)$")
    description: str | None = Field(default=None, min_length=5, max_length=20000)


class SettingPut(BaseModel):
    setting_value: dict | list | str | int | bool


@router.post("/organizations", status_code=201)
def create_organization(
    payload: OrgCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    with service_context() as conn:
        cur = conn.cursor()
        org_id = uuid.uuid4()
        cur.execute(
            """
            insert into enterprise.organizations
                (id, legal_name, display_name, registration_identifier, country_code,
                 website, organization_status, verification_status, created_by)
            values (%s, %s, %s, %s, %s, %s, 'pending', 'not_started', %s)
            returning id, legal_name, display_name, country_code, website,
                      organization_status, verification_status, created_at
            """,
            (
                org_id,
                payload.legal_name.strip(),
                payload.display_name.strip(),
                payload.registration_identifier.strip() if payload.registration_identifier else None,
                payload.country_code.upper(),
                payload.website.strip(),
                actor.user_id,
            ),
        )
        row = cur.fetchone()
        cur.execute(
            """
            insert into enterprise.organization_members
                (organization_id, user_id, membership_role, membership_status, joined_at)
            values (%s, %s, 'owner', 'active', now())
            """,
            (org_id, actor.user_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="org.created",
            organization_id=org_id,
            resource_type="organization",
            resource_id=org_id,
            request_id=response_id,
            metadata={"display_name": row[2], "country_code": row[3]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "legal_name": row[1],
            "display_name": row[2],
            "country_code": row[3],
            "website": row[4],
            "organization_status": row[5],
            "verification_status": row[6],
            "membership_role": "owner",
            "created_at": row[7].isoformat(),
        }
    }


@router.get("/organizations")
def list_my_organizations(actor: Actor = Depends(get_actor)):
    with service_context() as conn:
        if actor.has_role("platform_admin"):
            rows = fetch_all(
                conn,
                """
                select o.*, om.membership_role
                from enterprise.organizations o
                left join enterprise.organization_members om
                  on om.organization_id = o.id and om.user_id = %s and om.membership_status = 'active'
                order by o.created_at desc
                limit 100
                """,
                (actor.user_id,),
            )
        else:
            rows = fetch_all(
                conn,
                """
                select o.*, om.membership_role
                from enterprise.organizations o
                join enterprise.organization_members om on om.organization_id = o.id
                where om.user_id = %s and om.membership_status = 'active'
                order by o.created_at desc
                """,
                (actor.user_id,),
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
                "membership_role": r["membership_role"] or ("platform_admin" if actor.has_role("platform_admin") else None),
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/organizations/{org_id}")
def get_organization(org_id: str, actor: Actor = Depends(get_actor)):
    oid = _parse_uuid(org_id, "org_id")
    if not actor.has_role("platform_admin"):
        _require_org_membership(actor, oid)
    with service_context() as conn:
        org = fetch_one(conn, "select * from enterprise.organizations where id = %s", (oid,))
        if org is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Organization not found.", status_code=404)
        counts = fetch_one(
            conn,
            """
            select
                (select count(*) from enterprise.organization_members where organization_id = %s and membership_status = 'active') as member_count,
                (select count(*) from enterprise.internal_incidents where organization_id = %s) as incident_count,
                (select count(*) from assurance.assessments where organization_id = %s) as assessment_count
            """,
            (oid, oid, oid),
        )
    return {
        "data": {
            "id": str(org["id"]),
            "legal_name": org["legal_name"],
            "display_name": org["display_name"],
            "registration_identifier": org["registration_identifier"],
            "country_code": org["country_code"],
            "website": org["website"],
            "organization_status": org["organization_status"],
            "verification_status": org["verification_status"],
            "created_at": org["created_at"].isoformat(),
            "counts": counts,
        }
    }


@router.get("/organizations/{org_id}/members")
def list_org_members(org_id: str, actor: Actor = Depends(get_actor)):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid)
    with service_context() as conn:
        members = fetch_all(
            conn,
            """
            select om.organization_id, om.user_id, om.membership_role, om.membership_status,
                   om.joined_at, om.created_at, p.display_name, p.username, p.account_status
            from enterprise.organization_members om
            left join identity.profiles p on p.id = om.user_id
            where om.organization_id = %s and om.membership_status <> 'removed'
            order by om.created_at asc
            """,
            (oid,),
        )
        invites = fetch_all(
            conn,
            """
            select id, invited_email, membership_role, status, expires_at, created_at
            from enterprise.organization_invites
            where organization_id = %s and status = 'pending'
            order by created_at desc
            """,
            (oid,),
        )
    return {
        "data": {
            "members": [
                {
                    "user_id": str(m["user_id"]),
                    "membership_role": m["membership_role"],
                    "membership_status": m["membership_status"],
                    "display_name": m["display_name"] or "Member",
                    "username": m["username"],
                    "account_status": m["account_status"],
                    "joined_at": m["joined_at"].isoformat() if m["joined_at"] else None,
                }
                for m in members
            ],
            "pending_invites": [
                {
                    "id": str(i["id"]),
                    "invited_email": i["invited_email"],
                    "membership_role": i["membership_role"],
                    "status": i["status"],
                    "expires_at": i["expires_at"].isoformat(),
                }
                for i in invites
            ],
        }
    }


@router.post("/organizations/{org_id}/invites", status_code=201)
def invite_org_member(
    org_id: str,
    payload: InviteCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid, ORG_ROLES_MANAGE)
    raw_token = f"vsk_inv_{secrets.token_urlsafe(24)}"
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    expires_at = datetime.now(UTC) + timedelta(hours=payload.expires_in_hours)
    with service_context() as conn:
        cur = conn.cursor()
        org = fetch_one(cur, "select id from enterprise.organizations where id = %s", (oid,))
        if org is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Organization not found.", status_code=404)
        cur.execute(
            """
            insert into enterprise.organization_invites
                (organization_id, invited_email, invited_by, invitation_token_hash,
                 membership_role, status, expires_at)
            values (%s, %s, %s, %s, %s, 'pending', %s)
            returning id, created_at
            """,
            (oid, payload.invited_email.strip().lower(), actor.user_id, token_hash, payload.membership_role, expires_at),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="org.member_invited",
            organization_id=oid,
            resource_type="organization_invite",
            resource_id=row[0],
            request_id=response_id,
            metadata={"membership_role": payload.membership_role},
        )
    return {
        "data": {
            "invite_id": str(row[0]),
            "organization_id": str(oid),
            "invited_email": payload.invited_email.strip().lower(),
            "membership_role": payload.membership_role,
            "expires_at": expires_at.isoformat(),
            "invite_token": raw_token,
        }
    }


@router.post("/invites/accept")
def accept_org_invite(
    payload: InviteAccept,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    token_hash = hashlib.sha256(payload.invite_token.strip().encode()).hexdigest()
    with service_context() as conn:
        cur = conn.cursor()
        inv = fetch_one(
            cur,
            """
            select id, organization_id, membership_role, status, expires_at
            from enterprise.organization_invites
            where invitation_token_hash = %s
            for update
            """,
            (token_hash,),
        )
        if inv is None or inv["status"] != "pending":
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Invite token invalid or already used.", status_code=404)
        if inv["expires_at"] <= datetime.now(UTC):
            cur.execute("update enterprise.organization_invites set status = 'expired' where id = %s", (inv["id"],))
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invite token expired.", status_code=410)

        cur.execute(
            """
            insert into enterprise.organization_members
                (organization_id, user_id, membership_role, membership_status, joined_at)
            values (%s, %s, %s, 'active', now())
            on conflict (organization_id, user_id) do update
              set membership_role = excluded.membership_role,
                  membership_status = 'active',
                  joined_at = coalesce(enterprise.organization_members.joined_at, now()),
                  updated_at = now()
            """,
            (inv["organization_id"], actor.user_id, inv["membership_role"]),
        )
        cur.execute(
            "update enterprise.organization_invites set status = 'accepted', accepted_at = now(), accepted_by = %s where id = %s",
            (actor.user_id, inv["id"]),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="org.member_role_changed",
            organization_id=inv["organization_id"],
            resource_type="organization_member",
            resource_id=actor.user_id,
            request_id=response_id,
            metadata={"joined_via_invite": str(inv["id"]), "role": inv["membership_role"]},
        )
    return {
        "data": {
            "organization_id": str(inv["organization_id"]),
            "membership_role": inv["membership_role"],
            "membership_status": "active",
        }
    }


@router.patch("/organizations/{org_id}/members/{member_user_id}")
def update_org_member(
    org_id: str,
    member_user_id: str,
    payload: MemberUpdate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(org_id, "org_id")
    uid = _parse_uuid(member_user_id, "member_user_id")
    _require_org_membership(actor, oid, ORG_ROLES_MANAGE)
    with service_context() as conn:
        cur = conn.cursor()
        member = fetch_one(
            cur,
            "select membership_role, membership_status from enterprise.organization_members where organization_id = %s and user_id = %s for update",
            (oid, uid),
        )
        if member is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Organization member not found.", status_code=404)
        new_role = payload.membership_role or member["membership_role"]
        new_status = payload.membership_status or member["membership_status"]
        if member["membership_role"] == "owner" and (new_role != "owner" or new_status != "active"):
            owners = fetch_one(
                cur,
                "select count(*) as c from enterprise.organization_members where organization_id = %s and membership_role = 'owner' and membership_status = 'active'",
                (oid,),
            )
            if owners and owners["c"] <= 1:
                raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Cannot demote or remove the last active owner.", status_code=409)

        cur.execute(
            """
            update enterprise.organization_members
            set membership_role = %s, membership_status = %s, updated_at = now()
            where organization_id = %s and user_id = %s
            returning membership_role, membership_status
            """,
            (new_role, new_status, oid, uid),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="org.member_removed" if new_status == "removed" else "org.member_role_changed",
            organization_id=oid,
            resource_type="organization_member",
            resource_id=uid,
            request_id=response_id,
            metadata={"membership_role": row[0], "membership_status": row[1]},
        )
    return {"data": {"organization_id": str(oid), "user_id": str(uid), "membership_role": row[0], "membership_status": row[1]}}


@router.delete("/organizations/{org_id}/members/{member_user_id}")
def remove_org_member(
    org_id: str,
    member_user_id: str,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    return update_org_member(
        org_id,
        member_user_id,
        MemberUpdate(membership_status="removed"),
        response_id=response_id,
        actor=actor,
    )


@router.get("/organizations/{org_id}/incidents")
def list_org_incidents(
    org_id: str,
    status: str | None = Query(default=None),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select id, organization_id, title, description, incident_category, severity,
                   status, occurred_at, created_by, created_at, updated_at
            from enterprise.internal_incidents
            where organization_id = %s and (%s is null or status = %s)
            order by created_at desc
            limit 100
            """,
            (oid, status, status),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "organization_id": str(r["organization_id"]),
                "title": r["title"],
                "description": r["description"],
                "incident_category": r["incident_category"],
                "severity": r["severity"],
                "status": r["status"],
                "occurred_at": r["occurred_at"].isoformat() if r["occurred_at"] else None,
                "created_at": r["created_at"].isoformat(),
                "updated_at": r["updated_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/organizations/{org_id}/incidents", status_code=201)
def create_org_incident(
    org_id: str,
    payload: InternalIncidentCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid, ORG_ROLES_WRITE)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into enterprise.internal_incidents
                (organization_id, title, description, incident_category, severity, status, occurred_at, created_by)
            values (%s, %s, %s, %s, %s, 'open', %s, %s)
            returning id, status, created_at
            """,
            (
                oid,
                payload.title.strip(),
                payload.description.strip(),
                payload.incident_category,
                payload.severity,
                payload.occurred_at,
                actor.user_id,
            ),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="enterprise.incident_created",
            organization_id=oid,
            resource_type="internal_incident",
            resource_id=row[0],
            request_id=response_id,
            metadata={"category": payload.incident_category, "severity": payload.severity},
        )
    return {
        "data": {
            "id": str(row[0]),
            "organization_id": str(oid),
            "title": payload.title.strip(),
            "incident_category": payload.incident_category,
            "severity": payload.severity,
            "status": row[1],
            "created_at": row[2].isoformat(),
        }
    }


@router.patch("/organizations/{org_id}/incidents/{incident_id}")
def update_org_incident(
    org_id: str,
    incident_id: str,
    payload: InternalIncidentUpdate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(org_id, "org_id")
    iid = _parse_uuid(incident_id, "incident_id")
    _require_org_membership(actor, oid, ORG_ROLES_WRITE)
    with service_context() as conn:
        cur = conn.cursor()
        inc = fetch_one(
            cur,
            "select id, status, severity, description from enterprise.internal_incidents where id = %s and organization_id = %s for update",
            (iid, oid),
        )
        if inc is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Incident not found.", status_code=404)
        cur.execute(
            """
            update enterprise.internal_incidents
            set status = %s, severity = %s, description = %s, updated_at = now()
            where id = %s
            returning id, status, severity, updated_at
            """,
            (
                payload.status or inc["status"],
                payload.severity or inc["severity"],
                payload.description.strip() if payload.description else inc["description"],
                iid,
            ),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="enterprise.incident_updated",
            organization_id=oid,
            resource_type="internal_incident",
            resource_id=iid,
            request_id=response_id,
            metadata={"status": row[1], "severity": row[2]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "organization_id": str(oid),
            "status": row[1],
            "severity": row[2],
            "updated_at": row[3].isoformat(),
        }
    }


@router.get("/organizations/{org_id}/analytics")
def get_org_analytics(org_id: str, actor: Actor = Depends(get_actor)):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid)
    with service_context() as conn:
        inc_by_status = fetch_all(
            conn,
            "select status, count(*) as c from enterprise.internal_incidents where organization_id = %s group by status",
            (oid,),
        )
        inc_by_sev = fetch_all(
            conn,
            "select severity, count(*) as c from enterprise.internal_incidents where organization_id = %s group by severity",
            (oid,),
        )
        exchange_stats = fetch_one(
            conn,
            """
            select
                count(*) filter (where ec.assigned_organization_id = %s) as assigned_cases,
                (select count(*) from network.organization_responses orr where orr.organization_id = %s) as official_responses,
                (select count(*) from network.scam_solutions ss where ss.organization_id = %s and ss.publication_status = 'published') as published_solutions
            from network.exchange_cases ec
            """,
            (oid, oid, oid),
        )
        sim_stats = fetch_one(
            conn,
            "select count(*) as total_runs, count(*) filter (where run_status = 'completed') as completed_runs from lab.simulation_runs where organization_id = %s",
            (oid,),
        )
        cert_stats = fetch_one(
            conn,
            "select count(*) as total_assessments, (select count(*) from assurance.certifications where organization_id = %s and status = 'active') as active_certifications from assurance.assessments where organization_id = %s",
            (oid, oid),
        )
    return {
        "data": {
            "organization_id": str(oid),
            "incidents_by_status": {r["status"]: r["c"] for r in inc_by_status},
            "incidents_by_severity": {r["severity"]: r["c"] for r in inc_by_sev},
            "exchange": exchange_stats,
            "simulations": sim_stats,
            "assurance": cert_stats,
        }
    }


@router.get("/organizations/{org_id}/settings")
def list_org_settings(org_id: str, actor: Actor = Depends(get_actor)):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid)
    with service_context() as conn:
        rows = fetch_all(
            conn,
            "select setting_key, setting_value, updated_at from enterprise.enterprise_settings where organization_id = %s order by setting_key asc",
            (oid,),
        )
    return {
        "data": [
            {"setting_key": r["setting_key"], "setting_value": r["setting_value"], "updated_at": r["updated_at"].isoformat()}
            for r in rows
        ]
    }


@router.put("/organizations/{org_id}/settings/{setting_key}")
def upsert_org_setting(
    org_id: str,
    setting_key: str,
    payload: SettingPut,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    oid = _parse_uuid(org_id, "org_id")
    _require_org_membership(actor, oid, ORG_ROLES_MANAGE)
    import re
    if not re.match(r"^[a-z_.]{2,80}$", setting_key):
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="setting_key must match ^[a-z_.]{2,80}$.", status_code=422)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into enterprise.enterprise_settings
                (organization_id, setting_key, setting_value, updated_by)
            values (%s, %s, %s, %s)
            on conflict (organization_id, setting_key) do update
              set setting_value = excluded.setting_value,
                  updated_by = excluded.updated_by,
                  updated_at = now()
            returning id, updated_at
            """,
            (oid, setting_key, json.dumps(payload.setting_value), actor.user_id),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="enterprise.setting_updated",
            organization_id=oid,
            resource_type="enterprise_setting",
            resource_id=row[0],
            request_id=response_id,
            metadata={"setting_key": setting_key},
        )
    return {
        "data": {
            "organization_id": str(oid),
            "setting_key": setting_key,
            "setting_value": payload.setting_value,
            "updated_at": row[1].isoformat(),
        }
    }
