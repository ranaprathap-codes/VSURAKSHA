"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AdminSystemPage() {
  const [state, setState] = useState({ status: "loading" });
  const [workerActionMsg, setWorkerActionMsg] = useState("");
  const [workerRunning, setWorkerRunning] = useState(false);

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [sysRes, aiRes, workerRes] = await Promise.all([
        apiRequest("/api/v1/admin/system", { authenticated: true }),
        apiRequest("/api/v1/admin/ai/operations?limit=15", { authenticated: true }).catch(() => ({ data: [] })),
        apiRequest("/api/v1/admin/workers/status", { authenticated: true }).catch(() => ({ data: null })),
      ]);
      setState({
        status: "success",
        counts: sysRes.data,
        aiOps: aiRes.data || [],
        workerStatus: workerRes.data || null,
      });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  const triggerOutboxWorker = async () => {
    setWorkerRunning(true);
    setWorkerActionMsg("");
    try {
      const res = await apiRequest("/api/v1/admin/workers/outbox/run", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ limit: 50 }),
      });
      const stats = res.data || {};
      setWorkerActionMsg(
        `Processed ${stats.processed ?? 0} outbox events · Created ${stats.notifications_created ?? 0} notifications · Dead-lettered ${stats.dead_lettered ?? 0}.`
      );
      await load();
    } catch (error) {
      setWorkerActionMsg(error.message || "Could not run outbox worker.");
    } finally {
      setWorkerRunning(false);
    }
  };

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Administration"
        title="Platform governance & AI operations"
        description="System-wide module counters, AI triage telemetry, and quick links to RBAC, disclosures, trusted sources, and audit logs."
        action={
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <Link className="vs-button vs-button-secondary" href="/admin/users">Users & Roles</Link>
            <Link className="vs-button vs-button-secondary" href="/admin/content">Content</Link>
            <Link className="vs-button vs-button-secondary" href="/admin/sources">Sources</Link>
            <Link className="vs-button vs-button-secondary" href="/admin/referrals">Referrals</Link>
            <Link className="vs-button vs-button-secondary" href="/admin/audit">Audit Log</Link>
            <Link className="vs-button vs-button-primary" href="/admin/disclosures">Disclosures</Link>
          </div>
        }
      />

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding"><LoadingState label="Loading admin telemetry" /></section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Platform admin access required" description={state.error.message} onRetry={load} />
        </section>
      )}
      {state.status === "success" && (
        <div style={{ display: "grid", gap: 16 }}>
          <section className="vs-card vs-card-padding">
            <div className="vs-grid-3">
              {Object.entries(state.counts).map(([k, v]) => (
                <div key={k} style={{ padding: 10, border: "1px solid var(--vs-border, #e2e8f0)", borderRadius: 8 }}>
                  <div style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>{k.replaceAll("_", " ")}</div>
                  <strong style={{ fontSize: 22 }}>{v}</strong>
                </div>
              ))}
            </div>
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <div>
                <h2>Background outbox & notification worker</h2>
                <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                  Drains `audit.transactional_outbox` into persisted `network.notifications` rows.{" "}
                  Background loop enabled:{" "}
                  <strong>{state.workerStatus?.background_worker_enabled ? "Yes" : "Manual / Cron trigger"}</strong>
                </p>
              </div>
              <button
                type="button"
                className="vs-button vs-button-primary"
                onClick={triggerOutboxWorker}
                disabled={workerRunning}
              >
                {workerRunning ? "Running outbox…" : "Drain pending outbox"}
              </button>
            </div>
            {workerActionMsg && (
              <p role="status" className="vs-pill vs-pill-verified" style={{ marginBottom: 12 }}>
                {workerActionMsg}
              </p>
            )}
            <div className="vs-grid-3">
              {Object.entries(state.workerStatus?.outbox_counts || {}).map(([statusKey, countVal]) => (
                <div key={statusKey} style={{ padding: 10, border: "1px solid var(--vs-border, #e2e8f0)", borderRadius: 8 }}>
                  <div style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Outbox · {statusKey}</div>
                  <strong style={{ fontSize: 20 }}>{countVal}</strong>
                </div>
              ))}
            </div>
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Recent AI pipeline runs (non-authoritative triage)</h2>
              <span className="vs-pill">{state.aiOps.length}</span>
            </div>
            <div className="vs-list">
              {state.aiOps.map((job) => (
                <div className="vs-list-row" key={job.job_id}>
                  <div>
                    <strong>Report {job.report_id.slice(0, 8)}… · {job.classification || job.status}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      Severity: {job.severity || "—"} · Novelty: {job.novelty_score ?? "—"} · Dup: {job.duplicate_score ?? "—"} · Suspicious: {job.suspicious_report_score ?? "—"} · Priority: {job.review_priority_score ?? "—"}
                    </p>
                  </div>
                  <span className="vs-pill">{job.model_version || job.status}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
