"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { DemoBadge, ProvenanceBadge, StagePill } from "@/components/exchange/ProvenanceBadge";
import { WorkflowTimeline } from "@/components/exchange/WorkflowTimeline";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

export function SolutionDetailView({ solutionRef }) {
  const { token, actor } = useSession();
  const [solution, setSolution] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [rating, setRating] = useState(5);
  const [isHelpful, setIsHelpful] = useState(true);
  const [feedbackNote, setFeedbackNote] = useState("");
  const [ratingMsg, setRatingMsg] = useState("");

  const [commentBody, setCommentBody] = useState("");
  const [commentMsg, setCommentMsg] = useState("");

  const [shareStatus, setShareStatus] = useState("");

  const [showCorrection, setShowCorrection] = useState(false);
  const [correctionForm, setCorrectionForm] = useState({
    revision_type: "correction",
    title: "",
    summary: "",
    change_reason: "",
    contains_sensitive_claims: false,
  });
  const [correctionMsg, setCorrectionMsg] = useState("");

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await exchangeApi.getSolutionDetail(solutionRef, token);
      setSolution(res.data);
      setCorrectionForm((prev) => ({
        ...prev,
        title: res.data.title || "",
        summary: res.data.summary || "",
      }));
    } catch (err) {
      setError(err.message || "Could not load solution.");
    } finally {
      setLoading(false);
    }
  }, [solutionRef, token]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  async function handleShare() {
    if (!solution) return;
    try {
      const res = await exchangeApi.shareSolution(solution.id);
      setSolution((s) => (s ? { ...s, share_count: res.data.share_count } : s));
      if (typeof navigator !== "undefined" && navigator.clipboard) {
        await navigator.clipboard.writeText(window.location.href).catch(() => {});
      }
      setShareStatus("Link copied & share recorded.");
    } catch {
      setShareStatus("Could not record share.");
    }
  }

  async function handleRate(e) {
    e.preventDefault();
    if (!token || !solution) {
      setRatingMsg("Connect your session to rate solutions.");
      return;
    }
    setRatingMsg("");
    try {
      const res = await exchangeApi.rateSolution(
        solution.id,
        { rating: Number(rating), is_helpful: isHelpful, feedback_note: feedbackNote || null },
        token
      );
      setSolution((s) =>
        s
          ? {
              ...s,
              average_rating: res.data.average_rating,
              rating_count: res.data.rating_count,
              helpful_count: res.data.helpful_count,
            }
          : s
      );
      setRatingMsg("Thank you! Your rating has been recorded.");
    } catch (err) {
      setRatingMsg(err.message || "Rating failed.");
    }
  }

  async function handleComment(e) {
    e.preventDefault();
    if (!token || !solution) {
      setCommentMsg("Connect your session to join the discussion.");
      return;
    }
    setCommentMsg("");
    try {
      const res = await exchangeApi.addSolutionComment(
        solution.id,
        { body: commentBody },
        token
      );
      setCommentBody("");
      if (res.data.moderation_status === "pending") {
        setCommentMsg("Your comment contains links or sensitive claims and is queued for moderator review.");
      } else {
        setCommentMsg("Comment posted.");
        await loadDetail();
      }
    } catch (err) {
      setCommentMsg(err.message || "Could not post comment.");
    }
  }

  async function handleCorrection(e) {
    e.preventDefault();
    if (!token || !solution) return;
    setCorrectionMsg("");
    try {
      const res = await exchangeApi.submitCorrection(
        solution.id,
        {
          revision_type: correctionForm.revision_type,
          title: correctionForm.title,
          summary: correctionForm.summary,
          recovery_steps: solution.recovery_steps || [],
          prevention_steps: solution.prevention_steps || [],
          corrective_actions: solution.corrective_actions || [],
          change_reason: correctionForm.change_reason,
          contains_sensitive_claims: correctionForm.contains_sensitive_claims,
        },
        token
      );
      setCorrectionMsg(
        `Correction v${res.data.version_number} submitted for V SURAKSHA human review.`
      );
      setShowCorrection(false);
      await loadDetail();
    } catch (err) {
      setCorrectionMsg(err.message || "Could not submit correction.");
    }
  }

  if (loading) {
    return <div className="vs-surface p-8 text-sm">Loading solution details...</div>;
  }

  if (error || !solution) {
    return (
      <div className="vs-surface space-y-3 p-8">
        <p className="text-sm text-[var(--vs-color-danger)]">{error || "Solution not found."}</p>
        <Link href="/exchange" className="text-sm font-semibold text-[var(--vs-color-primary)]">
          ← Back to Scam Solution Exchange
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <Link href="/exchange" className="text-sm font-medium text-[var(--vs-color-primary)] hover:underline">
          ← Back to Scam Solution Exchange
        </Link>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleShare}
            className="rounded-lg border border-[var(--vs-border)] bg-white px-3 py-1.5 text-xs font-semibold hover:bg-[var(--vs-bg-subtle)]"
          >
            Share Solution ({solution.share_count})
          </button>
          {shareStatus ? <span className="text-xs text-[var(--vs-color-verified)]">{shareStatus}</span> : null}
        </div>
      </div>

      <article className="vs-surface space-y-6 p-6 sm:p-8">
        <div className="flex flex-wrap items-center gap-2">
          <ProvenanceBadge
            sourceType={solution.source_type}
            organizationName={solution.organization?.display_name}
          />
          {solution.is_demo ? <DemoBadge /> : null}
          <span className="rounded-full bg-[var(--vs-bg-subtle)] px-2.5 py-0.5 text-xs font-mono">
            {solution.solution_ref} · v{solution.current_version}
          </span>
          {solution.case_trace?.workflow_stage ? (
            <StagePill stage={solution.case_trace.workflow_stage} />
          ) : null}
        </div>

        <div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{solution.title}</h1>
          <p className="mt-3 text-sm leading-relaxed text-[var(--vs-text-secondary)]">
            {solution.summary}
          </p>
        </div>

        {solution.source_type === "community_suggestion" ? (
          <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-3.5 text-xs text-blue-900">
            <strong>Community Suggestion Notice:</strong> This guidance was contributed by a community
            member or independent researcher and verified for public safety by V SURAKSHA moderators.
            It is distinct from official organization-issued remediation.
          </div>
        ) : (
          <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-3.5 text-xs text-teal-900">
            <strong>Verified Organization Attribution:</strong> Published in collaboration with{" "}
            <strong>{solution.organization?.display_name}</strong> and independently reviewed by V SURAKSHA.
          </div>
        )}

        <div className="grid gap-6 md:grid-cols-3">
          <div className="rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-4">
            <h2 className="text-sm font-semibold">Recovery Guidance</h2>
            {solution.recovery_steps?.length ? (
              <ol className="mt-2 list-decimal space-y-1.5 pl-4 text-xs text-[var(--vs-text-secondary)]">
                {solution.recovery_steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>
            ) : (
              <p className="mt-2 text-xs text-[var(--vs-text-secondary)]">No specific recovery steps listed.</p>
            )}
          </div>

          <div className="rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-4">
            <h2 className="text-sm font-semibold">Prevention Guidance</h2>
            {solution.prevention_steps?.length ? (
              <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-[var(--vs-text-secondary)]">
                {solution.prevention_steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-xs text-[var(--vs-text-secondary)]">No prevention steps listed.</p>
            )}
          </div>

          <div className="rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-4">
            <h2 className="text-sm font-semibold">Organization Corrective Actions</h2>
            {solution.corrective_actions?.length ? (
              <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-[var(--vs-text-secondary)]">
                {solution.corrective_actions.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-xs text-[var(--vs-text-secondary)]">None recorded for this submission.</p>
            )}
          </div>
        </div>

        {solution.evidence_summary?.length > 0 ? (
          <div className="rounded-xl border border-[var(--vs-border)] p-4">
            <h2 className="text-sm font-semibold">Supporting Evidence (Sanitized Metadata)</h2>
            <ul className="mt-2 space-y-1 text-xs text-[var(--vs-text-secondary)]">
              {solution.evidence_summary.map((ev) => (
                <li key={ev.id}>
                  • {ev.public_caption} ({ev.media_type}, scan: {ev.scan_status})
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {solution.case_trace ? (
          <div className="space-y-3 border-t border-[var(--vs-border)] pt-5">
            <h2 className="text-base font-semibold">Report-to-Resolution Traceability</h2>
            <WorkflowTimeline
              currentStage={solution.case_trace.workflow_stage}
              milestones={solution.case_trace.milestones}
            />
          </div>
        ) : null}
      </article>

      <section className="grid gap-6 md:grid-cols-2">
        <div className="vs-surface space-y-4 p-6">
          <h2 className="text-base font-semibold">Community Rating &amp; Effectiveness</h2>
          <p className="text-sm text-[var(--vs-text-secondary)]">
            Average score: <strong>★ {Number(solution.average_rating || 0).toFixed(1)}</strong> from{" "}
            {solution.rating_count} ratings ({solution.helpful_count} found this helpful)
          </p>
          <form onSubmit={handleRate} className="space-y-3">
            <div className="flex items-center gap-4 text-sm">
              <label className="font-medium">
                Rating:
                <select
                  value={rating}
                  onChange={(e) => setRating(e.target.value)}
                  className="ml-2 rounded-lg border border-[var(--vs-border)] px-2 py-1"
                >
                  {[5, 4, 3, 2, 1].map((n) => (
                    <option key={n} value={n}>
                      {n} ★
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex items-center gap-1.5 text-xs">
                <input
                  type="checkbox"
                  checked={isHelpful}
                  onChange={(e) => setIsHelpful(e.target.checked)}
                />
                Helpful solution
              </label>
            </div>
            <input
              type="text"
              value={feedbackNote}
              onChange={(e) => setFeedbackNote(e.target.value)}
              placeholder="Optional short effectiveness note"
              className="w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-xs"
            />
            {ratingMsg ? <p className="text-xs text-[var(--vs-color-verified)]">{ratingMsg}</p> : null}
            <button
              type="submit"
              className="rounded-lg bg-[var(--vs-color-primary)] px-3.5 py-1.5 text-xs font-semibold text-white"
            >
              Submit Rating
            </button>
          </form>
        </div>

        <div className="vs-surface space-y-4 p-6">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold">Publication &amp; Correction History</h2>
            {actor ? (
              <button
                type="button"
                onClick={() => setShowCorrection((v) => !v)}
                className="text-xs font-semibold text-[var(--vs-color-primary)] hover:underline"
              >
                {showCorrection ? "Cancel" : "Propose Correction"}
              </button>
            ) : null}
          </div>

          {correctionMsg ? (
            <p className="text-xs font-medium text-[var(--vs-color-verified)]">{correctionMsg}</p>
          ) : null}

          {showCorrection ? (
            <form onSubmit={handleCorrection} className="space-y-2.5 rounded-xl bg-[var(--vs-bg-subtle)] p-3.5">
              <select
                value={correctionForm.revision_type}
                onChange={(e) =>
                  setCorrectionForm((f) => ({ ...f, revision_type: e.target.value }))
                }
                className="w-full rounded-lg border border-[var(--vs-border)] bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="correction">Correction</option>
                <option value="update">Update</option>
              </select>
              <input
                type="text"
                required
                minLength={5}
                value={correctionForm.title}
                onChange={(e) => setCorrectionForm((f) => ({ ...f, title: e.target.value }))}
                className="w-full rounded-lg border border-[var(--vs-border)] bg-white px-2.5 py-1.5 text-xs"
              />
              <textarea
                required
                minLength={20}
                rows={3}
                value={correctionForm.summary}
                onChange={(e) => setCorrectionForm((f) => ({ ...f, summary: e.target.value }))}
                className="w-full rounded-lg border border-[var(--vs-border)] bg-white px-2.5 py-1.5 text-xs"
              />
              <input
                type="text"
                required
                minLength={3}
                value={correctionForm.change_reason}
                onChange={(e) => setCorrectionForm((f) => ({ ...f, change_reason: e.target.value }))}
                placeholder="Reason for update or correction"
                className="w-full rounded-lg border border-[var(--vs-border)] bg-white px-2.5 py-1.5 text-xs"
              />
              <button
                type="submit"
                className="rounded-lg bg-[var(--vs-color-primary)] px-3 py-1.5 text-xs font-semibold text-white"
              >
                Submit for Review
              </button>
            </form>
          ) : null}

          <ul className="space-y-2.5 text-xs">
            {(solution.revisions || []).map((rev) => (
              <li key={rev.id} className="rounded-lg border border-[var(--vs-border)] p-3">
                <div className="flex items-center justify-between font-semibold">
                  <span>
                    v{rev.version_number} · {rev.revision_type}
                  </span>
                  <span className="capitalize text-[var(--vs-text-secondary)]">
                    {rev.review_status.replace("_", " ")}
                  </span>
                </div>
                <p className="mt-1 text-[var(--vs-text-secondary)]">{rev.change_reason}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="vs-surface space-y-4 p-6">
        <h2 className="text-base font-semibold">Community Discussion</h2>
        <form onSubmit={handleComment} className="space-y-2.5">
          <textarea
            required
            minLength={2}
            maxLength={4000}
            rows={2}
            value={commentBody}
            onChange={(e) => setCommentBody(e.target.value)}
            placeholder="Share verified observations or ask questions (avoid personal details)."
            className="w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
          />
          {commentMsg ? <p className="text-xs text-[var(--vs-color-verified)]">{commentMsg}</p> : null}
          <button
            type="submit"
            className="rounded-lg bg-[var(--vs-color-primary)] px-4 py-1.5 text-xs font-semibold text-white"
          >
            Post Comment
          </button>
        </form>

        <div className="space-y-3 pt-2">
          {(solution.comments || []).length === 0 ? (
            <p className="text-xs text-[var(--vs-text-secondary)]">No approved comments yet.</p>
          ) : (
            solution.comments.map((c) => (
              <div key={c.id} className="rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-3.5">
                <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--vs-text-secondary)]">
                  <span className="font-semibold text-[var(--vs-text-primary)]">{c.author_name}</span>
                  {c.organization_name ? (
                    <span className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-800">
                      {c.organization_name}
                    </span>
                  ) : null}
                  <span>· {new Date(c.created_at).toLocaleString()}</span>
                </div>
                <p className="mt-1.5 text-sm text-[var(--vs-text-primary)]">{c.body}</p>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
