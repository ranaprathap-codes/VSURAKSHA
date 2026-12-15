"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AuditPage() {
  const [state, setState] = useState({ status: "loading" });
  const [actionFilter, setActionFilter] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const qs = actionFilter.trim() ? `?action=${encodeURIComponent(actionFilter.trim())}` : "";
      const res = await apiRequest(`/api/v1/admin/audit${qs}`, { authenticated: true });
      setState({ status: "success", events: res.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [actionFilter]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Administration"
        title="Audit event explorer"
        description="Immutable security and moderation audit log across all 9 V SURAKSHA modules."
        action={<Link className="vs-button vs-button-secondary" href="/admin/system">System overview</Link>}
      />
      <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
          style={{ display: "flex", gap: 8 }}
        >
          <input
            placeholder="Filter by exact action (e.g. report.submitted, org.verified)"
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            style={{ flex: 1 }}
          />
          <button className="vs-button vs-button-primary" type="submit">Filter</button>
        </form>
      </section>
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading audit events" />}
        {state.status === "error" && <ErrorState title="Audit access denied" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          <div className="vs-list">
            {state.events.map((ev) => (
              <div className="vs-list-row" key={ev.id}>
                <div>
                  <strong>{ev.action}</strong>
                  <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                    {ev.created_at} · Resource: {ev.resource_type || "—"} {ev.resource_id || ""} · {JSON.stringify(ev.event_metadata || {})}
                  </p>
                </div>
                <span className="vs-pill">{ev.outcome}</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
