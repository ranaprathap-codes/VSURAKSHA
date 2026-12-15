"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

function ScenarioWorkspace() {
  const { scenarioId } = useParams();
  const searchParams = useSearchParams();
  const initialRunId = searchParams.get("runId") || "";

  const [scenario, setScenario] = useState(null);
  const [runDetail, setRunDetail] = useState(null);
  const [events, setEvents] = useState([]);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState("");

  const loadReplay = useCallback(async (runId) => {
    const [detailRes, replayRes] = await Promise.all([
      apiRequest(`/api/v1/lab/runs/${runId}`, { authenticated: true }),
      apiRequest(`/api/v1/simulations/runs/${runId}/replay`, { authenticated: true }),
    ]);
    setRunDetail(detailRes.data);
    setEvents(replayRes.data.timeline || []);
  }, []);

  const load = useCallback(async () => {
    setStatus("loading");
    setError(null);
    try {
      const scRes = await apiRequest("/api/v1/lab/scenarios");
      const found = (scRes.data || []).find((s) => s.id === scenarioId);
      setScenario(found || { id: scenarioId, title: "Defensive simulation", objective: "Contain synthetic threat nodes." });
      if (initialRunId) {
        await loadReplay(initialRunId);
      }
      setStatus("success");
    } catch (err) {
      setError(err);
      setStatus("error");
    }
  }, [scenarioId, initialRunId, loadReplay]);

  useEffect(() => {
    load();
  }, [load]);

  const startExercise = async () => {
    setBusy(true);
    setFeedback("");
    try {
      const res = await apiRequest("/api/v1/lab/runs", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ scenario_id: scenarioId }),
      });
      await loadReplay(res.data.id);
      setFeedback("Isolated lab environment initialized.");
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
      setFeedback(`Action '${actionName}' executed on ${nodeKey}.`);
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
      } else if (commandType === "reset") {
        await apiRequest(`/api/v1/lab/runs/${runDetail.id}/reset`, {
          method: "POST",
          authenticated: true,
          body: JSON.stringify({}),
        });
      } else if (commandType === "complete") {
        const res = await apiRequest(`/api/v1/lab/runs/${runDetail.id}/complete`, { method: "POST", authenticated: true });
        setFeedback(`Run completed! Containment score: ${res.data.result.containment_score}%`);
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

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Security Lab"
        title={scenario?.title || "Interactive Cyber Lab"}
        description={scenario?.objective || "Run guided defensive actions against synthetic scam infrastructure."}
        action={
          <Link className="vs-button vs-button-secondary" href="/security-lab">
            All scenarios
          </Link>
        }
      />

      {status === "loading" && (
        <section className="vs-card vs-card-padding">
          <LoadingState label="Loading lab workspace" />
        </section>
      )}
      {status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Could not load scenario" description={error.message} onRetry={load} />
        </section>
      )}
      {status === "success" && (
        <div style={{ display: "grid", gap: 16 }}>
          {feedback && (
            <section className="vs-card vs-card-padding">
              <p role="status">{feedback}</p>
            </section>
          )}

          {!runDetail ? (
            <section className="vs-card vs-card-padding">
              <p style={{ marginBottom: 12 }}>
                Ready to start an isolated lab environment for <strong>{scenario?.title}</strong>.
              </p>
              <button className="vs-button vs-button-primary" type="button" disabled={busy} onClick={startExercise}>
                {busy ? "Starting…" : "Launch isolated lab run"}
              </button>
            </section>
          ) : (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <div className="vs-card-header">
                  <h2>Simulated nodes ({runDetail.run_status})</h2>
                  <span className="vs-pill">
                    Score: {runDetail.result?.payload?.containment_score ?? 0}%
                  </span>
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
                  <button className="vs-button vs-button-secondary" type="button" disabled={busy} onClick={() => sendCommand("step")}>
                    Step simulation
                  </button>
                  <button className="vs-button vs-button-secondary" type="button" disabled={busy} onClick={() => sendCommand("snapshot")}>
                    Snapshot
                  </button>
                  <button className="vs-button vs-button-secondary" type="button" disabled={busy} onClick={() => sendCommand("reset")}>
                    Reset
                  </button>
                  <button className="vs-button vs-button-primary" type="button" disabled={busy} onClick={() => sendCommand("complete")}>
                    Complete & Score
                  </button>
                </div>
                <div className="vs-list">
                  {runDetail.nodes.map((node) => (
                    <div className="vs-list-row" key={node.node_key}>
                      <div>
                        <strong>{node.display_label}</strong>
                        <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                          {node.node_type} · Status: <strong>{node.status}</strong> · Risk: {node.risk_level}
                        </p>
                      </div>
                      <div style={{ display: "flex", gap: 6 }}>
                        <button className="vs-button vs-button-secondary" type="button" disabled={busy} onClick={() => runAction("contain", node.node_key)}>
                          Contain
                        </button>
                        <button className="vs-button vs-button-secondary" type="button" disabled={busy} onClick={() => runAction("block", node.node_key)}>
                          Block
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </section>

              <section className="vs-card vs-card-padding">
                <div className="vs-card-header">
                  <h2>Monotonic event replay</h2>
                  <span className="vs-pill">{events.length} events</span>
                </div>
                <div className="vs-list" style={{ maxHeight: 420, overflowY: "auto" }}>
                  {events.map((ev) => (
                    <div className="vs-list-row" key={ev.id}>
                      <div>
                        <strong>
                          #{ev.sequence_number} · {ev.event_type}
                        </strong>
                        <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                          Severity: {ev.severity} · {JSON.stringify(ev.payload)}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function PublicScenarioPage() {
  return (
    <Suspense fallback={<div className="vs-page"><LoadingState label="Loading lab" /></div>}>
      <ScenarioWorkspace />
    </Suspense>
  );
}
