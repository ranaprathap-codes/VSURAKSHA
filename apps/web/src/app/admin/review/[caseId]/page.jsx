"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportAccessError from "@/components/ReportAccessError";
import { LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";
import { getReport, REPORT_DECISIONS, reportErrorMessage, validateDecision } from "@/lib/reports";

export default function ReviewCase() {
  const { caseId } = useParams();
  const [state, setState] = useState({ status: "loading" });
  const [decision, setDecision] = useState("");
  const [reason, setReason] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const result = await apiRequest(`/api/v1/reports/${encodeURIComponent(caseId)}`, { authenticated: true });
      setState({ status: "success", report: getReport(result) });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [caseId]);
  useEffect(() => { load(); }, [load]);

  const submitDecision = async (event) => {
    event.preventDefault();
    const errors = validateDecision({ decision, reason });
    if (Object.keys(errors).length) {
      setFormError(Object.values(errors)[0]);
      return;
    }
    setFormError("");
    setSaving(true);
    try {
      const result = await apiRequest(`/api/v1/reports/${encodeURIComponent(caseId)}/decisions`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ decision, reason: reason.trim() }),
      });
      setState({ status: "success", report: getReport(result), decisionSaved: true });
      setDecision("");
      setReason("");
    } catch (error) {
      setFormError(`${reportErrorMessage(error)}${error.requestId ? ` Request ID: ${error.requestId}` : ""}`);
    } finally {
      setSaving(false);
    }
  };
  const report = state.report;

  return (
    <div className="vs-page">
      <PageHeader eyebrow="Verification" title="Review report" description="Only authorized moderators and analysts can view or decide this report. Decisions are human-authored and state transitions are enforced by the API." action={<Link className="vs-button vs-button-secondary" href="/admin/review">Queue</Link>} />
      <section className="vs-card vs-card-padding" aria-live="polite">
        {state.status === "loading" && <LoadingState label="Loading report for review" />}
        {state.status === "error" && <ReportAccessError error={state.error} onRetry={load} />}
        {state.status === "success" && report && (
          <>
            <div className="vs-card-header"><h2>{report.title}</h2><span className="vs-pill">{report.submission_status.replaceAll("_", " ")}</span></div>
            <dl className="vs-report-fields">
              <div><dt>Reference</dt><dd>{report.id}</dd></div>
              <div><dt>Category</dt><dd>{report.category.replaceAll("_", " ")}</dd></div>
              <div><dt>Reporter</dt><dd>{report.reporter_user_id || "Not disclosed"}</dd></div>
              <div><dt>Visibility</dt><dd>{report.visibility}</dd></div>
              <div><dt>Submitted</dt><dd>{new Date(report.submitted_at).toLocaleString()}</dd></div>
            </dl>
            <p className="vs-report-description">{report.description}</p>
            {state.decisionSaved && <p className="vs-success" role="status">Decision saved. The report status shown above is from the server response.</p>}
            <form className="vs-form vs-decision-form" onSubmit={submitDecision}>
              <h3>Record a decision</h3>
              <div className="vs-field">
                <label htmlFor="decision">Decision</label>
                <select id="decision" required value={decision} onChange={(event) => setDecision(event.target.value)}>
                  <option value="">Select decision</option>
                  {REPORT_DECISIONS.map((value) => <option value={value} key={value}>{value.replaceAll("_", " ")}</option>)}
                </select>
              </div>
              <div className="vs-field">
                <label htmlFor="reason">Reason</label>
                <textarea id="reason" minLength={10} maxLength={2000} required value={reason} onChange={(event) => setReason(event.target.value)} />
                <span>10–2,000 characters; a reason is required for every decision.</span>
              </div>
              {formError && <p className="vs-field-error" role="alert">{formError}</p>}
              <p className="vs-form-notice">No assignment, publication, or appeal operation is available here. The backend enforces state transitions and prevents self-review. Decisions cannot be retried automatically.</p>
              <button className="vs-button vs-button-primary" type="submit" disabled={saving}>{saving ? "Saving…" : "Save decision"}</button>
            </form>
          </>
        )}
      </section>
    </div>
  );
}
