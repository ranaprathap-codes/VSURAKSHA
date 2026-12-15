"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function RewardsPage() {
  const [state, setState] = useState({ status: "loading" });
  const [progress, setProgress] = useState(null);
  const [notice, setNotice] = useState("");
  const [claimingId, setClaimingId] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [rewardsRes, badgesRes] = await Promise.all([
        apiRequest("/api/v1/awareness/rewards"),
        apiRequest("/api/v1/awareness/badges"),
      ]);
      setState({
        status: "success",
        rewards: rewardsRes.data || [],
        badges: badgesRes.data || [],
      });
    } catch (error) {
      setState({ status: "error", error });
    }
    try {
      const progRes = await apiRequest("/api/v1/awareness/me/progress", { authenticated: true });
      setProgress(progRes.data);
    } catch {
      setProgress(null);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const claim = async (rewardId) => {
    setClaimingId(rewardId);
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/awareness/rewards/${rewardId}/claim`, {
        method: "POST",
        authenticated: true,
        headers: { "Idempotency-Key": `ui-${rewardId}-${Date.now()}` },
      });
      setNotice(`Claimed ${res.data.reward_name} for ${res.data.token_cost} tokens.`);
      await load();
    } catch (error) {
      setNotice(error.message);
    } finally {
      setClaimingId("");
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Cyber awareness"
        title="Rewards, badges & tokens"
        description="Earn tokens by passing quizzes and completing educational simulations, then claim rewards."
        action={
          <Link className="vs-button vs-button-secondary" href="/awareness">
            Back to Awareness
          </Link>
        }
      />

      {notice && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <p role="status">{notice}</p>
        </section>
      )}

      {progress && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <div className="vs-card-header">
            <h2>My balance & earned badges</h2>
            <span className="vs-pill">{progress.balance} tokens</span>
          </div>
          <p style={{ fontSize: 13, color: "var(--vs-text-secondary)" }}>
            Current streak: {progress.streak?.current_streak || 0} days · Passed quizzes: {progress.streak?.total_passed_quizzes || 0}
          </p>
          <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
            {progress.badges_earned?.length ? (
              progress.badges_earned.map((b) => (
                <span className="vs-pill" key={b.id}>
                  ✓ {b.name}
                </span>
              ))
            ) : (
              <span className="vs-pill">No badges earned yet</span>
            )}
          </div>
        </section>
      )}

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding">
          <LoadingState label="Loading rewards & badge catalog" />
        </section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Unable to load rewards" description={state.error.message} onRetry={load} />
        </section>
      )}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Rewards catalogue</h2>
              <span className="vs-pill">{state.rewards.length} available</span>
            </div>
            {state.rewards.length === 0 ? (
              <EmptyState title="No active rewards" description="Check back soon for new rewards." />
            ) : (
              <div className="vs-list">
                {state.rewards.map((rw) => (
                  <div className="vs-list-row" key={rw.id}>
                    <div>
                      <strong>{rw.name}</strong>
                      <p>{rw.description}</p>
                      <span className="vs-pill">{rw.token_cost} tokens · Stock: {rw.stock_quantity}</span>
                    </div>
                    <button
                      className="vs-button vs-button-primary"
                      type="button"
                      disabled={claimingId === rw.id || rw.stock_quantity <= 0}
                      onClick={() => claim(rw.id)}
                    >
                      {claimingId === rw.id ? "Claiming…" : "Claim"}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Badge milestones</h2>
              <span className="vs-pill">{state.badges.length}</span>
            </div>
            <div className="vs-list">
              {state.badges.map((b) => (
                <div className="vs-list-row" key={b.id}>
                  <div>
                    <strong>{b.name}</strong>
                    <p>{b.description}</p>
                  </div>
                  <span className="vs-pill">{b.badge_type}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
