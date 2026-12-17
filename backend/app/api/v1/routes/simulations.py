"""Simulation orchestration, replay & authenticated live WebSocket routes."""

import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_WRITE, Actor, load_actor
from app.core.security import verify_access_token
from app.services.simulation_engine import (
    apply_command,
    can_access_run,
    complete_run,
    serialize_run_detail,
    start_run,
    ws_hub,
)

router = APIRouter(prefix="/simulations", tags=["simulations"])


def _is_uuid(val: str | None) -> bool:
    if not val:
        return False
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, TypeError):
        return False


class SimulationRunCreate(BaseModel):
    scenario_id: str
    run_type: str = Field(default="public_educational", pattern="^(public_educational|internal_detection|enterprise_defensive)$")
    organization_id: str | None = None
    team_mode: str = Field(default="blue", pattern="^(individual|red|blue|purple)$")


class SimulationFlagIn(BaseModel):
    flag: str = Field(min_length=4, max_length=120)
    objective_id: str = Field(default="obj-contain-lure", min_length=2, max_length=60)


class SimulationCommandIn(BaseModel):
    command_type: str = Field(pattern="^(pause|resume|step|cancel|exercise_action|snapshot|reset)$")
    reason: str | None = Field(default=None, max_length=500)
    action_name: str | None = Field(default=None, max_length=80)
    target_node_key: str | None = Field(default=None, max_length=80)
    snapshot_id: str | None = None


@router.get("/scenarios")
def list_simulation_scenarios():
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select id, scenario_key, scenario_version, scenario_type, title,
                   description, objective, difficulty, synthetic_data_only, data_classification
            from lab.scenarios
            where is_published = true and data_classification = 'public'
            order by created_at desc
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "scenario_key": r["scenario_key"],
                "scenario_version": r["scenario_version"],
                "scenario_type": r["scenario_type"],
                "title": r["title"],
                "description": r["description"],
                "objective": r["objective"],
                "difficulty": r["difficulty"],
                "synthetic_data_only": r["synthetic_data_only"],
            }
            for r in rows
        ]
    }


@router.post("/runs", status_code=201)
def create_simulation_run(
    payload: SimulationRunCreate,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(payload.scenario_id):
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid scenario_id.", status_code=422)
    org_uuid = None
    if payload.organization_id:
        if not _is_uuid(payload.organization_id):
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid organization_id.", status_code=422)
        org_uuid = uuid.UUID(payload.organization_id)
        if not actor.has_org_role(org_uuid, ORG_ROLES_WRITE):
            raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Not authorized for this organization.", status_code=403)
    with service_context() as conn:
        cur = conn.cursor()
        scenario = fetch_one(
            cur,
            "select id, scenario_key, scenario_version, scenario_type, objective, data_classification, is_published from lab.scenarios where id = %s",
            (payload.scenario_id,),
        )
        if scenario is None or not scenario["is_published"]:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Scenario not found.", status_code=404)
        data = start_run(
            cur,
            scenario=scenario,
            run_type=payload.run_type,
            organization_id=org_uuid,
            actor_id=actor.user_id,
            request_id=response_id,
        )
    return {"data": {**data, "team_mode": payload.team_mode}}


@router.get("/runs")
def list_simulation_runs(actor: Actor = Depends(get_actor)):
    org_ids = [m.organization_id for m in actor.memberships]
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select r.*, s.title as scenario_title, s.scenario_key
            from lab.simulation_runs r
            join lab.scenarios s on s.id = r.scenario_id
            where r.started_by = %s
               or (%s::uuid[] is not null and r.organization_id = any(%s::uuid[]))
            order by r.created_at desc
            limit 50
            """,
            (actor.user_id, org_ids or None, org_ids or None),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "scenario_id": str(r["scenario_id"]),
                "scenario_key": r["scenario_key"],
                "scenario_title": r["scenario_title"],
                "run_type": r["run_type"],
                "organization_id": str(r["organization_id"]) if r["organization_id"] else None,
                "run_status": r["run_status"],
                "started_at": r["started_at"].isoformat() if r["started_at"] else None,
                "ended_at": r["ended_at"].isoformat() if r["ended_at"] else None,
            }
            for r in rows
        ]
    }


@router.get("/runs/{run_id}")
def get_simulation_run(run_id: str, actor: Actor = Depends(get_actor)):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        detail = serialize_run_detail(cur, run)
    return {"data": detail}


@router.post("/runs/{run_id}/commands")
def send_simulation_command(
    run_id: str,
    payload: SimulationCommandIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
    if payload.snapshot_id and not _is_uuid(payload.snapshot_id):
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid snapshot_id.", status_code=422)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = apply_command(
            cur,
            run=run,
            command_type=payload.command_type,
            actor_id=actor.user_id,
            request_id=response_id,
            reason=payload.reason,
            action_name=payload.action_name,
            target_node_key=payload.target_node_key,
            snapshot_id=payload.snapshot_id,
        )
        updated_run = fetch_one(cur, "select run_status from lab.simulation_runs where id = %s", (run_id,))
    return {"data": {**res, "run_status": updated_run["run_status"]}}


@router.post("/runs/{run_id}/flags")
def submit_ctf_flag(
    run_id: str,
    payload: SimulationFlagIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    """Evaluate a CTF objective flag submission inside a Simulation Control Room run."""
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
    submitted = payload.flag.strip()
    accepted = submitted.upper().startswith("VSK{") and submitted.endswith("}") and len(submitted) >= 8
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = apply_command(
            cur,
            run=run,
            command_type="exercise_action",
            actor_id=actor.user_id,
            request_id=response_id,
            action_name="ctf_flag_accepted" if accepted else "ctf_flag_rejected",
            reason=f"CTF objective {payload.objective_id}: {'VALID' if accepted else 'INVALID'}",
        )
    return {"data": {"accepted": accepted, "objective_id": payload.objective_id, "points": 25 if accepted else 0, "command": res}}


@router.get("/runs/{run_id}/events")
def list_simulation_events(
    run_id: str,
    after_sequence: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
    with service_context() as conn:
        run = fetch_one(conn, "select * from lab.simulation_runs where id = %s", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        rows = fetch_all(
            conn,
            """
            select id, sequence_number, occurred_at, event_type, scenario_step_id,
                   related_node_keys, severity, payload, schema_version
            from lab.simulation_events
            where run_id = %s and sequence_number > %s
            order by sequence_number asc
            limit %s
            """,
            (run_id, after_sequence, limit),
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "sequence_number": r["sequence_number"],
                "occurred_at": r["occurred_at"].isoformat(),
                "event_type": r["event_type"],
                "scenario_step_id": r["scenario_step_id"],
                "related_node_keys": r["related_node_keys"],
                "severity": r["severity"],
                "payload": r["payload"],
            }
            for r in rows
        ]
    }


@router.get("/runs/{run_id}/replay")
def replay_simulation_run(run_id: str, actor: Actor = Depends(get_actor)):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        detail = serialize_run_detail(cur, run)
        events = fetch_all(
            cur,
            """
            select id, sequence_number, occurred_at, event_type, scenario_step_id,
                   related_node_keys, severity, payload
            from lab.simulation_events
            where run_id = %s
            order by sequence_number asc
            """,
            (run_id,),
        )
    return {
        "data": {
            "run": detail,
            "timeline": [
                {
                    "id": str(r["id"]),
                    "sequence_number": r["sequence_number"],
                    "occurred_at": r["occurred_at"].isoformat(),
                    "event_type": r["event_type"],
                    "scenario_step_id": r["scenario_step_id"],
                    "related_node_keys": r["related_node_keys"],
                    "severity": r["severity"],
                    "payload": r["payload"],
                }
                for r in events
            ],
        }
    }


@router.post("/runs/{run_id}/complete")
def complete_simulation_run(
    run_id: str,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Simulation run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = complete_run(cur, run=run, actor_id=actor.user_id, request_id=response_id)
    return {"data": res}


@router.websocket("/runs/{run_id}/ws")
async def simulation_websocket(websocket: WebSocket, run_id: str):
    """Authenticated WebSocket channel delivering persisted replay + live events."""
    token = websocket.query_params.get("token")
    if not token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
    if not token or not _is_uuid(run_id):
        await websocket.close(code=4401)
        return

    try:
        claims = verify_access_token(token)
        with service_context() as conn:
            actor = load_actor(conn, claims.subject)
            run = fetch_one(conn, "select * from lab.simulation_runs where id = %s", (run_id,))
            if run is None or not can_access_run(actor, run):
                await websocket.close(code=4403)
                return
            backlog = fetch_all(
                conn,
                "select id, sequence_number, occurred_at, event_type, severity, payload from lab.simulation_events where run_id = %s order by sequence_number asc",
                (run_id,),
            )
    except Exception:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    await websocket.send_json(
        {
            "type": "replay",
            "events": [
                {
                    "id": str(b["id"]),
                    "sequence_number": b["sequence_number"],
                    "occurred_at": b["occurred_at"].isoformat(),
                    "event_type": b["event_type"],
                    "severity": b["severity"],
                    "payload": b["payload"],
                }
                for b in backlog
            ],
        }
    )

    queue = ws_hub.subscribe(run_id)
    try:
        while True:
            recv_task = asyncio.create_task(websocket.receive_text())
            sub_task = asyncio.create_task(queue.get())
            done, pending = await asyncio.wait(
                {recv_task, sub_task}, return_when=asyncio.FIRST_COMPLETED
            )
            for t in pending:
                t.cancel()
            if sub_task in done:
                await websocket.send_json(sub_task.result())
            if recv_task in done:
                raw = recv_task.result()
                msg = json.loads(raw)
                cmd = msg.get("command_type")
                if cmd == "ping":
                    await websocket.send_json({"type": "pong"})
                elif cmd in ("pause", "resume", "step", "cancel", "exercise_action", "snapshot", "reset"):
                    with service_context() as conn:
                        cur = conn.cursor()
                        run_row = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
                        if run_row:
                            res = apply_command(
                                cur,
                                run=run_row,
                                command_type=cmd,
                                actor_id=actor.user_id,
                                request_id=f"ws:{uuid.uuid4()}",
                                reason=msg.get("reason"),
                                action_name=msg.get("action_name"),
                                target_node_key=msg.get("target_node_key"),
                                snapshot_id=msg.get("snapshot_id"),
                            )
                            await websocket.send_json({"type": "command_ack", "command_type": cmd, "result": res})
    except WebSocketDisconnect:
        pass
    finally:
        ws_hub.unsubscribe(run_id, queue)
