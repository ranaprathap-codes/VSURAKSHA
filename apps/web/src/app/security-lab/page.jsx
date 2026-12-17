"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function SecurityLabPage() {
  const [state, setState] = useState({ status: "loading" });
  const [runs, setRuns] = useState([]);
  const [capabilities, setCapabilities] = useState(null);
  const [builderOpen, setBuilderOpen] = useState(false);
  const [builderForm, setBuilderForm] = useState({
    scenario_key: "",
    title: "",
    objective: "",
    description: "",
    difficulty: "medium",
  });
  const [builderNotice, setBuilderNotice] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [scRes, capRes] = await Promise.all([
        apiRequest("/api/v1/lab/scenarios"),
        apiRequest("/api/v1/lab/capabilities").catch(() => ({ data: null })),
      ]);
      setCapabilities(capRes?.data || null);
      setState({ status: "success", scenarios: scRes.data || [] });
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

  const createScenario = async (e) => {
    e.preventDefault();
    setBuilderNotice("");
    try {
      const res = await apiRequest("/api/v1/lab/scenarios", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(builderForm),
      });
      setBuilderNotice(`Created scenario '${res.data.scenario_key}'.`);
      setBuilderForm({ scenario_key: "", title: "", objective: "", description: "", difficulty: "medium" });
      await load();
    } catch (err) {
      setBuilderNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Security Lab & Simulation Control Room"
        title="Cyber Lab & Defensive Simulations"
        description="Launch browser-interactive labs or isolated container sandboxes, coordinate Red/Blue/Purple team exercises, verify CTF flags, and replay live telemetry."
        action={
          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="vs-button vs-button-secondary" onClick={() => setBuilderOpen((v) => !v)}>
              {builderOpen ? "Close Scenario Builder" : "Scenario Builder"}
            </button>
            <Link className="vs-button vs-button-primary" href="/awareness">
              Awareness Academy
            </Link>
          </div>
        }
      />

      {capabilities && (
        <section className="vs-glass p-4 mb-5 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-2">
            <span className="vs-pill vs-pill-verified">Browser Interactive Isolation: Active</span>
            <span className={`vs-pill ${capabilities.container_runtime_ready ? "vs-pill-verified" : ""}`}>
              Container Sandbox: {capabilities.container_runtime_ready ? "Docker Ready" : "Fallback to Browser Isolation"}
            </span>
          </div>
          <span className="text-xs text-[var(--vs-text-secondary)]">{capabilities.note}</span>
        </section>
      )}

      {builderOpen && (
        <section className="vs-card vs-card-padding mb-5">
          <h2>Scenario Builder (Lab Staff / Admin)</h2>
          {builderNotice && <p className="text-xs mt-2 font-bold">{builderNotice}</p>}
          <form className="vs-form mt-3" onSubmit={createScenario}>
            <div className="vs-grid-2">
              <div className="vs-field">
                <label htmlFor="sb-key">Scenario key</label>
                <input id="sb-key" minLength={3} value={builderForm.scenario_key} onChange={(e) => setBuilderForm((p) => ({ ...p, scenario_key: e.target.value }))} required />
              </div>
              <div className="vs-field">
                <label htmlFor="sb-diff">Difficulty</label>
                <select id="sb-diff" value={builderForm.difficulty} onChange={(e) => setBuilderForm((p) => ({ ...p, difficulty: e.target.value }))}>
                  <option value="easy">easy</option>
                  <option value="medium">medium</option>
                  <option value="hard">hard</option>
                </select>
              </div>
            </div>
            <div className="vs-field">
              <label htmlFor="sb-title">Title</label>
              <input id="sb-title" minLength={5} value={builderForm.title} onChange={(e) => setBuilderForm((p) => ({ ...p, title: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="sb-obj">Objective</label>
              <input id="sb-obj" minLength={5} value={builderForm.objective} onChange={(e) => setBuilderForm((p) => ({ ...p, objective: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="sb-desc">Description</label>
              <textarea id="sb-desc" minLength={10} value={builderForm.description} onChange={(e) => setBuilderForm((p) => ({ ...p, description: e.target.value }))} required />
            </div>
            <button className="vs-button vs-button-primary" type="submit">Publish Simulation Scenario</button>
          </form>
        </section>
      )}

      {state.status === "loading" && <section className="vs-card vs-card-padding"><LoadingState label="Loading lab scenarios" /></section>}
      {state.status === "error" && <section className="vs-card vs-card-padding"><ErrorState title="Unable to load scenarios" description={state.error.message} onRetry={load} /></section>}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Published scenarios</h2>
              <span className="vs-pill vs-pill-verified">Synthetic only</span>
            </div>
            {state.scenarios.length === 0 ? (
              <EmptyState title="No scenarios available" description="Scenarios appear once published." />
            ) : (
              <div className="vs-list">
                {state.scenarios.map((sc) => (
                  <div className="vs-list-row" key={sc.id}>
                    <div>
                      <strong>{sc.title}</strong>
                      <p>{sc.description}</p>
                      <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                        <span className="vs-pill">{sc.difficulty}</span>
                        <span className="vs-pill">{sc.scenario_type}</span>
                      </div>
                    </div>
                    <Link className="vs-button vs-button-primary" href={`/security-lab/scenarios/${sc.id}`}>
                      Open Control Room
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header"><h2>Recent Control Room runs</h2><span className="vs-pill">{runs.length}</span></div>
            {runs.length === 0 ? (
              <p className="text-xs text-[var(--vs-text-secondary)]">Sign in and launch a scenario to start a persisted simulation run.</p>
            ) : (
              <div className="vs-list">
                {runs.slice(0, 10).map((run) => (
                  <div className="vs-list-row" key={run.id}>
                    <div>
                      <strong>{run.scenario_title}</strong>
                      <p>{run.run_status} · {run.run_type}</p>
                    </div>
                    <Link className="vs-button vs-button-secondary" href={`/security-lab/scenarios/${run.scenario_id}?runId=${run.id}`}>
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
