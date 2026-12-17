"""Network collaboration & researcher attribution routes."""

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, load_actor, require
from app.core.security import verify_access_token
from app.services.audit import write_audit

router = APIRouter(prefix="/network", tags=["network"])


class CollaborationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    threat_id: str | None = None
    report_id: str | None = None
    contribution_type: str = Field(
        pattern="^(indicator_context|campaign_link|mitigation_note|evidence_verification|peer_review)$"
    )
    title: str = Field(min_length=4, max_length=200)
    body: str = Field(min_length=10, max_length=8000)


class CollaborationModeration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(pattern="^(approve|reject)$")
    publish_publicly: bool = False


@router.get("/researchers/{username}")
def get_researcher_profile(username: str, request: Request):
    """Public researcher profile with verified collaboration and solution counts."""
    with service_context() as conn:
        profile = fetch_one(
            conn,
            "select id, display_name, username, bio, created_at from identity.profiles"
            " where username = %s and account_status = 'active'",
            (username,),
        )
        if profile is None:
            raise AppError(
                code=ErrorCodes.RESOURCE_NOT_FOUND,
                message="Researcher not found.",
                status_code=404,
            )
        sols = fetch_all(
            conn,
            """
            select id, solution_ref, title, category, published_at
            from network.scam_solutions
            where submitted_by = %s
              and verification_status = 'verified'
              and publication_status = 'published'
            order by published_at desc nulls last, created_at desc
            limit 10
            """,
            (profile["id"],),
        )
        sol_row = fetch_one(
            conn,
            """
            select count(*) as c
            from network.scam_solutions
            where submitted_by = %s
              and verification_status = 'verified'
              and publication_status = 'published'
            """,
            (profile["id"],),
        )
        collabs = fetch_all(
            conn,
            """
            select id, threat_id, contribution_type, title, created_at
            from network.researcher_collaborations
            where author_id = %s
              and moderation_status = 'approved'
              and visibility = 'public_sanitized'
            order by created_at desc
            limit 20
            """,
            (profile["id"],),
        )
    return {
        "data": {
            "id": str(profile["id"]),
            "username": profile["username"],
            "display_name": profile["display_name"],
            "bio": profile["bio"],
            "joined_at": profile["created_at"].isoformat(),
            "published_solutions_count": sol_row["c"] if sol_row else 0,
            "collaborations_count": len(collabs),
            "recent_solutions": [
                {
                    "id": str(s["id"]),
                    "solution_ref": s["solution_ref"],
                    "title": s["title"],
                    "category": s["category"],
                }
                for s in sols
            ],
            "collaborations": [
                {
                    "id": str(c["id"]),
                    "threat_id": str(c["threat_id"]) if c["threat_id"] else None,
                    "contribution_type": c["contribution_type"],
                    "title": c["title"],
                    "created_at": c["created_at"].isoformat(),
                }
                for c in collabs
            ],
        }
    }


def _optional_actor(request: Request) -> Actor | None:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return None
    try:
        claims = verify_access_token(auth[7:].strip())
        with service_context() as conn:
            return load_actor(conn, claims.subject)
    except Exception:
        return None


@router.get("/collaborations")
def list_collaborations(
    request: Request,
    threat_id: str | None = None,
):
    """List approved public collaborations (plus caller's own submissions when signed in)."""
    actor = _optional_actor(request)
    if actor is not None:
        where = ["(c.moderation_status = 'approved' or c.author_id = %s)"]
        params: list = [actor.user_id]
    else:
        where = ["(c.moderation_status = 'approved' and c.visibility = 'public_sanitized')"]
        params = []
    if threat_id:
        where.append("c.threat_id = %s")
        params.append(uuid.UUID(threat_id))
    with service_context() as conn:
        rows = fetch_all(
            conn,
            f"""
            select c.id, c.threat_id, c.report_id, c.contribution_type, c.title, c.body,
                   c.visibility, c.moderation_status, c.created_at, p.display_name as author_name
            from network.researcher_collaborations c
            left join identity.profiles p on p.id = c.author_id
            where {' and '.join(where)}
            order by c.created_at desc
            limit 50
            """,
            params,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "threat_id": str(r["threat_id"]) if r["threat_id"] else None,
                "report_id": str(r["report_id"]) if r["report_id"] else None,
                "contribution_type": r["contribution_type"],
                "title": r["title"],
                "body": r["body"],
                "visibility": r["visibility"],
                "moderation_status": r["moderation_status"],
                "author_name": r["author_name"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/collaborations", status_code=201)
def submit_collaboration(
    payload: CollaborationCreate,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not payload.threat_id and not payload.report_id:
        raise AppError(
            code=ErrorCodes.VALIDATION_ERROR,
            message="Provide threat_id or report_id.",
            status_code=422,
        )
    cid = uuid.uuid4()
    tid = uuid.UUID(payload.threat_id) if payload.threat_id else None
    rid = uuid.UUID(payload.report_id) if payload.report_id else None

    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into network.researcher_collaborations
                (id, threat_id, report_id, author_id, contribution_type, title, body,
                 visibility, moderation_status)
            values (%s, %s, %s, %s, %s, %s, %s, 'researchers', 'pending')
            """,
            (cid, tid, rid, actor.user_id, payload.contribution_type, payload.title.strip(), payload.body.strip()),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="network.collaboration_submitted",
            resource_type="researcher_collaboration",
            resource_id=cid,
            request_id=response_id,
        )
    return {"data": {"id": str(cid), "moderation_status": "pending"}}


@router.post("/collaborations/{collab_id}/moderate")
def moderate_collaboration(
    collab_id: str,
    payload: CollaborationModeration,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    require(actor, "report.moderate")
    cid = uuid.UUID(collab_id)
    mod_status = "approved" if payload.decision == "approve" else "rejected"
    vis = "public_sanitized" if (mod_status == "approved" and payload.publish_publicly) else "researchers"
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            "update network.researcher_collaborations set moderation_status = %s, visibility = %s"
            " where id = %s returning id",
            (mod_status, vis, cid),
        )
        if cur.fetchone() is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Collaboration not found.", status_code=404)
    return {"data": {"id": collab_id, "moderation_status": mod_status, "visibility": vis}}
