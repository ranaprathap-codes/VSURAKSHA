"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function SecurityLabPage() {
  const [state, setState] = useState({ status: "loading" });
  const [runs, setRuns] = useState([]);

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/lab/scenarios");
      setState({ status: "success", scenarios: res.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
    try {
      const runsRes = await apiRequest("/api/v1/lab/runs", { authenticated: true });
      setRuns(runsRes.data || []);
    } catch {
      setRuns([]);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Security Lab & Simulation"
        title="Hands-on defensive simulations"
        description="Launch isolated, synthetic-data scam defense exercises with live event telemetry, snapshots, resets, and scored replay."
        action={
          <Link className="vs-button vs-button-secondary" href="/awareness">
            Awareness Library
          </Link>
        }
      />

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding">
          <LoadingState label="Loading lab scenarios" />
        </section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Unable to load lab scenarios" description={state.error.message} onRetry={load} />
        </section>
      )}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Published scenarios</h2>
              <span className="vs-pill">Synthetic only</span>
            </div>
            {state.scenarios.length === 0 ? (
              <EmptyState title="No scenarios available" description="Scenarios will appear once published." />
            ) : (
              <div className="vs-list">
                {state.scenarios.map((sc) => (
                  <div className="vs-list-row" key={sc.id}>
                    <div>
                      <strong>{sc.title}</strong>
                      <p style={{ marginTop: 4 }}>{sc.description}</p>
                      <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                        <span className="vs-pill">{sc.difficulty}</span>
                        <span className="vs-pill">{sc.scenario_type}</span>
                      </div>
                    </div>
                    <Link
                      className="vs-button vs-button-primary"
                      href={`/security-lab/scenarios/${sc.id}`}
                    >
                      Open lab
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Your recent runs</h2>
              <span className="vs-pill">{runs.length}</span>
            </div>
            {runs.length === 0 ? (
              <p style={{ color: "var(--vs-text-secondary)", fontSize: 13 }}>
                Sign in and launch any scenario to start a persisted simulation run.
              </p>
            ) : (
              <div className="vs-list">
                {runs.slice(0, 10).map((run) => (
                  <div className="vs-list-row" key={run.id}>
                    <div>
                      <strong>{run.scenario_title}</strong>
                      <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                        Status: {run.run_status} · Type: {run.run_type}
                      </p>
                    </div>
                    <Link
                      className="vs-button vs-button-secondary"
                      href={`/security-lab/scenarios/${run.scenario_id}?runId=${run.id}`}
                    >
                      Resume / Replay
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
