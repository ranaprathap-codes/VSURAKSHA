"""Cyber Lab routes: scenarios, isolated exercise runs, guided actions, snapshots, resets."""

import re
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.core.database import fetch_all, fetch_one, service_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_WRITE, Actor, require
from app.services.lab_sandbox import get_sandbox_capabilities, run_isolated_check
from app.services.simulation_engine import (
    apply_command,
    can_access_run,
    complete_run,
    serialize_run_detail,
    start_run,
)

router = APIRouter(prefix="/lab", tags=["lab"])


def _is_uuid(val: str | None) -> bool:
    if not val:
        return False
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, TypeError):
        return False


class LabScenarioCreate(BaseModel):
    scenario_key: str = Field(min_length=3, max_length=80)
    scenario_type: str = Field(default="public_educational", pattern="^(public_educational|internal_detection|enterprise_defensive)$")
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=10000)
    objective: str = Field(min_length=5, max_length=2000)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    data_classification: str = Field(default="public", pattern="^(public|internal|confidential)$")
    is_published: bool = True


class LabRunCreate(BaseModel):
    scenario_id: str
    run_type: str | None = Field(default=None, pattern="^(public_educational|internal_detection|enterprise_defensive)$")
    organization_id: str | None = None
    execution_mode: str = Field(default="browser", pattern="^(browser|isolated_container)$")


@router.get("/capabilities")
def lab_capabilities():
    """Return dual Cyber Lab execution availability (browser exercises + isolated container runtime)."""
    return {"data": get_sandbox_capabilities()}


class LabExerciseActionIn(BaseModel):
    action_name: str = Field(min_length=2, max_length=80)
    target_node_key: str | None = Field(default=None, max_length=80)
    reason: str | None = Field(default=None, max_length=500)


class LabResetIn(BaseModel):
    snapshot_id: str | None = None
    reason: str | None = Field(default="Resetting exercise to saved snapshot", max_length=500)


@router.get("/scenarios")
def list_lab_scenarios():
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


@router.post("/scenarios", status_code=201)
def create_lab_scenario(
    payload: LabScenarioCreate,
    actor: Actor = Depends(get_actor),
):
    require(actor, "lab.scenario.manage")
    key = re.sub(r"[^a-z0-9_-]+", "_", payload.scenario_key.lower()).strip("_")[:80]
    if len(key) < 3:
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="scenario_key too short.", status_code=422)
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into lab.scenarios
                (scenario_key, scenario_version, scenario_type, title, description,
                 objective, difficulty, is_published, synthetic_data_only, data_classification)
            values (%s, 1, %s, %s, %s, %s, %s, %s, true, %s)
            returning id, scenario_key, scenario_version, is_published
            """,
            (
                key,
                payload.scenario_type,
                payload.title.strip(),
                payload.description.strip(),
                payload.objective.strip(),
                payload.difficulty,
                payload.is_published,
                payload.data_classification,
            ),
        )
        row = cur.fetchone()
    return {
        "data": {
            "id": str(row[0]),
            "scenario_key": row[1],
            "scenario_version": row[2],
            "is_published": row[3],
            "synthetic_data_only": True,
        }
    }


@router.get("/runs")
def list_my_lab_runs(actor: Actor = Depends(get_actor)):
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
                "run_status": r["run_status"],
                "started_at": r["started_at"].isoformat() if r["started_at"] else None,
                "ended_at": r["ended_at"].isoformat() if r["ended_at"] else None,
            }
            for r in rows
        ]
    }


@router.post("/runs", status_code=201)
def create_lab_run(
    payload: LabRunCreate,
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
            raise AppError(code=ErrorCodes.TENANT_ACCESS_DENIED, message="Not a member of this organization.", status_code=403)

    with service_context() as conn:
        cur = conn.cursor()
        scenario = fetch_one(
            cur,
            "select id, scenario_key, scenario_version, scenario_type, objective, data_classification, is_published from lab.scenarios where id = %s",
            (payload.scenario_id,),
        )
        if scenario is None or not scenario["is_published"]:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Scenario not found.", status_code=404)
        if scenario["data_classification"] != "public" and not (org_uuid or actor.has_role("platform_admin", "security_analyst")):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Scenario requires enterprise or staff access.", status_code=403)
        run_type = payload.run_type or scenario["scenario_type"]
        data = start_run(
            cur,
            scenario=scenario,
            run_type=run_type,
            organization_id=org_uuid,
            actor_id=actor.user_id,
            request_id=response_id,
        )
    return {"data": data}


@router.get("/runs/{run_id}")
def get_lab_run(run_id: str, actor: Actor = Depends(get_actor)):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized to access this lab run.", status_code=403)
        detail = serialize_run_detail(cur, run)
    return {"data": detail}


@router.post("/runs/{run_id}/actions")
def perform_lab_exercise_action(
    run_id: str,
    payload: LabExerciseActionIn,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = apply_command(
            cur,
            run=run,
            command_type="exercise_action",
            actor_id=actor.user_id,
            request_id=response_id,
            reason=payload.reason,
            action_name=payload.action_name,
            target_node_key=payload.target_node_key,
        )
        fresh_run = fetch_one(cur, "select * from lab.simulation_runs where id = %s", (run_id,))
        detail = serialize_run_detail(cur, fresh_run)
    return {"data": {**res, "run": detail}}


@router.post("/runs/{run_id}/snapshots", status_code=201)
def snapshot_lab_run(
    run_id: str,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = apply_command(
            cur,
            run=run,
            command_type="snapshot",
            actor_id=actor.user_id,
            request_id=response_id,
            reason="Manual lab snapshot",
        )
    return {"data": res}


@router.post("/runs/{run_id}/reset")
def reset_lab_run(
    run_id: str,
    payload: LabResetIn | None = None,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
    snap_id = payload.snapshot_id if payload else None
    if snap_id and not _is_uuid(snap_id):
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid snapshot_id.", status_code=422)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = apply_command(
            cur,
            run=run,
            command_type="reset",
            actor_id=actor.user_id,
            request_id=response_id,
            reason=payload.reason if payload else "Reset lab environment",
            snapshot_id=snap_id,
        )
        fresh_run = fetch_one(cur, "select * from lab.simulation_runs where id = %s", (run_id,))
        detail = serialize_run_detail(cur, fresh_run)
    return {"data": {**res, "run": detail}}


@router.post("/runs/{run_id}/complete")
def complete_lab_run(
    run_id: str,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
    with service_context() as conn:
        cur = conn.cursor()
        run = fetch_one(cur, "select * from lab.simulation_runs where id = %s for update", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
        res = complete_run(cur, run=run, actor_id=actor.user_id, request_id=response_id)
    return {"data": res}


@router.post("/runs/{run_id}/sandbox-check")
def run_lab_container_sandbox(
    run_id: str,
    actor: Actor = Depends(get_actor),
):
    """Verify/execute an isolated disposable lab container diagnostic for a run."""
    if not _is_uuid(run_id):
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
    with service_context() as conn:
        run = fetch_one(conn, "select * from lab.simulation_runs where id = %s", (run_id,))
        if run is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Lab run not found.", status_code=404)
        if not can_access_run(actor, run):
            raise AppError(code=ErrorCodes.PERMISSION_DENIED, message="Not authorized.", status_code=403)
    return {"data": run_isolated_check(run_id)}
