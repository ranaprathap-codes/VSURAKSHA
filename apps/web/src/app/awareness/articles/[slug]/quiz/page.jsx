"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

function QuizRunner() {
  const { slug } = useParams();
  const searchParams = useSearchParams();
  const requestedQuizId = searchParams.get("quizId");

  const [state, setState] = useState({ status: "loading" });
  const [attemptId, setAttemptId] = useState("");
  const [answers, setAnswers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [submitError, setSubmitError] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    setResult(null);
    setAnswers({});
    setSubmitError("");
    try {
      const artRes = await apiRequest(`/api/v1/awareness/articles/${slug}`);
      const qid = requestedQuizId || artRes.data?.quizzes?.[0]?.id;
      if (!qid) {
        throw new Error("No published quiz is linked to this article yet.");
      }
      const quizRes = await apiRequest(`/api/v1/awareness/quizzes/${qid}`, { authenticated: true });
      const attemptRes = await apiRequest(`/api/v1/awareness/quizzes/${qid}/attempts`, {
        method: "POST",
        authenticated: true,
      });
      setAttemptId(attemptRes.data.attempt_id);
      setState({ status: "success", article: artRes.data, quiz: quizRes.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [slug, requestedQuizId]);

  useEffect(() => {
    if (slug) load();
  }, [slug, load]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitError("");
    try {
      const payload = {
        answers: Object.entries(answers).map(([question_id, option_id]) => ({
          question_id,
          option_id,
        })),
      };
      const res = await apiRequest(`/api/v1/awareness/attempts/${attemptId}/submit`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(payload),
      });
      setResult(res.data);
    } catch (error) {
      setSubmitError(error.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Cyber awareness"
        title={state.quiz?.title || "Comprehension quiz"}
        description="Server-authoritative quiz evaluation. Pass with 4/5 (80%) to earn tokens, streaks, and badges."
        action={
          <Link className="vs-button vs-button-secondary" href={`/awareness/articles/${slug}`}>
            Back to article
          </Link>
        }
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Preparing quiz attempt" />}
        {state.status === "error" && (
          <ErrorState
            title="Could not start quiz"
            description={state.error.message}
            onRetry={load}
          />
        )}
        {state.status === "success" && result && (
          <div style={{ display: "grid", gap: 12 }}>
            <h2>{result.passed ? "Quiz passed!" : "Keep practicing"}</h2>
            <p>
              Score: <strong>{result.correct_count}/{result.total_questions}</strong> ({result.percentage}%)
              {result.tokens_awarded > 0 && ` · +${result.tokens_awarded} tokens awarded`}
            </p>
            {result.streak && (
              <p>
                Streak: <strong>{result.streak.current_streak} days</strong> · Total passed: {result.streak.total_passed_quizzes}
              </p>
            )}
            {result.badges_awarded?.length > 0 && (
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {result.badges_awarded.map((b) => (
                  <span className="vs-pill" key={b.id}>Badge unlocked: {b.name}</span>
                ))}
              </div>
            )}
            <div style={{ display: "flex", gap: 8 }}>
              <button className="vs-button vs-button-secondary" onClick={load} type="button">
                Try another attempt
              </button>
              <Link className="vs-button vs-button-primary" href="/awareness/rewards">
                View rewards & badges
              </Link>
            </div>
          </div>
        )}
        {state.status === "success" && !result && (
          <form onSubmit={handleSubmit} style={{ display: "grid", gap: 20 }}>
            {state.quiz.questions.map((q, idx) => (
              <fieldset key={q.id} style={{ border: "1px solid var(--vs-border, #e2e8f0)", borderRadius: 8, padding: 14 }}>
                <legend style={{ fontWeight: 600 }}>
                  {idx + 1}. {q.question_text}
                </legend>
                <div style={{ display: "grid", gap: 8, marginTop: 8 }}>
                  {q.options.map((opt) => (
                    <label key={opt.id} style={{ display: "flex", gap: 8, alignItems: "center", cursor: "pointer" }}>
                      <input
                        type="radio"
                        name={q.id}
                        value={opt.id}
                        checked={answers[q.id] === opt.id}
                        onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: opt.id }))}
                        required
                      />
                      <span>{opt.option_text}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
            ))}
            {submitError && <p style={{ color: "#b91c1c" }}>{submitError}</p>}
            <button className="vs-button vs-button-primary" type="submit" disabled={submitting}>
              {submitting ? "Grading…" : "Submit answers"}
            </button>
          </form>
        )}
      </section>
    </div>
  );
}

export default function ArticleQuizPage() {
  return (
    <Suspense fallback={<div className="vs-page"><LoadingState label="Loading quiz" /></div>}>
      <QuizRunner />
    </Suspense>
  );
}
