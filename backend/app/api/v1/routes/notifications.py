"""In-app notification endpoints (user-scoped via RLS)."""

import uuid

from fastapi import APIRouter, Depends, Request

from app.api.dependencies import get_actor, user_db
from app.core.database import fetch_all, fetch_one
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    request: Request,
    unread_only: bool = False,
    actor: Actor = Depends(get_actor),
):
    with user_db(request) as conn:
        unread_filter = "and is_read = false" if unread_only else ""
        rows = fetch_all(
            conn,
            f"""
            select id, notification_type, title, body, resource_type, resource_id,
                   organization_id, is_read, read_at, created_at
            from network.notifications
            where recipient_user_id = %s {unread_filter}
            order by created_at desc
            limit 50
            """,
            (actor.user_id,),
        )
        unread_row = fetch_one(
            conn,
            "select count(*) as c from network.notifications"
            " where recipient_user_id = %s and is_read = false",
            (actor.user_id,),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "notification_type": r["notification_type"],
                "title": r["title"],
                "body": r["body"],
                "resource_type": r["resource_type"],
                "resource_id": str(r["resource_id"]) if r["resource_id"] else None,
                "organization_id": str(r["organization_id"]) if r["organization_id"] else None,
                "is_read": bool(r["is_read"]),
                "read_at": r["read_at"].isoformat() if r["read_at"] else None,
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ],
        "meta": {"unread_count": unread_row["c"] if unread_row else 0},
    }


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    request: Request,
    actor: Actor = Depends(get_actor),
):
    try:
        nid = uuid.UUID(notification_id)
    except (ValueError, TypeError) as exc:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message="Notification not found.",
            status_code=404,
        ) from exc

    with user_db(request) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            update network.notifications
            set is_read = true, read_at = coalesce(read_at, now())
            where id = %s and recipient_user_id = %s
            returning id, is_read
            """,
            (nid, actor.user_id),
        )
        row = cur.fetchone()
    if row is None:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message="Notification not found.",
            status_code=404,
        )
    return {"data": {"id": str(row[0]), "is_read": bool(row[1])}}


@router.post("/read-all")
def mark_all_notifications_read(
    request: Request,
    actor: Actor = Depends(get_actor),
):
    with user_db(request) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            update network.notifications
            set is_read = true, read_at = now()
            where recipient_user_id = %s and is_read = false
            """,
            (actor.user_id,),
        )
        count = cur.rowcount
    return {"data": {"marked_read": count}}
