"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function ArticleReader() {
  const { slug } = useParams();
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest(`/api/v1/awareness/articles/${slug}`);
      setState({ status: "success", article: res.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [slug]);

  useEffect(() => {
    if (slug) load();
  }, [slug, load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Cyber awareness"
        title={state.article?.title || "Article reader"}
        description={state.article?.summary || "Read verified digital safety guidance."}
        action={
          <Link className="vs-button vs-button-secondary" href="/awareness">
            All articles
          </Link>
        }
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading article" />}
        {state.status === "error" && (
          <ErrorState title="Unable to load article" description={state.error.message} onRetry={load} />
        )}
        {state.status === "success" && (
          <div style={{ display: "grid", gap: 16 }}>
            <div style={{ display: "flex", gap: 8 }}>
              <span className="vs-pill">{state.article.category}</span>
              {state.article.published_at && (
                <span className="vs-pill">
                  Published {new Date(state.article.published_at).toLocaleDateString()}
                </span>
              )}
            </div>
            <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.7 }}>{state.article.content}</div>
            {state.article.quizzes?.length > 0 && (
              <div className="vs-card vs-card-padding" style={{ background: "var(--vs-bg-subtle, #f8fafc)" }}>
                <h3>Comprehension quizzes</h3>
                <div className="vs-list" style={{ marginTop: 8 }}>
                  {state.article.quizzes.map((q) => (
                    <div className="vs-list-row" key={q.id}>
                      <div>
                        <strong>{q.title}</strong>
                        <p>{q.question_count} questions · Passing score: {q.pass_percentage}%</p>
                      </div>
                      <Link
                        className="vs-button vs-button-primary"
                        href={`/awareness/articles/${slug}/quiz?quizId=${q.id}`}
                      >
                        Start quiz
                      </Link>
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
