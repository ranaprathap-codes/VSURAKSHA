"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { apiRequest, getApiBaseUrl } from "@/lib/api";

export default function MaintenancePage() {
  const [checks, setChecks] = useState({ status: "checking" });

  const runHealthCheck = useCallback(async () => {
    setChecks({ status: "checking" });
    try {
      const [health, ready] = await Promise.allSettled([
        apiRequest("/healthz"),
        apiRequest("/readyz"),
      ]);
      const healthOk = health.status === "fulfilled";
      const readyOk = ready.status === "fulfilled";
      setChecks({
        status: "done",
        healthOk,
        readyOk,
        healthData: healthOk ? health.value : null,
        readyData: readyOk ? ready.value : null,
        error: !readyOk && ready.reason ? ready.reason.message : null,
        checkedAt: new Date().toLocaleTimeString(),
      });
    } catch (error) {
      setChecks({ status: "done", healthOk: false, readyOk: false, error: error.message });
    }
  }, []);

  useEffect(() => {
    runHealthCheck();
  }, [runHealthCheck]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Platform Status"
        title="Scheduled maintenance & recovery check"
        description="Live verification of V-SURAKSHA FastAPI backend health and PostgreSQL readiness."
        action={
          <button className="vs-button vs-button-primary" type="button" onClick={runHealthCheck}>
            Re-check live status
          </button>
        }
      />

      <section className="vs-card vs-card-padding space-y-4">
        <div className="vs-grid-2">
          <div style={{ padding: 14, borderRadius: 12, border: "1px solid var(--vs-border)" }}>
            <div style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>API Service (`/healthz`)</div>
            <strong style={{ fontSize: 20 }}>
              {checks.status === "checking" ? "Checking…" : checks.healthOk ? "Operational" : "Unavailable"}
            </strong>
            <div style={{ fontSize: 12, color: "var(--vs-text-secondary)", marginTop: 4 }}>
              Endpoint: {getApiBaseUrl()}
            </div>
          </div>

          <div style={{ padding: 14, borderRadius: 12, border: "1px solid var(--vs-border)" }}>
            <div style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Database Readiness (`/readyz`)</div>
            <strong style={{ fontSize: 20 }}>
              {checks.status === "checking" ? "Checking…" : checks.readyOk ? "Database Connected" : "Degraded / Maintenance"}
            </strong>
            {checks.checkedAt && (
              <div style={{ fontSize: 12, color: "var(--vs-text-secondary)", marginTop: 4 }}>
                Last verified at {checks.checkedAt}
              </div>
            )}
          </div>
        </div>

        {checks.error && (
          <p className="vs-pill vs-pill-danger">Detail: {checks.error}</p>
        )}

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link className="vs-button vs-button-primary" href="/">Return to homepage</Link>
          <Link className="vs-button vs-button-secondary" href="/threat-intelligence">AI Intelligence Centre</Link>
          <Link className="vs-button vs-button-secondary" href="/exchange">Scam Solution Exchange</Link>
        </div>
      </section>
    </div>
  );
}
