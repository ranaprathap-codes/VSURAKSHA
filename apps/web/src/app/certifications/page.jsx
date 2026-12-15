"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function CertificationsPage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/certifications");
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
        eyebrow="Assurance & Verification"
        title="Public V-SEC certifications"
        description="Directory of human-approved V-SEC certifications published strictly with explicit organization consent."
        action={
          <Link className="vs-button vs-button-primary" href="/assurance">
            Assurance Portal
          </Link>
        }
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading public certifications" />}
        {state.status === "error" && (
          <ErrorState title="Unable to load certifications" description={state.error.message} onRetry={load} />
        )}
        {state.status === "success" && (
          state.items.length === 0 ? (
            <EmptyState
              title="No published certifications yet"
              description="Certified organizations appear here once human certification approval completes and explicit publication consent is granted."
            />
          ) : (
            <div className="vs-list">
              {state.items.map((c) => (
                <div className="vs-list-row" key={c.id}>
                  <div>
                    <strong>
                      {c.certification_reference} · {c.organization_name} — {c.product_name}
                    </strong>
                    <p style={{ marginTop: 4 }}>{c.scope_summary}</p>
                    <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                      <span className="vs-pill">Status: {c.status}</span>
                      {c.vsec_score !== undefined && <span className="vs-pill">V-SEC: {c.vsec_score}/10</span>}
                      {c.score_band && <span className="vs-pill">Band: {c.score_band}</span>}
                    </div>
                  </div>
                  <Link
                    className="vs-button vs-button-secondary"
                    href={`/certifications/${c.certification_reference}`}
                  >
                    Verify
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
