"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AssuranceAssessmentDetailPage() {
  const { assessmentId } = useParams();
  const [state, setState] = useState({ status: "loading" });
  const [notice, setNotice] = useState("");
  const [reviewForm, setReviewForm] = useState({
    review_type: "independent",
    decision: "approve",
    notes: "",
    conflicts_declared: false,
  });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}`, { authenticated: true });
      setState({ status: "success", data: res.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [assessmentId]);

  useEffect(() => {
    if (assessmentId) load();
  }, [assessmentId, load]);

  const approveScope = async () => {
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/approve-scope`, {
        method: "POST",
        authenticated: true,
      });
      setNotice(`Scope approved. Status: ${res.data.status}.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/reviews`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(reviewForm),
      });
      setNotice(`Review recorded (${res.data.decision}). Assessment status: ${res.data.assessment_status}.`);
      setReviewForm((p) => ({ ...p, notes: "" }));
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Assurance Assessment"
        title={state.data ? `${state.data.organization_name} · ${state.data.product_name}` : "Assessment detail"}
        description="Inspect authorized scope, registered agents, V-SEC weighted scores, independent reviews, certification & consent."
        action={
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <Link className="vs-button vs-button-secondary" href="/assurance/agent">Agents &amp; Packages</Link>
            <Link className="vs-button vs-button-secondary" href={`/assurance/consent/${assessmentId}`}>Consent</Link>
            <Link className="vs-button vs-button-primary" href={`/assurance/reviewer/certification/${assessmentId}`}>Certify</Link>
          </div>
        }
      />

      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p role="status">{notice}</p></section>}
      {state.status === "loading" && <section className="vs-card vs-card-padding"><LoadingState label="Loading assessment details" /></section>}
      {state.status === "error" && <section className="vs-card vs-card-padding"><ErrorState title="Unable to load assessment" description={state.error.message} onRetry={load} /></section>}

      {state.status === "success" && (
        <div style={{ display: "grid", gap: 16 }}>
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Scope &amp; Status ({state.data.status})</h2>
              <button className="vs-button vs-button-primary" type="button" onClick={approveScope}>
                Approve Scope (Reviewer)
              </button>
            </div>
            {state.data.scope && (
              <div>
                <p>{state.data.scope.scope_description}</p>
                <p style={{ fontSize: 12, color: "var(--vs-text-secondary)", marginTop: 6 }}>
                  Assets: {(state.data.scope.authorized_assets || []).join(", ")}
                </p>
              </div>
            )}
          </section>

          <div className="vs-grid-2">
            <section className="vs-card vs-card-padding">
              <h2>V-SEC Score Snapshots ({state.data.scores?.length || 0})</h2>
              <div className="vs-list" style={{ marginTop: 10 }}>
                {(state.data.scores || []).map((s) => (
                  <div className="vs-list-row" key={s.id}>
                    <div>
                      <strong>Score: {s.score}/10 · Band: {s.score_band}</strong>
                      <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                        Mandatory failures: {(s.payload?.mandatory_failures || []).join(", ") || "None"}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
              <h3 style={{ marginTop: 16 }}>Agents ({state.data.agents?.length || 0}) &amp; Packages ({state.data.packages?.length || 0})</h3>
              <p style={{ fontSize: 13, color: "var(--vs-text-secondary)" }}>
                Consent status: <strong>{state.data.publication_consent?.status || "not_requested"}</strong>
              </p>
            </section>

            <section className="vs-card vs-card-padding">
              <h2>Submit Independent Human Review</h2>
              <form className="vs-form" onSubmit={submitReview} style={{ marginTop: 10 }}>
                <div className="vs-field">
                  <label htmlFor="rev-type">Review type</label>
                  <select id="rev-type" value={reviewForm.review_type} onChange={(e) => setReviewForm((p) => ({ ...p, review_type: e.target.value }))}>
                    <option value="independent">independent</option>
                    <option value="technical">technical</option>
                    <option value="methodology">methodology</option>
                  </select>
                </div>
                <div className="vs-field">
                  <label htmlFor="rev-dec">Decision</label>
                  <select id="rev-dec" value={reviewForm.decision} onChange={(e) => setReviewForm((p) => ({ ...p, decision: e.target.value }))}>
                    <option value="approve">approve</option>
                    <option value="request_remediation">request_remediation</option>
                    <option value="reject">reject</option>
                    <option value="defer">defer</option>
                  </select>
                </div>
                <div className="vs-field">
                  <label htmlFor="rev-notes">Notes</label>
                  <textarea id="rev-notes" minLength={5} value={reviewForm.notes} onChange={(e) => setReviewForm((p) => ({ ...p, notes: e.target.value }))} required />
                </div>
                <label style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <input type="checkbox" checked={reviewForm.conflicts_declared} onChange={(e) => setReviewForm((p) => ({ ...p, conflicts_declared: e.target.checked }))} />
                  <span>Conflicts declared</span>
                </label>
                <button className="vs-button vs-button-primary" type="submit">Record review</button>
              </form>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
