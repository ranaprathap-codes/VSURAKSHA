"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function ResearcherProfilePage() {
  const { username } = useParams();
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest(`/api/v1/network/researchers/${username}`);
      setState({ status: "success", profile: res.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [username]);

  useEffect(() => {
    if (username) load();
  }, [username, load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Researcher profile"
        title={state.profile?.display_name || `@${username}`}
        description={state.profile?.bio || "Verified public contributor profile."}
        action={
          <Link className="vs-button vs-button-secondary" href="/community">
            Community
          </Link>
        }
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading researcher profile" />}
        {state.status === "error" && (
          <ErrorState title="Researcher profile not found" description={state.error.message} onRetry={load} />
        )}
        {state.status === "success" && (
          <div style={{ display: "grid", gap: 16 }}>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <span className="vs-pill">@{state.profile.username}</span>
              <span className="vs-pill">{state.profile.published_solutions_count} published solutions</span>
              <span className="vs-pill">{state.profile.collaborations_count} research notes</span>
            </div>
            {state.profile.recent_solutions?.length > 0 && (
              <div>
                <h3>Published contributions</h3>
                <div className="vs-list" style={{ marginTop: 8 }}>
                  {state.profile.recent_solutions.map((s) => (
                    <div className="vs-list-row" key={s.id}>
                      <div>
                        <strong>{s.solution_ref} · {s.title}</strong>
                        <span className="vs-pill" style={{ marginLeft: 8 }}>{s.category}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
