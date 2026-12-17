"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { apiRequest, getApiBaseUrl, getClientSessionToken } from "@/lib/api";
import { ErrorState, LoadingState } from "@/components/State";

const NODE_COLORS = {
  idle: "#64748b",
  active: "#2563eb",
  observed: "#0891b2",
  flagged: "#dc4c4c",
  blocked: "#0d9488",
  contained: "#7c3aed",
  resolved: "#16a36a",
};

export default function SimulationControlRoom({ scenarioId, initialRunId = "", scenario }) {
  const [runDetail, setRunDetail] = useState(null);
  const [events, setEvents] = useState([]);
  const [capabilities, setCapabilities] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [teamMode, setTeamMode] = useState("blue");
  const [executionMode, setExecutionMode] = useState("browser");
  const [selectedNodeKey, setSelectedNodeKey] = useState("");
  const [wsConnected, setWsConnected] = useState(false);
  const [ctfFlag, setCtfFlag] = useState("");
  const [replayIndex, setReplayIndex] = useState(-1);
  const wsRef = useRef(null);

  const loadReplay = useCallback(async (runId) => {
    const [detailRes, replayRes] = await Promise.all([
      apiRequest(`/api/v1/lab/runs/${runId}`, { authenticated: true }),
      apiRequest(`/api/v1/simulations/runs/${runId}/replay`, { authenticated: true }),
    ]);
    setRunDetail(detailRes.data);
    const tl = replayRes.data.timeline || [];
    setEvents(tl);
    setReplayIndex(tl.length - 1);
    if (!selectedNodeKey && detailRes.data?.nodes?.[0]?.node_key) {
      setSelectedNodeKey(detailRes.data.nodes[0].node_key);
    }
  }, [selectedNodeKey]);

  const load = useCallback(async () => {
    setStatus("loading");
    setError(null);
    try {
      const capRes = await apiRequest("/api/v1/lab/capabilities").catch(() => ({ data: null }));
      setCapabilities(capRes?.data || null);
      if (initialRunId) {
        await loadReplay(initialRunId);
      }
      setStatus("success");
    } catch (err) {
      setError(err);
      setStatus("error");
    }
  }, [initialRunId, loadReplay]);

  useEffect(() => {
    load();
  }, [load]);

  // Connect live WebSocket stream when a run is active
  useEffect(() => {
    const runId = runDetail?.id;
    const tok = getClientSessionToken();
    if (!runId || !tok || typeof WebSocket === "undefined") return undefined;

    const wsBase = getApiBaseUrl().replace(/^http/, "ws");
    const ws = new WebSocket(`${wsBase}/api/v1/simulations/runs/${runId}/ws?token=${encodeURIComponent(tok)}`);
    wsRef.current = ws;

    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === "simulation_event" && msg.event) {
          setEvents((prev) => {
            if (prev.some((p) => p.sequence_number === msg.event.sequence_number)) return prev;
            const next = [...prev, msg.event];
            setReplayIndex(next.length - 1);
            return next;
          });
        }
      } catch {
        // Ignore malformed messages
      }
    };
    return () => {
      ws.close();
      wsRef.current = null;
      setWsConnected(false);
    };
  }, [runDetail?.id]);

  const startExercise = async () => {
    setBusy(true);
    setFeedback("");
    try {
      const res = await apiRequest("/api/v1/simulations/runs", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({
          scenario_id: scenarioId,
          team_mode: teamMode,
        }),
      });
      if (executionMode === "isolated_container") {
        const sb = await apiRequest(`/api/v1/lab/runs/${res.data.id}/sandbox-check`, {
          method: "POST",
          authenticated: true,
        });
        setFeedback(`Run started (${teamMode.toUpperCase()} team). Sandbox status: ${sb.data.message || sb.data.status}`);
      } else {
        setFeedback(`Control Room initialized for ${teamMode.toUpperCase()} team in Browser Interactive mode.`);
      }
      await loadReplay(res.data.id);
    } catch (err) {
      setFeedback(err.message);
    } finally {
      setBusy(false);
    }
  };

  const runAction = async (actionName, nodeKey) => {
    if (!runDetail) return;
    setBusy(true);
    setFeedback("");
    try {
      await apiRequest(`/api/v1/lab/runs/${runDetail.id}/actions`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ action_name: actionName, target_node_key: nodeKey }),
      });
      await loadReplay(runDetail.id);
      setFeedback(`Applied control '${actionName}' on node '${nodeKey}'.`);
    } catch (err) {
      setFeedback(err.message);
    } finally {
      setBusy(false);
    }
  };

  const sendCommand = async (commandType) => {
    if (!runDetail) return;
    setBusy(true);
    setFeedback("");
    try {
      if (commandType === "snapshot") {
        await apiRequest(`/api/v1/lab/runs/${runDetail.id}/snapshots`, { method: "POST", authenticated: true });
        setFeedback("Saved state snapshot.");
      } else if (commandType === "reset") {
        await apiRequest(`/api/v1/lab/runs/${runDetail.id}/reset`, { method: "POST", authenticated: true, body: JSON.stringify({}) });
        setFeedback("Environment reset to saved snapshot.");
      } else if (commandType === "complete") {
        const res = await apiRequest(`/api/v1/lab/runs/${runDetail.id}/complete`, { method: "POST", authenticated: true });
        setFeedback(`Simulation completed! Score: ${res.data.result.containment_score}% · +${res.data.tokens_awarded} tokens`);
      } else {
        await apiRequest(`/api/v1/simulations/runs/${runDetail.id}/commands`, {
          method: "POST",
          authenticated: true,
          body: JSON.stringify({ command_type: commandType }),
        });
      }
      await loadReplay(runDetail.id);
    } catch (err) {
      setFeedback(err.message);
    } finally {
      setBusy(false);
    }
  };

  const submitFlag = async (e) => {
    e.preventDefault();
    if (!runDetail) return;
    setBusy(true);
    try {
      const res = await apiRequest(`/api/v1/simulations/runs/${runDetail.id}/flags`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ flag: ctfFlag, objective_id: "obj-primary-ctf" }),
      });
      setFeedback(res.data.accepted ? `CTF Flag accepted! +${res.data.points} pts` : "Invalid flag format (expected VSK{...}).");
      setCtfFlag("");
      await loadReplay(runDetail.id);
    } catch (err) {
      setFeedback(err.message);
    } finally {
      setBusy(false);
    }
  };

  const nodeCoords = useMemo(() => {
    const map = {};
    for (const n of runDetail?.nodes || []) {
      map[n.node_key] = n.position || { x: 100, y: 120 };
    }
    return map;
  }, [runDetail]);

  const activeNode = (runDetail?.nodes || []).find((n) => n.node_key === selectedNodeKey) || null;
  const visibleEvents = replayIndex >= 0 ? events.slice(0, replayIndex + 1) : events;

  if (status === "loading") return <section className="vs-card vs-card-padding"><LoadingState label="Initializing Control Room" /></section>;
  if (status === "error") return <section className="vs-card vs-card-padding"><ErrorState title="Control Room unavailable" description={error.message} onRetry={load} /></section>;

  return (
    <div style={{ display: "grid", gap: 16 }}>
      {feedback && (
        <section className="vs-card vs-card-padding" style={{ borderLeft: "4px solid var(--vs-color-primary)" }}>
          <p role="status">{feedback}</p>
        </section>
      )}

      {!runDetail ? (
        <section className="vs-card vs-card-padding grid gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2>Configure Simulation Run</h2>
              <p className="text-xs text-[var(--vs-text-secondary)] mt-1">
                {scenario?.objective || "Contain spoofed scam infrastructure without interrupting legitimate traffic."}
              </p>
            </div>
            <span className="vs-pill vs-pill-verified">Synthetic Data Only</span>
          </div>

          <div className="vs-grid-2">
            <div className="vs-field">
              <label htmlFor="sim-team">Team Mode (Red / Blue / Purple / Individual)</label>
              <select id="sim-team" value={teamMode} onChange={(e) => setTeamMode(e.target.value)}>
                <option value="blue">Blue Team (Defensive Containment)</option>
                <option value="red">Red Team (Adversary Emulation)</option>
                <option value="purple">Purple Team (Joint Detection &amp; Triage)</option>
                <option value="individual">Individual Analyst</option>
              </select>
            </div>
            <div className="vs-field">
              <label htmlFor="sim-exec">Cyber Lab Execution Mode</label>
              <select id="sim-exec" value={executionMode} onChange={(e) => setExecutionMode(e.target.value)}>
                <option value="browser">Browser Interactive Simulation (Always Ready)</option>
                <option value="isolated_container">
                  Isolated Container Sandbox ({capabilities?.container_runtime_ready ? "Docker Ready" : "Fallback to Browser Isolation"})
                </option>
              </select>
            </div>
          </div>

          {capabilities && (
            <p className="text-xs text-[var(--vs-text-secondary)]">{capabilities.note}</p>
          )}

          <div>
            <button className="vs-button vs-button-primary" type="button" disabled={busy} onClick={startExercise}>
              {busy ? "Launching environment…" : "Launch Simulation Control Room"}
            </button>
          </div>
        </section>
      ) : (
        <>
          <section className="vs-card vs-card-padding">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <strong>Run {runDetail.id.slice(0, 8)}</strong>
                <span className="vs-pill">{runDetail.run_status}</span>
                <span className="vs-pill vs-pill-ai">Score: {runDetail.result?.payload?.containment_score ?? 0}%</span>
                <span className={`vs-pill ${wsConnected ? "vs-pill-verified" : ""}`}>
                  {wsConnected ? "Live WebSocket Connected" : "REST Replay Sync"}
                </span>
              </div>
              <div className="flex flex-wrap gap-2">
                <button className="vs-button vs-button-secondary" style={{ minHeight: 36 }} type="button" disabled={busy} onClick={() => sendCommand("step")}>Step</button>
                <button className="vs-button vs-button-secondary" style={{ minHeight: 36 }} type="button" disabled={busy} onClick={() => sendCommand(runDetail.run_status === "paused" ? "resume" : "pause")}>
                  {runDetail.run_status === "paused" ? "Resume" : "Pause"}
                </button>
                <button className="vs-button vs-button-secondary" style={{ minHeight: 36 }} type="button" disabled={busy} onClick={() => sendCommand("snapshot")}>Snapshot</button>
                <button className="vs-button vs-button-secondary" style={{ minHeight: 36 }} type="button" disabled={busy} onClick={() => sendCommand("reset")}>Reset</button>
                <button className="vs-button vs-button-primary" style={{ minHeight: 36 }} type="button" disabled={busy} onClick={() => sendCommand("complete")}>Complete &amp; Score</button>
              </div>
            </div>
          </section>

          <div className="vs-grid-2" style={{ alignItems: "start" }}>
            {/* Live Network Topology Canvas */}
            <section className="vs-card vs-card-padding">
              <div className="vs-card-header">
                <h2>Live Network Topology</h2>
                <span className="vs-pill">{runDetail.nodes.length} nodes · {runDetail.edges.length} edges</span>
              </div>
              <div className="rounded-xl border border-[var(--vs-border)] bg-[#fafcff] overflow-hidden mb-3">
                <svg viewBox="0 0 760 360" role="img" aria-label="Simulation Topology" style={{ width: "100%", height: "auto" }}>
                  {runDetail.edges.map((e, i) => {
                    const s = nodeCoords[e.source_node_key];
                    const t = nodeCoords[e.target_node_key];
                    if (!s || !t) return null;
                    const blocked = e.status === "blocked";
                    return (
                      <line
                        key={i}
                        x1={s.x}
                        y1={s.y}
                        x2={t.x}
                        y2={t.y}
                        stroke={blocked ? "#94a3b8" : e.edge_type === "attack_path" ? "#dc4c4c" : "#0891b2"}
                        strokeWidth={blocked ? 1.5 : 2.4}
                        strokeDasharray={blocked ? "5 5" : undefined}
                      />
                    );
                  })}
                  {runDetail.nodes.map((n) => {
                    const pos = n.position || { x: 100, y: 120 };
                    const color = NODE_COLORS[n.status] || "#2563eb";
                    const sel = selectedNodeKey === n.node_key;
                    return (
                      <g key={n.node_key} onClick={() => setSelectedNodeKey(n.node_key)} style={{ cursor: "pointer" }}>
                        <rect
                          x={pos.x - 58}
                          y={pos.y - 24}
                          width={116}
                          height={48}
                          rx={12}
                          fill="#ffffff"
                          stroke={sel ? "#7c3aed" : color}
                          strokeWidth={sel ? 3 : 2}
                        />
                        <text x={pos.x} y={pos.y - 3} textAnchor="middle" fontSize="10" fontWeight="700" fill="#172033">
                          {n.display_label.slice(0, 18)}
                        </text>
                        <text x={pos.x} y={pos.y + 13} textAnchor="middle" fontSize="9" fontWeight="700" fill={color}>
                          {n.status.toUpperCase()} ({n.risk_level})
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>

              {activeNode && (
                <div className="p-3 rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <strong className="text-sm">{activeNode.display_label}</strong>
                    <p className="text-xs text-[var(--vs-text-secondary)]">
                      Type: {activeNode.node_type} · Status: {activeNode.status} · Risk: {activeNode.risk_level}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button className="vs-button vs-button-secondary" style={{ minHeight: 34 }} type="button" disabled={busy} onClick={() => runAction("contain", activeNode.node_key)}>Contain</button>
                    <button className="vs-button vs-button-secondary" style={{ minHeight: 34 }} type="button" disabled={busy} onClick={() => runAction("block", activeNode.node_key)}>Block</button>
                    <button className="vs-button vs-button-primary" style={{ minHeight: 34 }} type="button" disabled={busy} onClick={() => runAction("resolve", activeNode.node_key)}>Resolve</button>
                  </div>
                </div>
              )}

              <form onSubmit={submitFlag} className="flex gap-2 mt-4">
                <input
                  className="flex-1 border border-[var(--vs-border)] rounded-lg px-3 py-2 text-xs bg-white"
                  placeholder="Submit CTF Flag (e.g. VSK{SYNTHETIC_CHECK})"
                  value={ctfFlag}
                  onChange={(e) => setCtfFlag(e.target.value)}
                  required
                />
                <button className="vs-button vs-button-secondary" style={{ minHeight: 36 }} type="submit" disabled={busy}>
                  Verify Flag
                </button>
              </form>
            </section>

            {/* Replay Scrubber + Event Stream */}
            <section className="vs-card vs-card-padding">
              <div className="vs-card-header">
                <h2>Monotonic Event Timeline &amp; Replay</h2>
                <span className="vs-pill">{visibleEvents.length}/{events.length} events</span>
              </div>
              {events.length > 1 && (
                <div className="mb-3">
                  <label className="text-xs text-[var(--vs-text-secondary)] flex justify-between">
                    <span>Replay scrubber</span>
                    <span>Step #{replayIndex + 1} of {events.length}</span>
                  </label>
                  <input
                    aria-label="Replay timeline scrubber"
                    type="range"
                    min={0}
                    max={Math.max(0, events.length - 1)}
                    value={Math.max(0, replayIndex)}
                    onChange={(e) => setReplayIndex(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
              )}
              <div className="vs-list" style={{ maxHeight: 380, overflowY: "auto" }}>
                {visibleEvents.map((ev) => (
                  <div className="vs-list-row" key={ev.id}>
                    <div>
                      <strong>#{ev.sequence_number} · {ev.event_type}</strong>
                      <p>{JSON.stringify(ev.payload)}</p>
                    </div>
                    <span className="vs-pill">{ev.severity}</span>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
