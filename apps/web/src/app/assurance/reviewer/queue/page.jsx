"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AssuranceReviewerQueuePage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/assurance/assessments", { authenticated: true });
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
        eyebrow="Assurance Reviewer"
        title="Assessment review queue"
        description="Approve assessment scopes, review V-SEC metric evidence independently, and prepare human certification decisions."
        action={<Link className="vs-button vs-button-secondary" href="/assurance">Assurance Portal</Link>}
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading assessments queue" />}
        {state.status === "error" && <ErrorState title="Unable to load assessments" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          state.items.length === 0 ? (
            <EmptyState title="No assessments in queue" description="Assessment requests will appear here." />
          ) : (
            <div className="vs-list">
              {state.items.map((a) => (
                <div className="vs-list-row" key={a.id}>
                  <div>
                    <strong>{a.organization_name} · {a.product_name} ({a.product_version})</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Status: {a.status}</p>
                  </div>
                  <Link className="vs-button vs-button-primary" href={`/assurance/reviewer/${a.id}`}>
                    Review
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
