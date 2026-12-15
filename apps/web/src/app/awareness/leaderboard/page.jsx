"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function LeaderboardPage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/awareness/leaderboard?limit=100");
      setState({ status: "success", leaderboard: res.data });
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
        eyebrow="Cyber awareness"
        title="Weekly top-100 leaderboard"
        description="Privacy-filtered weekly awareness rankings using learner handles and verified earned tokens."
        action={
          <div style={{ display: "flex", gap: 8 }}>
            <Link className="vs-button vs-button-secondary" href="/awareness">
              Articles
            </Link>
            <Link className="vs-button vs-button-primary" href="/awareness/rewards">
              Rewards
            </Link>
          </div>
        }
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading leaderboard" />}
        {state.status === "error" && (
          <ErrorState title="Unable to load leaderboard" description={state.error.message} onRetry={load} />
        )}
        {state.status === "success" && (
          state.leaderboard.entries.length === 0 ? (
            <EmptyState
              title="No weekly entries yet"
              description="Pass an awareness quiz to appear on the current weekly leaderboard."
            />
          ) : (
            <div className="vs-list">
              {state.leaderboard.entries.map((entry) => (
                <div className="vs-list-row" key={entry.user_id}>
                  <div>
                    <strong>
                      #{entry.rank} · {entry.display_name}
                    </strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      @{entry.username}
                    </p>
                  </div>
                  <span className="vs-pill">{entry.score} tokens</span>
                </div>
              ))}
            </div>
          )
        )}
      </section>
    </div>
  );
}
