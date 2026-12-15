"""Account routes (api-contract §9.1, DOC-14 §8.1 + M1 frontend compatibility)."""

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import get_actor, get_request_id, user_db
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor

router = APIRouter(tags=["me"])


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    bio: str | None = Field(default=None, max_length=500)
    preferred_locale: str | None = Field(default=None, pattern=r"^[a-z]{2}(?:-[A-Z]{2})?$")


def _load_profile_payload(conn, actor: Actor) -> dict:
    profile = fetch_one(
        conn,
        """
        select p.id, p.display_name, p.username, p.bio, p.account_status, p.preferred_locale,
               u.email
        from identity.profiles p
        left join auth.users u on u.id = p.id
        where p.id = %s
        """,
        (actor.user_id,),
    )
    return {
        "id": str(actor.user_id),
        "email": (profile or {}).get("email") or f"{actor.user_id}@example.test",
        "display_name": (profile or {}).get("display_name") or "Member",
        "username": (profile or {}).get("username"),
        "bio": (profile or {}).get("bio"),
        "preferred_locale": (profile or {}).get("preferred_locale") or "en",
        "account_status": actor.account_status,
        "email_verified": True,
        "roles": sorted(actor.global_roles),
        "permissions": sorted(actor.permissions),
        "organizations": [
            {
                "organization_id": str(m.organization_id),
                "membership_role": m.membership_role,
                "membership_status": m.membership_status,
            }
            for m in actor.memberships
        ],
    }


@router.get("/me")
def me(actor: Actor = Depends(get_actor), response_id: str = Depends(get_request_id)):
    """Current profile + safe permission summary (no role-management data)."""
    with service_context() as conn:
        data = _load_profile_payload(conn, actor)
    return {"data": data, "meta": {"request_id": response_id}}


@router.patch("/me")
def update_me(
    payload: ProfileUpdate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    fields, params = [], []
    if payload.display_name is not None:
        fields.append("display_name = %s")
        params.append(payload.display_name.strip())
    if payload.bio is not None:
        fields.append("bio = %s")
        params.append(payload.bio)
    if payload.preferred_locale is not None:
        fields.append("preferred_locale = %s")
        params.append(payload.preferred_locale[:2])
    if not fields:
        raise AppError(
            code=ErrorCodes.VALIDATION_ERROR,
            message="No fields to update.",
            status_code=422,
        )
    params.append(actor.user_id)

    with user_db(request) as conn:
        cur = conn.cursor()
        cur.execute(
            f"update identity.profiles set {', '.join(fields)} where id = %s returning id",
            params,
        )
        row = cur.fetchone()
    if row is None:
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Profile update denied.",
            status_code=403,
        )
    with service_context() as conn:
        data = _load_profile_payload(conn, actor)
    return {"data": {**data, "updated": True}, "meta": {"request_id": response_id}}


@router.get("/me/organizations")
def list_my_organizations(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """List active memberships in verified organizations (matches enterprise/Organizations.jsx)."""
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select o.id as organization_id, o.display_name, o.organization_status,
                   m.membership_role, m.joined_at
            from enterprise.organization_members m
            join enterprise.organizations o on o.id = m.organization_id
            where m.user_id = %s
              and m.membership_status = 'active'
              and o.organization_status = 'verified'
            order by o.display_name asc, o.id asc
            limit %s offset %s
            """,
            (actor.user_id, limit, offset),
        )
        total_row = fetch_one(
            conn,
            """
            select count(*) as total
            from enterprise.organization_members m
            join enterprise.organizations o on o.id = m.organization_id
            where m.user_id = %s
              and m.membership_status = 'active'
              and o.organization_status = 'verified'
            """,
            (actor.user_id,),
        )
    total = total_row["total"] if total_row else 0
    return {
        "data": [
            {
                "organization_id": str(r["organization_id"]),
                "display_name": r["display_name"],
                "organization_status": r["organization_status"],
                "membership_role": r["membership_role"],
                "joined_at": r["joined_at"].isoformat() if r["joined_at"] else None,
            }
            for r in rows
        ],
        "meta": {
            "request_id": response_id,
            "limit": limit,
            "offset": offset,
            "total": total,
            "has_more": offset + len(rows) < total,
        },
    }
