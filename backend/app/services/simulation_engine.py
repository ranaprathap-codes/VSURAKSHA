"""Shared Cyber Lab & Simulation orchestration engine (database-backed, synthetic-only)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import uuid
from collections import defaultdict

from app.core.database import fetch_all, fetch_one
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import ORG_ROLES_WRITE, Actor
from app.services.audit import write_audit, write_outbox


class SimulationWebSocketHub:
    """In-process fan-out hub for persisted simulation events."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        self._subscribers[run_id].add(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue) -> None:
        subs = self._subscribers.get(run_id)
        if subs and q in subs:
            subs.remove(q)
            if not subs:
                self._subscribers.pop(run_id, None)

    def publish_sync(self, run_id: str, message: dict) -> None:
        subs = list(self._subscribers.get(run_id, ()))
        for q in subs:
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                pass


ws_hub = SimulationWebSocketHub()


def can_access_run(actor: Actor, run: dict) -> bool:
    if actor.has_role("platform_admin", "security_analyst"):
        return True
    if run["started_by"] == actor.user_id:
        return True
    if run["organization_id"] and actor.has_org_role(run["organization_id"], ORG_ROLES_WRITE):
        return True
    return False


def _default_topology(scenario_key: str) -> tuple[list[dict], list[dict]]:
    if "support" in scenario_key or "vishing" in scenario_key:
        nodes = [
            {"key": "caller_spoof", "type": "user", "label": "Spoofed Support Caller (SYNTHETIC)", "status": "flagged", "risk": "high", "pos": {"x": 80, "y": 140}},
            {"key": "sip_gateway", "type": "gateway", "label": "Voice SIP Gateway", "status": "active", "risk": "medium", "pos": {"x": 260, "y": 140}},
            {"key": "customer_device", "type": "device", "label": "Target User Phone", "status": "observed", "risk": "medium", "pos": {"x": 450, "y": 140}},
            {"key": "fraud_monitor", "type": "detector", "label": "Out-of-Band Callback Verifier", "status": "idle", "risk": "low", "pos": {"x": 450, "y": 280}},
            {"key": "wallet_app", "type": "application", "label": "Banking & UPI App", "status": "active", "risk": "critical", "pos": {"x": 650, "y": 140}},
        ]
        edges = [
            {"src": "caller_spoof", "dst": "sip_gateway", "type": "attack_path", "status": "active"},
            {"src": "sip_gateway", "dst": "customer_device", "type": "attack_path", "status": "active"},
            {"src": "customer_device", "dst": "wallet_app", "type": "data_flow", "status": "active"},
            {"src": "fraud_monitor", "dst": "customer_device", "type": "detection_link", "status": "active"},
        ]
        return nodes, edges

    nodes = [
        {"key": "lure_domain", "type": "gateway", "label": "Lookalike Phishing Domain (SYNTHETIC)", "status": "flagged", "risk": "high", "pos": {"x": 80, "y": 140}},
        {"key": "victim_browser", "type": "device", "label": "Employee Browser", "status": "observed", "risk": "medium", "pos": {"x": 280, "y": 140}},
        {"key": "edge_firewall", "type": "firewall", "label": "DNS / Edge Shield", "status": "active", "risk": "low", "pos": {"x": 280, "y": 280}},
        {"key": "auth_portal", "type": "application", "label": "SSO Identity Portal", "status": "active", "risk": "high", "pos": {"x": 490, "y": 140}},
        {"key": "siem_monitor", "type": "monitor", "label": "Telemetry & Alert Monitor", "status": "active", "risk": "low", "pos": {"x": 490, "y": 280}},
    ]
    edges = [
        {"src": "lure_domain", "dst": "victim_browser", "type": "attack_path", "status": "active"},
        {"src": "victim_browser", "dst": "auth_portal", "type": "data_flow", "status": "active"},
        {"src": "edge_firewall", "dst": "lure_domain", "type": "detection_link", "status": "active"},
        {"src": "siem_monitor", "dst": "auth_portal", "type": "detection_link", "status": "active"},
    ]
    return nodes, edges


def _next_sequence(cur, run_id) -> int:
    row = fetch_one(
        cur,
        "select coalesce(max(sequence_number), 0) + 1 as seq from lab.simulation_events where run_id = %s",
        (run_id,),
    )
    return int(row["seq"]) if row else 1


def _append_event(
    cur,
    *,
    run_id,
    event_type: str,
    severity: str = "informational",
    step_id: str | None = None,
    node_keys: list[str] | None = None,
    payload: dict | None = None,
) -> dict:
    seq = _next_sequence(cur, run_id)
    corr_id = uuid.uuid4()
    cur.execute(
        """
        insert into lab.simulation_events
            (run_id, sequence_number, event_type, scenario_step_id, correlation_id,
             related_node_keys, severity, payload, schema_version)
        values (%s, %s, %s, %s, %s, %s, %s, %s, '1.0')
        returning id, sequence_number, occurred_at, event_type, severity, payload
        """,
        (
            run_id,
            seq,
            event_type,
            step_id,
            corr_id,
            node_keys if node_keys is not None else [],
            severity,
            json.dumps(payload or {}),
        ),
    )
    row = cur.fetchone()
    ev = {
        "id": str(row[0]),
        "run_id": str(run_id),
        "sequence_number": row[1],
        "occurred_at": row[2].isoformat(),
        "event_type": row[3],
        "severity": row[4],
        "payload": row[5],
    }
    ws_hub.publish_sync(str(run_id), {"type": "simulation_event", "event": ev})
    return ev


def _capture_snapshot(cur, *, run_id) -> dict:
    seq_row = fetch_one(
        cur,
        "select coalesce(max(sequence_number), 1) as seq from lab.simulation_events where run_id = %s",
        (run_id,),
    )
    seq = int(seq_row["seq"]) if seq_row else 1
    nodes = fetch_all(
        cur,
        "select node_key, node_type, display_label, status, risk_level, position from lab.simulation_nodes where run_id = %s order by created_seq asc",
        (run_id,),
    )
    edges = fetch_all(
        cur,
        "select source_node_key, target_node_key, edge_type, status from lab.simulation_edges where run_id = %s order by created_seq asc",
        (run_id,),
    )
    snap_payload = {
        "nodes": [
            {
                "node_key": n["node_key"],
                "node_type": n["node_type"],
                "display_label": n["display_label"],
                "status": n["status"],
                "risk_level": n["risk_level"],
                "position": n["position"],
            }
            for n in nodes
        ],
        "edges": [
            {
                "source_node_key": e["source_node_key"],
                "target_node_key": e["target_node_key"],
                "edge_type": e["edge_type"],
                "status": e["status"],
            }
            for e in edges
        ],
    }
    cur.execute(
        """
        insert into lab.simulation_snapshots (run_id, sequence_number, snapshot_payload)
        values (%s, %s, %s)
        returning id, sequence_number, created_at
        """,
        (run_id, seq, json.dumps(snap_payload)),
    )
    row = cur.fetchone()
    return {"id": str(row[0]), "sequence_number": row[1], "created_at": row[2].isoformat()}


def start_run(
    cur,
    *,
    scenario: dict,
    run_type: str,
    organization_id,
    actor_id,
    request_id: str,
) -> dict:
    """Create and initialize a simulation/lab run atomically."""
    if run_type == "enterprise_defensive" and organization_id is None:
        raise AppError(
            code=ErrorCodes.VALIDATION_ERROR,
            message="organization_id is required for enterprise_defensive runs.",
            status_code=422,
        )

    cfg_digest = hashlib.sha256(f"{scenario['id']}:{scenario['scenario_version']}:{run_type}".encode()).hexdigest()
    run_id = uuid.uuid4()
    cur.execute(
        """
        insert into lab.simulation_runs
            (id, scenario_id, scenario_version, run_type, organization_id,
             started_by, run_status, engine_version, configuration_digest, started_at)
        values (%s, %s, %s, %s, %s, %s, 'running', 'vsuraksha-sim-1.0', %s, now())
        returning id, run_status, started_at
        """,
        (run_id, scenario["id"], scenario["scenario_version"], run_type, organization_id, actor_id, cfg_digest),
    )
    row = cur.fetchone()

    nodes, edges = _default_topology(scenario["scenario_key"])
    _append_event(
        cur,
        run_id=run_id,
        event_type="run.created",
        payload={"scenario_key": scenario["scenario_key"], "synthetic_data_only": True},
    )
    _append_event(
        cur,
        run_id=run_id,
        event_type="run.started",
        payload={"objective": scenario["objective"], "engine_version": "vsuraksha-sim-1.0"},
    )

    for n in nodes:
        ev = _append_event(
            cur,
            run_id=run_id,
            event_type="node.created",
            node_keys=[n["key"]],
            payload={"node_key": n["key"], "label": n["label"], "status": n["status"]},
        )
        cur.execute(
            """
            insert into lab.simulation_nodes
                (run_id, node_key, node_type, display_label, status, risk_level, position, created_seq, updated_seq)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                run_id,
                n["key"],
                n["type"],
                n["label"],
                n["status"],
                n["risk"],
                json.dumps(n["pos"]),
                ev["sequence_number"],
                ev["sequence_number"],
            ),
        )

    for e in edges:
        ev = _append_event(
            cur,
            run_id=run_id,
            event_type="edge.created",
            node_keys=[e["src"], e["dst"]],
            payload={"source": e["src"], "target": e["dst"], "edge_type": e["type"]},
        )
        cur.execute(
            """
            insert into lab.simulation_edges
                (run_id, source_node_key, target_node_key, edge_type, status, created_seq)
            values (%s, %s, %s, %s, %s, %s)
            """,
            (run_id, e["src"], e["dst"], e["type"], e["status"], ev["sequence_number"]),
        )

    _append_event(
        cur,
        run_id=run_id,
        event_type="signal.generated",
        severity="high",
        step_id="step-1-initial-lure",
        node_keys=[nodes[0]["key"]],
        payload={"synthetic_indicator": "Synthetic suspicious interaction detected on perimeter node."},
    )
    snap = _capture_snapshot(cur, run_id=run_id)
    _append_event(cur, run_id=run_id, event_type="snapshot.created", payload={"snapshot_id": snap["id"], "initial": True})

    cur.execute(
        """
        insert into lab.simulation_results (run_id, status, result_payload)
        values (%s, 'not_run', %s)
        """,
        (run_id, json.dumps({"containment_score": 0, "actions_evaluated": 0, "steps_completed": 0})),
    )
    write_audit(
        cur,
        actor_id=actor_id,
        actor_type="user",
        action="lab.run_started",
        organization_id=organization_id,
        resource_type="simulation_run",
        resource_id=run_id,
        request_id=request_id,
        metadata={"scenario_key": scenario["scenario_key"], "run_type": run_type},
    )
    return {
        "id": str(row[0]),
        "scenario_id": str(scenario["id"]),
        "run_type": run_type,
        "run_status": row[1],
        "started_at": row[2].isoformat(),
        "initial_snapshot_id": snap["id"],
    }


def apply_command(
    cur,
    *,
    run: dict,
    command_type: str,
    actor_id,
    request_id: str,
    reason: str | None = None,
    action_name: str | None = None,
    target_node_key: str | None = None,
    snapshot_id: str | None = None,
) -> dict:
    """Execute a persisted state-mutating command on a run."""
    run_id = run["id"]
    cur.execute(
        """
        insert into lab.simulation_commands
            (run_id, issued_by, command_type, status, reason, resolved_at)
        values (%s, %s, %s, 'executed', %s, now())
        returning id
        """,
        (run_id, actor_id, command_type, reason or action_name),
    )
    cmd_id = cur.fetchone()[0]

    emitted: list[dict] = []
    if command_type == "pause":
        cur.execute("update lab.simulation_runs set run_status = 'paused' where id = %s", (run_id,))
        emitted.append(_append_event(cur, run_id=run_id, event_type="run.paused", payload={"reason": reason}))
    elif command_type == "resume":
        cur.execute("update lab.simulation_runs set run_status = 'running' where id = %s", (run_id,))
        emitted.append(_append_event(cur, run_id=run_id, event_type="run.resumed", payload={"reason": reason}))
    elif command_type == "cancel":
        cur.execute(
            "update lab.simulation_runs set run_status = 'cancelled', ended_at = now() where id = %s",
            (run_id,),
        )
        emitted.append(_append_event(cur, run_id=run_id, event_type="run.completed", payload={"cancelled": True, "reason": reason}))
    elif command_type == "snapshot":
        snap = _capture_snapshot(cur, run_id=run_id)
        emitted.append(_append_event(cur, run_id=run_id, event_type="snapshot.created", payload={"snapshot_id": snap["id"]}))
        write_audit(
            cur,
            actor_id=actor_id,
            actor_type="user",
            action="lab.snapshot_created",
            organization_id=run["organization_id"],
            resource_type="simulation_run",
            resource_id=run_id,
            request_id=request_id,
            metadata={"snapshot_id": snap["id"]},
        )
        return {"command_id": str(cmd_id), "snapshot": snap, "events": emitted}
    elif command_type == "reset":
        if snapshot_id:
            snap = fetch_one(
                cur,
                "select id, sequence_number, snapshot_payload from lab.simulation_snapshots where id = %s and run_id = %s",
                (snapshot_id, run_id),
            )
        else:
            snap = fetch_one(
                cur,
                "select id, sequence_number, snapshot_payload from lab.simulation_snapshots where run_id = %s order by sequence_number asc limit 1",
                (run_id,),
            )
        if snap is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Snapshot not found.", status_code=404)
        payload_data = snap["snapshot_payload"] or {}
        cur.execute("delete from lab.simulation_edges where run_id = %s", (run_id,))
        cur.execute("delete from lab.simulation_nodes where run_id = %s", (run_id,))
        for n in payload_data.get("nodes", []):
            cur.execute(
                """
                insert into lab.simulation_nodes
                    (run_id, node_key, node_type, display_label, status, risk_level, position, created_seq, updated_seq)
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    run_id,
                    n["node_key"],
                    n["node_type"],
                    n["display_label"],
                    n["status"],
                    n["risk_level"],
                    json.dumps(n["position"]),
                    snap["sequence_number"],
                    snap["sequence_number"],
                ),
            )
        for e in payload_data.get("edges", []):
            cur.execute(
                """
                insert into lab.simulation_edges
                    (run_id, source_node_key, target_node_key, edge_type, status, created_seq)
                values (%s, %s, %s, %s, %s, %s)
                """,
                (run_id, e["source_node_key"], e["target_node_key"], e["edge_type"], e["status"], snap["sequence_number"]),
            )
        cur.execute(
            "update lab.simulation_runs set run_status = 'running', ended_at = null where id = %s",
            (run_id,),
        )
        emitted.append(
            _append_event(
                cur,
                run_id=run_id,
                event_type="snapshot.restored",
                payload={"snapshot_id": str(snap["id"]), "sequence_number": snap["sequence_number"]},
            )
        )
        emitted.append(
            _append_event(
                cur,
                run_id=run_id,
                event_type="run.reset",
                payload={"snapshot_id": str(snap["id"])},
            )
        )
        write_audit(
            cur,
            actor_id=actor_id,
            actor_type="user",
            action="lab.run_reset",
            organization_id=run["organization_id"],
            resource_type="simulation_run",
            resource_id=run_id,
            request_id=request_id,
            metadata={"snapshot_id": str(snap["id"])},
        )
        return {"command_id": str(cmd_id), "reset_to_snapshot_id": str(snap["id"]), "events": emitted}
    elif command_type == "step":
        nodes = fetch_all(
            cur,
            "select id, node_key, status, risk_level from lab.simulation_nodes where run_id = %s order by created_seq asc",
            (run_id,),
        )
        target = next((n for n in nodes if n["status"] in ("flagged", "observed", "active")), nodes[0] if nodes else None)
        if target:
            next_status = "observed" if target["status"] == "active" else ("flagged" if target["risk_level"] == "high" and target["status"] == "observed" else target["status"])
            ev1 = _append_event(
                cur,
                run_id=run_id,
                event_type="signal.observed",
                severity="medium",
                node_keys=[target["node_key"]],
                payload={"synthetic_observation": f"Telemetry probe inspected {target['node_key']}."},
            )
            emitted.append(ev1)
            if target["status"] == "flagged":
                emitted.append(
                    _append_event(
                        cur,
                        run_id=run_id,
                        event_type="alert.raised",
                        severity="high",
                        node_keys=[target["node_key"]],
                        payload={"alert": f"Synthetic high-risk indicator raised at {target['node_key']}."},
                    )
                )
            elif next_status != target["status"]:
                ev2 = _append_event(
                    cur,
                    run_id=run_id,
                    event_type="node.state_changed",
                    node_keys=[target["node_key"]],
                    payload={"from": target["status"], "to": next_status},
                )
                emitted.append(ev2)
                cur.execute(
                    "update lab.simulation_nodes set status = %s, updated_seq = %s, updated_at = now() where id = %s",
                    (next_status, ev2["sequence_number"], target["id"]),
                )
        emitted.append(_append_event(cur, run_id=run_id, event_type="run.step_completed", payload={"reason": reason}))
    elif command_type == "exercise_action":
        action_key = (action_name or "contain").strip().lower()
        node = None
        if target_node_key:
            node = fetch_one(
                cur,
                "select id, node_key, status, risk_level from lab.simulation_nodes where run_id = %s and node_key = %s",
                (run_id, target_node_key),
            )
        else:
            node = fetch_one(
                cur,
                "select id, node_key, status, risk_level from lab.simulation_nodes where run_id = %s and status in ('flagged','observed','active') order by risk_level desc limit 1",
                (run_id,),
            )
        if node is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Target simulation node not found.", status_code=404)

        new_status = "blocked" if "block" in action_key else ("contained" if "contain" in action_key or "isolate" in action_key else "resolved")
        ev_ctrl = _append_event(
            cur,
            run_id=run_id,
            event_type="control.action_recorded",
            node_keys=[node["node_key"]],
            payload={"action": action_key, "target_node_key": node["node_key"]},
        )
        emitted.append(ev_ctrl)
        ev_state = _append_event(
            cur,
            run_id=run_id,
            event_type="node.state_changed",
            node_keys=[node["node_key"]],
            payload={"from": node["status"], "to": new_status},
        )
        emitted.append(ev_state)
        cur.execute(
            "update lab.simulation_nodes set status = %s, updated_seq = %s, updated_at = now() where id = %s",
            (new_status, ev_state["sequence_number"], node["id"]),
        )
        if new_status in ("blocked", "contained"):
            cur.execute(
                "update lab.simulation_edges set status = 'blocked' where run_id = %s and (source_node_key = %s or target_node_key = %s) and edge_type = 'attack_path'",
                (run_id, node["node_key"], node["node_key"]),
            )
            emitted.append(
                _append_event(
                    cur,
                    run_id=run_id,
                    event_type="edge.state_changed",
                    node_keys=[node["node_key"]],
                    payload={"edge_status": "blocked"},
                )
            )
        is_effective = node["risk_level"] in ("high", "critical", "medium")
        points = 40 if is_effective else 15
        emitted.append(
            _append_event(
                cur,
                run_id=run_id,
                event_type="exercise.action_evaluated",
                severity="low" if is_effective else "informational",
                node_keys=[node["node_key"]],
                payload={"effective": is_effective, "points_awarded": points, "feedback": f"Control '{action_key}' transitioned {node['node_key']} to '{new_status}'."},
            )
        )
        # Recompute run progress metrics
        all_nodes = fetch_all(cur, "select status, risk_level from lab.simulation_nodes where run_id = %s", (run_id,))
        high_risk = [n for n in all_nodes if n["risk_level"] in ("high", "critical", "medium")]
        mitigated = [n for n in high_risk if n["status"] in ("blocked", "contained", "resolved")]
        containment_pct = round(100.0 * len(mitigated) / max(1, len(high_risk)), 1)
        cur.execute(
            """
            insert into lab.simulation_metrics (run_id, metric_name, metric_value, metric_unit, rubric_version)
            values (%s, 'containment_score', %s, 'percent', 'v1')
            on conflict (run_id, metric_name, rubric_version) do update
              set metric_value = excluded.metric_value,
                  calculated_at = now()
            """,
            (run_id, containment_pct),
        )
        emitted.append(
            _append_event(
                cur,
                run_id=run_id,
                event_type="metric.updated",
                payload={"metric_name": "containment_score", "metric_value": containment_pct},
            )
        )
        cur.execute(
            """
            update lab.simulation_results
            set status = 'measured',
                result_payload = %s
            where run_id = %s
            """,
            (json.dumps({"containment_score": containment_pct, "mitigated_nodes": len(mitigated), "total_risk_nodes": len(high_risk)}), run_id),
        )

    write_audit(
        cur,
        actor_id=actor_id,
        actor_type="user",
        action="lab.command_executed",
        organization_id=run["organization_id"],
        resource_type="simulation_run",
        resource_id=run_id,
        request_id=request_id,
        metadata={"command_type": command_type, "action_name": action_name},
    )
    return {"command_id": str(cmd_id), "events": emitted}


def complete_run(cur, *, run: dict, actor_id, request_id: str) -> dict:
    run_id = run["id"]
    all_nodes = fetch_all(cur, "select status, risk_level from lab.simulation_nodes where run_id = %s", (run_id,))
    risk_nodes = [n for n in all_nodes if n["risk_level"] in ("high", "critical", "medium")]
    mitigated = [n for n in risk_nodes if n["status"] in ("blocked", "contained", "resolved")]
    score = round(100.0 * len(mitigated) / max(1, len(risk_nodes)), 1)
    passed = score >= 60.0

    cur.execute(
        "update lab.simulation_runs set run_status = 'completed', ended_at = now() where id = %s",
        (run_id,),
    )
    result_payload = {
        "containment_score": score,
        "mitigated_nodes": len(mitigated),
        "total_risk_nodes": len(risk_nodes),
        "passed": passed,
    }
    cur.execute(
        """
        update lab.simulation_results
        set status = 'measured', result_payload = %s, completed_at = now()
        where run_id = %s
        """,
        (json.dumps(result_payload), run_id),
    )
    ev = _append_event(
        cur,
        run_id=run_id,
        event_type="run.completed",
        payload=result_payload,
    )
    tokens_awarded = 0
    if passed and run["run_type"] == "public_educational":
        idem = f"sim:{run_id}:{actor_id}"
        cur.execute(
            """
            insert into awareness.token_ledger
                (user_id, entry_type, amount, source_type, source_id, idempotency_key)
            values (%s, 'earn', 15, 'simulation_completion', %s, %s)
            on conflict (idempotency_key) do nothing
            returning id
            """,
            (actor_id, run_id, idem),
        )
        if cur.fetchone() is not None:
            tokens_awarded = 15
    write_audit(
        cur,
        actor_id=actor_id,
        actor_type="user",
        action="simulation.completed",
        organization_id=run["organization_id"],
        resource_type="simulation_run",
        resource_id=run_id,
        request_id=request_id,
        metadata={**result_payload, "tokens_awarded": tokens_awarded},
    )
    write_outbox(
        cur,
        event_type="simulation.completed",
        aggregate_type="simulation_run",
        aggregate_id=run_id,
        payload=result_payload,
    )
    return {
        "run_id": str(run_id),
        "run_status": "completed",
        "result": result_payload,
        "tokens_awarded": tokens_awarded,
        "completion_event": ev,
    }


def serialize_run_detail(cur, run: dict) -> dict:
    run_id = run["id"]
    nodes = fetch_all(
        cur,
        "select node_key, node_type, display_label, status, risk_level, position from lab.simulation_nodes where run_id = %s order by created_seq asc",
        (run_id,),
    )
    edges = fetch_all(
        cur,
        "select source_node_key, target_node_key, edge_type, status from lab.simulation_edges where run_id = %s order by created_seq asc",
        (run_id,),
    )
    snapshots = fetch_all(
        cur,
        "select id, sequence_number, created_at from lab.simulation_snapshots where run_id = %s order by sequence_number desc",
        (run_id,),
    )
    metrics = fetch_all(
        cur,
        "select metric_name, metric_value, metric_unit, calculated_at from lab.simulation_metrics where run_id = %s order by calculated_at desc limit 20",
        (run_id,),
    )
    res = fetch_one(cur, "select status, result_payload, completed_at from lab.simulation_results where run_id = %s", (run_id,))
    return {
        "id": str(run_id),
        "scenario_id": str(run["scenario_id"]),
        "scenario_version": run["scenario_version"],
        "run_type": run["run_type"],
        "organization_id": str(run["organization_id"]) if run["organization_id"] else None,
        "started_by": str(run["started_by"]),
        "run_status": run["run_status"],
        "engine_version": run["engine_version"],
        "started_at": run["started_at"].isoformat() if run["started_at"] else None,
        "ended_at": run["ended_at"].isoformat() if run["ended_at"] else None,
        "nodes": nodes,
        "edges": edges,
        "snapshots": [
            {"id": str(s["id"]), "sequence_number": s["sequence_number"], "created_at": s["created_at"].isoformat()}
            for s in snapshots
        ],
        "metrics": [
            {
                "metric_name": m["metric_name"],
                "metric_value": float(m["metric_value"]),
                "metric_unit": m["metric_unit"],
                "calculated_at": m["calculated_at"].isoformat(),
            }
            for m in metrics
        ],
        "result": {
            "status": res["status"] if res else "not_run",
            "payload": res["result_payload"] if res else {},
            "completed_at": res["completed_at"].isoformat() if res and res["completed_at"] else None,
        },
    }
