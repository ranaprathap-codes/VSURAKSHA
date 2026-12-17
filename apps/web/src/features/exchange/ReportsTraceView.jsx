"use client";

import { useCallback, useEffect, useState } from "react";
import { ProvenanceBadge, StagePill } from "@/components/exchange/ProvenanceBadge";
import { WorkflowTimeline } from "@/components/exchange/WorkflowTimeline";
import { apiRequest } from "@/lib/api";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

async function sha256HexFromFile(file) {
  const buffer = await file.arrayBuffer();
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function ReportsTraceView() {
  const { token, actor } = useSession();
  const [reports, setReports] = useState([]);
  const [selectedTrace, setSelectedTrace] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [submitMsg, setSubmitMsg] = useState("");

  const [includeSolution, setIncludeSolution] = useState(false);
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [evidenceState, setEvidenceState] = useState({ status: "idle", message: "" });
  const [form, setForm] = useState({
    category: "upi_payment_fraud",
    title: "",
    description: "",
    channel: "messaging_application",
    region_code: "IN",
    is_ongoing: "unsure",
    proposed_title: "",
    proposed_summary: "",
  });

  const loadReports = useCallback(async () => {
    if (!token) {
      setReports([]);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await exchangeApi.listMyReports(token);
      setReports(res.data || []);
    } catch (err) {
      setError(err.message || "Could not load your reports.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  async function handleInspectTrace(reportId) {
    if (!token) return;
    setError("");
    setEvidenceState({ status: "idle", message: "" });
    try {
      const res = await exchangeApi.getReportTrace(reportId, token);
      setSelectedTrace(res.data);
    } catch (err) {
      setError(err.message || "Could not load report trace.");
    }
  }

  async function handleUploadEvidence(e) {
    e.preventDefault();
    if (!token || !selectedTrace?.report?.id || !evidenceFile) return;
    setEvidenceState({ status: "uploading", message: "Computing SHA-256 digest & requesting private upload intent…" });
    try {
      const sha256Hex = await sha256HexFromFile(evidenceFile);
      const intentRes = await apiRequest(
        `/api/v1/reports/${encodeURIComponent(selectedTrace.report.id)}/evidence-intents`,
        {
          method: "POST",
          authenticated: true,
          body: JSON.stringify({
            original_filename: evidenceFile.name.slice(0, 120),
            media_type: evidenceFile.type || "application/octet-stream",
            byte_size: evidenceFile.size,
            sha256_hex: sha256Hex,
          }),
        }
      );
      const intent = intentRes?.data;
      if (!intent?.upload_url) {
        setEvidenceState({
          status: "partial",
          message: `Evidence intent recorded (${intent?.evidence_id?.slice(0, 8)}…), but private Supabase Storage signed upload URL is not configured in this environment.`,
        });
        return;
      }
      const putRes = await fetch(intent.upload_url, {
        method: "PUT",
        headers: { "Content-Type": evidenceFile.type || "application/octet-stream" },
        body: evidenceFile,
      });
      if (!putRes.ok) {
        throw new Error(`Signed storage upload returned HTTP ${putRes.status}.`);
      }
      const completeRes = await apiRequest(
        `/api/v1/reports/${encodeURIComponent(selectedTrace.report.id)}/evidence/${encodeURIComponent(intent.evidence_id)}/complete`,
        {
          method: "POST",
          authenticated: true,
          body: JSON.stringify({}),
        }
      );
      setEvidenceState({
        status: "done",
        message: `Private evidence uploaded & logged (scan status: ${completeRes?.data?.scan_status || "pending"}).`,
      });
      setEvidenceFile(null);
    } catch (err) {
      setEvidenceState({ status: "error", message: err.message || "Could not upload private evidence." });
    }
  }

  async function handleCreateReport(e) {
    e.preventDefault();
    if (!token) {
      setError("Connect your authenticated session to submit a scam report.");
      return;
    }
    setError("");
    setSubmitMsg("");
    try {
      const payload = {
        category: form.category,
        title: form.title,
        description: form.description,
        channel: form.channel,
        region_code: form.region_code || null,
        is_ongoing: form.is_ongoing,
      };
      if (includeSolution && form.proposed_title.trim() && form.proposed_summary.trim()) {
        payload.proposed_solution = {
          title: form.proposed_title,
          summary: form.proposed_summary,
          solution_type: "community_workaround",
        };
      }
      const res = await exchangeApi.createReport(payload, token);
      setSubmitMsg(
        `Report submitted (${res.data.id}). Initial exchange stage: ${res.data.workflow_stage}.`
      );
      setForm({
        category: "upi_payment_fraud",
        title: "",
        description: "",
        channel: "messaging_application",
        region_code: "IN",
        is_ongoing: "unsure",
        proposed_title: "",
        proposed_summary: "",
      });
      setIncludeSolution(false);
      await loadReports();
      await handleInspectTrace(res.data.id);
    } catch (err) {
      setError(err.message || "Could not submit report.");
    }
  }

  return (
    <div className="space-y-8">
      <section className="vs-surface p-6">
        <h1 className="text-2xl font-bold tracking-tight">Report a Scam &amp; Track Resolution</h1>
        <p className="mt-1 text-sm text-[var(--vs-text-secondary)]">
          Reports stay private by default. Track every stage from submission through organization
          investigation, solution verification, publication, and resolution.
        </p>

        {!actor ? (
          <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            Connect an authenticated session in the header to submit reports and view case traceability.
          </div>
        ) : null}

        <form onSubmit={handleCreateReport} className="mt-6 space-y-4">
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold">Category</label>
              <select
                value={form.category}
                onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))}
                className="mt-1 w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
              >
                <option value="upi_payment_fraud">UPI / Payment Fraud</option>
                <option value="phishing">Phishing</option>
                <option value="impersonation">Impersonation</option>
                <option value="fake_support">Fake Customer Support</option>
                <option value="investment_fraud">Investment Fraud</option>
                <option value="account_takeover">Account Takeover</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold">Channel</label>
              <select
                value={form.channel}
                onChange={(e) => setForm((f) => ({ ...f, channel: e.target.value }))}
                className="mt-1 w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
              >
                <option value="messaging_application">Messaging App</option>
                <option value="phone_call">Phone Call</option>
                <option value="email">Email</option>
                <option value="website">Website</option>
                <option value="social_media">Social Media</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold">Ongoing?</label>
              <select
                value={form.is_ongoing}
                onChange={(e) => setForm((f) => ({ ...f, is_ongoing: e.target.value }))}
                className="mt-1 w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
              >
                <option value="yes">Yes</option>
                <option value="no">No</option>
                <option value="unsure">Unsure</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold">Report Title</label>
            <input
              type="text"
              required
              minLength={5}
              value={form.title}
              onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
              placeholder="Summarize the scam pattern"
              className="mt-1 w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold">Incident Details (Private)</label>
            <textarea
              required
              minLength={20}
              rows={3}
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              placeholder="Describe what happened. Personal identifiers stay private and are redacted before sharing with organizations."
              className="mt-1 w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
            />
          </div>

          <label className="flex items-center gap-2 text-xs font-medium">
            <input
              type="checkbox"
              checked={includeSolution}
              onChange={(e) => setIncludeSolution(e.target.checked)}
            />
            Attach a proposed mitigation or recovery solution (submitted as Community Suggestion for review)
          </label>

          {includeSolution ? (
            <div className="space-y-3 rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-4">
              <input
                type="text"
                minLength={5}
                value={form.proposed_title}
                onChange={(e) => setForm((f) => ({ ...f, proposed_title: e.target.value }))}
                placeholder="Proposed solution title"
                className="w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
              />
              <textarea
                minLength={20}
                rows={2}
                value={form.proposed_summary}
                onChange={(e) => setForm((f) => ({ ...f, proposed_summary: e.target.value }))}
                placeholder="Describe useful workaround or recovery steps"
                className="w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
              />
            </div>
          ) : null}

          {error ? <p className="text-xs text-[var(--vs-color-danger)]">{error}</p> : null}
          {submitMsg ? <p className="text-xs text-[var(--vs-color-verified)]">{submitMsg}</p> : null}

          <button
            type="submit"
            className="rounded-lg bg-[var(--vs-color-primary)] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Submit Scam Report
          </button>
        </form>
      </section>

      {actor ? (
        <section className="grid gap-6 lg:grid-cols-3">
          <div className="vs-surface space-y-3 p-5">
            <h2 className="text-base font-semibold">My Scam Reports</h2>
            {loading ? (
              <p className="text-xs text-[var(--vs-text-secondary)]">Loading reports...</p>
            ) : reports.length === 0 ? (
              <p className="text-xs text-[var(--vs-text-secondary)]">No reports submitted yet.</p>
            ) : (
              <ul className="space-y-2">
                {reports.map((r) => (
                  <li key={r.id}>
                    <button
                      type="button"
                      onClick={() => handleInspectTrace(r.id)}
                      className="w-full rounded-xl border border-[var(--vs-border)] p-3 text-left text-xs hover:border-blue-300"
                    >
                      <div className="font-semibold text-[var(--vs-text-primary)]">{r.title}</div>
                      <div className="mt-1 text-[var(--vs-text-secondary)]">
                        {r.category} · {r.submission_status}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="vs-surface space-y-5 p-6 lg:col-span-2">
            {selectedTrace ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-semibold">{selectedTrace.report.title}</h2>
                    <p className="text-xs text-[var(--vs-text-secondary)]">
                      Category: {selectedTrace.report.category} · Report status:{" "}
                      {selectedTrace.report.submission_status}
                    </p>
                  </div>
                  {selectedTrace.case ? (
                    <StagePill stage={selectedTrace.case.workflow_stage} />
                  ) : null}
                </div>

                {selectedTrace.case ? (
                  <WorkflowTimeline
                    currentStage={selectedTrace.case.workflow_stage}
                    milestones={selectedTrace.case.milestones}
                    timeline={selectedTrace.timeline}
                  />
                ) : null}

                {selectedTrace.organization_responses?.length > 0 ? (
                  <div className="space-y-2">
                    <h3 className="text-sm font-semibold">Organization Responses</h3>
                    {selectedTrace.organization_responses.map((resp) => (
                      <div key={resp.id} className="rounded-xl border border-teal-200 bg-teal-50/50 p-3.5 text-xs">
                        <div className="font-semibold text-teal-900">
                          {resp.organization_name} · {resp.title} ({resp.review_status})
                        </div>
                        <p className="mt-1 text-[var(--vs-text-primary)]">{resp.body}</p>
                      </div>
                    ))}
                  </div>
                ) : null}

                {selectedTrace.solutions?.length > 0 ? (
                  <div className="space-y-2">
                    <h3 className="text-sm font-semibold">Linked Solutions</h3>
                    {selectedTrace.solutions.map((sol) => (
                      <div key={sol.id} className="rounded-xl border border-[var(--vs-border)] p-3.5 text-xs">
                        <div className="flex flex-wrap items-center gap-2">
                          <ProvenanceBadge
                            sourceType={sol.source_type}
                            organizationName={sol.organization?.display_name}
                          />
                          <span className="font-mono">{sol.solution_ref}</span>
                          <span>· Verification: {sol.verification_status}</span>
                          <span>· Publication: {sol.publication_status}</span>
                        </div>
                        <div className="mt-1.5 font-semibold text-sm">{sol.title}</div>
                      </div>
                    ))}
                  </div>
                ) : null}

                <form
                  onSubmit={handleUploadEvidence}
                  className="rounded-xl border border-[var(--vs-border)] bg-slate-50/70 p-4 space-y-2.5 text-xs"
                >
                  <div className="font-semibold text-[var(--vs-text-primary)]">
                    Attach private evidence (image, PDF, or plain-text log)
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      type="file"
                      accept="image/*,application/pdf,text/plain"
                      onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
                    />
                    <button
                      type="submit"
                      disabled={!evidenceFile || evidenceState.status === "uploading"}
                      className="vs-button vs-button-secondary"
                    >
                      {evidenceState.status === "uploading" ? "Uploading…" : "Upload private evidence"}
                    </button>
                  </div>
                  {evidenceState.message ? (
                    <p role="status" className={evidenceState.status === "error" ? "text-rose-700" : "text-[var(--vs-text-secondary)]"}>
                      {evidenceState.message}
                    </p>
                  ) : null}
                </form>
              </>
            ) : (
              <p className="text-sm text-[var(--vs-text-secondary)]">
                Select a report to view its full investigation, organization response, and solution traceability.
              </p>
            )}
          </div>
        </section>
      ) : null}
    </div>
  );
}
