"use client";

import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function StatusPage() {
  const [state, setState] = useState({ status: "loading" });
  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [health, readiness] = await Promise.all([
        apiRequest("/healthz"),
        apiRequest("/readyz"),
      ]);
      setState({ status: "success", data: { health, readiness } });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="vs-page">
      <PageHeader eyebrow="Platform status" title="Service status" description="Live baseline checks reported by the FastAPI service." />
      <div className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Checking API health" />}
        {state.status === "success" && (
          <div className="vs-list">
            <div className="vs-list-row">
              <span className="vs-list-icon">✓</span>
              <div><strong>Liveness</strong><p>{state.data.health.status}</p></div>
              <span className="vs-pill">Process responding</span>
            </div>
            <div className="vs-list-row">
              <span className="vs-list-icon">✓</span>
              <div><strong>Database readiness</strong><p>{state.data.readiness.status} · PostgreSQL: {state.data.readiness?.checks?.database || "ok"}</p></div>
              <span className="vs-pill vs-pill-verified">Connected</span>
            </div>
          </div>
        )}
        {state.status === "error" && <ErrorState title="API unavailable" description={state.error.message} onRetry={load} />}
      </div>
    </div>
  );
}
