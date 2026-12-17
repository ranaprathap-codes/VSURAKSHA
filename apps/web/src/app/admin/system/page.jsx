"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AdminSystemPage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [sysRes, aiRes] = await Promise.all([
        apiRequest("/api/v1/admin/system", { authenticated: true }),
        apiRequest("/api/v1/admin/ai/operations?limit=15", { authenticated: true }).catch(() => ({ data: [] })),
      ]);
      setState({ status: "success", counts: sysRes.data, aiOps: aiRes.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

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
