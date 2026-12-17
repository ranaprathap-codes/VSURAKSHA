"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function CommunityPage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [collabRes, solRes] = await Promise.all([
        apiRequest("/api/v1/network/collaborations").catch(() => ({ data: [] })),
        apiRequest("/api/v1/exchange/solutions").catch(() => ({ data: [] })),
      ]);
      setState({
        status: "success",
        collaborations: collabRes.data || [],
        solutions: solRes.data || [],
      });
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
        eyebrow="Network & Community"
        title="Researcher collaboration & verified solutions"
        description="Explore published Scam Solution Exchange guidance alongside researcher analyses and threat correlations."
        action={
          <div style={{ display: "flex", gap: 8 }}>
            <Link className="vs-button vs-button-secondary" href="/community/new">
              Share note
            </Link>
            <Link className="vs-button vs-button-primary" href="/exchange">
              Solution Exchange
            </Link>
          </div>
        }
      />

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding">
          <LoadingState label="Loading community insights" />
        </section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Unable to load community" description={state.error.message} onRetry={load} />
        </section>
      )}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Published scam solutions</h2>
              <span className="vs-pill">{state.solutions.length}</span>
            </div>
            {state.solutions.length === 0 ? (
              <EmptyState title="No public solutions yet" description="Verified solutions from the Exchange appear here." />
            ) : (
              <div className="vs-list">
                {state.solutions.slice(0, 10).map((s) => (
                  <div className="vs-list-row" key={s.id}>
                    <div>
                      <strong>{s.solution_ref} · {s.sanitized_public_title || s.title}</strong>
                      <p>{s.sanitized_public_summary || s.summary}</p>
                      <span className="vs-pill">
                        {s.source_type === "organization_verified"
                          ? `Verified by ${s.organization_name || "Organization"}`
                          : "Community Suggestion"}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Researcher collaboration notes</h2>
              <span className="vs-pill">{state.collaborations.length}</span>
            </div>
            {state.collaborations.length === 0 ? (
              <EmptyState title="No collaboration notes yet" description="Verified researchers can submit threat notes." />
            ) : (
              <div className="vs-list">
                {state.collaborations.map((c) => (
                  <div className="vs-list-row" key={c.id}>
                    <div>
                      <Link href={`/community/${c.id}`}><strong>{c.title}</strong></Link>
                      <p>{c.body}</p>
                      <span className="vs-pill">{c.contribution_type} · {c.author_name}</span>
                    </div>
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
