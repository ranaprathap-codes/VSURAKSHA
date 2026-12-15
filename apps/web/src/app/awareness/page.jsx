"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { Icon } from "@/components/Icon";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AwarenessPage() {
  const [state, setState] = useState({ status: "loading" });
  const [progress, setProgress] = useState(null);

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [artRes, quizRes] = await Promise.all([
        apiRequest("/api/v1/awareness/articles"),
        apiRequest("/api/v1/awareness/quizzes").catch(() => ({ data: [] })),
      ]);
      setState({
        status: "success",
        articles: artRes?.data || [],
        quizzes: quizRes?.data || [],
      });
    } catch (error) {
      setState({ status: "error", error });
    }
    try {
      const progRes = await apiRequest("/api/v1/awareness/me/progress", { authenticated: true });
      setProgress(progRes?.data || null);
    } catch {
      setProgress(null);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Cyber awareness"
        title="Learn, pass quizzes, earn tokens & badges"
        description="Read verified digital-safety guides, pass comprehension quizzes (4/5 threshold), grow learning streaks, and redeem earned tokens."
        action={
          <div style={{ display: "flex", gap: 8 }}>
            <Link className="vs-button vs-button-secondary" href="/awareness/leaderboard">
              Leaderboard
            </Link>
            <Link className="vs-button vs-button-primary" href="/awareness/rewards">
              Rewards
            </Link>
          </div>
        }
      />

      {progress && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <div className="vs-card-header">
            <h2>Your learning progress</h2>
            <span className="vs-pill">{progress.balance} tokens</span>
          </div>
          <div className="vs-grid-3">
            <div>
              <strong>{progress.streak?.current_streak || 0} days</strong>
              <p style={{ fontSize: 13, color: "var(--vs-text-secondary)" }}>
                Current streak (best {progress.streak?.longest_streak || 0})
              </p>
            </div>
            <div>
              <strong>{progress.streak?.total_passed_quizzes || 0}</strong>
              <p style={{ fontSize: 13, color: "var(--vs-text-secondary)" }}>Passed quizzes</p>
            </div>
            <div>
              <strong>{progress.badges_earned?.length || 0}</strong>
              <p style={{ fontSize: 13, color: "var(--vs-text-secondary)" }}>Badges earned</p>
            </div>
          </div>
        </section>
      )}

      <div className="vs-grid-3">
        {[
          ["Articles", "Published scam awareness guides", "book", "/awareness"],
          ["Top-100 Leaderboard", "Weekly privacy-filtered learner ranks", "check", "/awareness/leaderboard"],
          ["Rewards & Badges", "Redeem earned tokens and track streaks", "bolt", "/awareness/rewards"],
        ].map(([title, copy, icon, href]) => (
          <Link className="vs-card vs-card-padding" href={href} key={title}>
            <span className="vs-module-icon">
              <Icon name={icon} />
            </span>
            <h2 style={{ marginTop: 18, fontSize: 16 }}>{title}</h2>
            <p style={{ color: "var(--vs-text-secondary)", fontSize: 13 }}>{copy}</p>
          </Link>
        ))}
      </div>

      <section className="vs-card vs-card-padding" style={{ marginTop: 16 }}>
        <div className="vs-card-header">
          <h2>Published awareness articles</h2>
          <span className="vs-pill">/api/v1/awareness/articles</span>
        </div>
        {state.status === "loading" && <LoadingState label="Loading awareness library" />}
        {state.status === "error" && (
          <ErrorState
            title="Unable to load articles"
            description={state.error.message}
            onRetry={load}
          />
        )}
        {state.status === "success" && (
          state.articles.length === 0 ? (
            <EmptyState
              title="No published articles"
              description="Articles will appear here once published."
            />
          ) : (
            <div className="vs-list">
              {state.articles.map((art) => {
                const quiz = state.quizzes.find((q) => q.article_id === art.id);
                return (
                  <div className="vs-list-row" key={art.id}>
                    <div>
                      <Link href={`/awareness/articles/${art.slug}`}>
                        <strong>{art.title}</strong>
                      </Link>
                      <p style={{ marginTop: 4 }}>{art.summary}</p>
                      <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                        <span className="vs-pill">{art.category}</span>
                        {quiz && <span className="vs-pill">{quiz.question_count} questions · Pass {quiz.pass_percentage}%</span>}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <Link className="vs-button vs-button-secondary" href={`/awareness/articles/${art.slug}`}>
                        Read article
                      </Link>
                      {quiz && (
                        <Link
                          className="vs-button vs-button-primary"
                          href={`/awareness/articles/${art.slug}/quiz?quizId=${quiz.id}`}
                        >
                          Take quiz
                        </Link>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )
        )}
      </section>
    </div>
  );
}
