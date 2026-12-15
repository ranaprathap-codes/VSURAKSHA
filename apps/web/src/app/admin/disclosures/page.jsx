"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AdminDisclosuresPage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/disclosures", { authenticated: true });
      setState({ status: "success", items: res.data || [] });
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
        eyebrow="Verification & Disclosure"
        title="Coordinated vulnerability disclosures"
        description="Private vulnerability triage, remediation coordination, retesting, and controlled publication approvals."
        action={<Link className="vs-button vs-button-secondary" href="/admin/system">System overview</Link>}
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading disclosures" />}
        {state.status === "error" && <ErrorState title="Unable to load disclosures" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          state.items.length === 0 ? (
            <EmptyState title="No disclosures yet" description="Submitted coordinated disclosures appear here." />
          ) : (
            <div className="vs-list">
              {state.items.map((d) => (
                <div className="vs-list-row" key={d.id}>
                  <div>
                    <strong>{d.title}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      Org: {d.organization_name || "Unspecified"} · Severity: {d.severity} · Status: {d.status}
                    </p>
                  </div>
                  <Link className="vs-button vs-button-secondary" href={`/admin/disclosures/${d.id}`}>
                    Manage
                  </Link>
                </div>
              ))}
            </div>
          )
        )}
      </section>
    </div>
  );
}
