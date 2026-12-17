"""Background transactional outbox & notification delivery worker."""

from __future__ import annotations

import logging
import uuid

from app.core.database import fetch_all, fetch_one, service_context

logger = logging.getLogger("vsuraksha.worker")


def process_outbox_once(limit: int = 50) -> dict:
    """Drain pending/retry transactional_outbox events and deliver persisted notifications."""
    processed = 0
    notifications_created = 0
    dead_lettered = 0

    with service_context() as conn:
        cur = conn.cursor()
        events = fetch_all(
            cur,
            """
            select id, event_type, aggregate_type, aggregate_id, payload, attempt_count
            from audit.transactional_outbox
            where status in ('pending', 'retry_scheduled')
            order by created_at asc
            limit %s
            for update skip locked
            """,
            (limit,),
        )
        for ev in events:
            ev_id = ev["id"]
            ev_type = str(ev["event_type"] or "platform.event")[:80]
            agg_id = ev["aggregate_id"]
            payload = ev["payload"] or {}
            cur.execute("savepoint sp_outbox_ev")
            try:
                recipient_id = None
                title = f"Platform update: {ev_type}"
                body = f"Event {ev_type} processed for {ev['aggregate_type']} {str(agg_id)[:8]}."

                if ev["aggregate_type"] == "report" and agg_id:
                    rep = fetch_one(
                        cur,
                        "select reporter_user_id, title from network.reports where id = %s",
                        (agg_id,),
                    )
                    if rep and rep["reporter_user_id"]:
                        recipient_id = rep["reporter_user_id"]
                        title = f"Report update: {ev_type}"
                        body = f"Your report '{rep['title']}' recorded event {ev_type}."
                elif ev["aggregate_type"] == "simulation_run" and agg_id:
                    run = fetch_one(
                        cur,
                        "select started_by from lab.simulation_runs where id = %s",
                        (agg_id,),
                    )
                    if run and run["started_by"]:
                        recipient_id = run["started_by"]
                        title = "Simulation completed"
                        body = f"Simulation score: {payload.get('containment_score', 'measured')}%"

                if recipient_id:
                    cur.execute(
                        """
                        insert into network.notifications
                            (id, recipient_user_id, notification_type, title, body,
                             resource_type, resource_id, is_read)
                        values (%s, %s, %s, %s, %s, %s, %s, false)
                        """,
                        (
                            uuid.uuid4(),
                            recipient_id,
                            ev_type,
                            title[:200],
                            body[:1000],
                            ev["aggregate_type"],
                            agg_id,
                        ),
                    )
                    notifications_created += 1

                cur.execute(
                    """
                    update audit.transactional_outbox
                    set status = 'delivered', published_at = now(), attempt_count = attempt_count + 1
                    where id = %s
                    """,
                    (ev_id,),
                )
                cur.execute("release savepoint sp_outbox_ev")
                processed += 1
            except Exception as exc:  # noqa: BLE001
                cur.execute("rollback to savepoint sp_outbox_ev")
                next_attempts = int(ev.get("attempt_count") or 0) + 1
                next_status = "dead_letter" if next_attempts >= 5 else "retry_scheduled"
                if next_status == "dead_letter":
                    dead_lettered += 1
                cur.execute(
                    """
                    update audit.transactional_outbox
                    set status = %s,
                        attempt_count = %s,
                        last_error = %s
                    where id = %s
                    """,
                    (next_status, next_attempts, str(exc)[:500], ev_id),
                )
                logger.warning("worker.outbox_event_failed id=%s error=%s", ev_id, exc)

    return {
        "processed": processed,
        "notifications_created": notifications_created,
        "dead_lettered": dead_lettered,
    }


def get_outbox_stats() -> dict:
    with service_context() as conn:
        row = fetch_one(
            conn,
            """
            select
                count(*) filter (where status = 'pending') as pending,
                count(*) filter (where status = 'delivered') as delivered,
                count(*) filter (where status = 'retry_scheduled') as retry_scheduled,
                count(*) filter (where status = 'dead_letter') as dead_letter,
                count(*) filter (where last_error is not null) as with_errors
            from audit.transactional_outbox
            """,
        )
    return row or {"pending": 0, "delivered": 0, "retry_scheduled": 0, "dead_letter": 0, "with_errors": 0}


if __name__ == "__main__":
    print(process_outbox_once(100))
