"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportAccessError from "@/components/ReportAccessError";
import { LoadingState } from "@/components/State";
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

export default function ReportDetailPage() {
  const { reportId } = useParams();
  const { token } = useSession();
  const [state, setState] = useState({ status: "loading" });
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [evidenceMsg, setEvidenceMsg] = useState("");
  const [uploading, setUploading] = useState(false);
  const [commentBody, setCommentBody] = useState("");
  const [commentMsg, setCommentMsg] = useState("");

  const load = useCallback(async () => {
    if (!reportId) return;
    setState({ status: "loading" });
    try {
      const [repRes, evRes, traceRes] = await Promise.all([
        apiRequest(`/api/v1/reports/${encodeURIComponent(reportId)}`, { authenticated: true }),
        apiRequest(`/api/v1/reports/${encodeURIComponent(reportId)}/evidence`, { authenticated: true }).catch(() => ({ data: [] })),
        token
          ? exchangeApi.getReportTrace(reportId, token).catch(() => ({ data: null }))
          : Promise.resolve({ data: null }),
      ]);
      setState({
        status: "success",
        report: repRes.data,
        evidence: evRes.data || [],
        trace: traceRes.data || null,
      });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [reportId, token]);

  useEffect(() => {
    load();
  }, [load]);

  const handleUploadEvidence = async (e) => {
    e.preventDefault();
    if (!evidenceFile || !reportId) return;
    setUploading(true);
    setEvidenceMsg("Computing SHA-256 digest & requesting signed private bucket intent…");
    try {
      const sha256Hex = await sha256HexFromFile(evidenceFile);
      const intentRes = await apiRequest(`/api/v1/reports/${encodeURIComponent(reportId)}/evidence-intents`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({
          original_filename: evidenceFile.name.slice(0, 120),
          media_type: evidenceFile.type || "application/octet-stream",
          byte_size: evidenceFile.size,
          sha256_hex: sha256Hex,
        }),
      });
      const intent = intentRes?.data;
      if (!intent?.upload_url) {
        setEvidenceMsg(
          `Evidence intent recorded (${intent?.evidence_id?.slice(0, 8)}…), but private Supabase Storage is not configured in this environment.`
        );
        setEvidenceFile(null);
        await load();
        return;
      }
      const putRes = await fetch(intent.upload_url, {
        method: "PUT",
        headers: { "Content-Type": evidenceFile.type || "application/octet-stream" },
        body: evidenceFile,
      });
      if (!putRes.ok) {
        throw new Error(`Signed upload returned HTTP ${putRes.status}.`);
      }
      const done = await apiRequest(
        `/api/v1/reports/${encodeURIComponent(reportId)}/evidence/${encodeURIComponent(intent.evidence_id)}/complete`,
        {
          method: "POST",
          authenticated: true,
          body: JSON.stringify({}),
        }
      );
      setEvidenceMsg(`Uploaded private evidence cleanly (scan status: ${done?.data?.scan_status || "pending"}).`);
      setEvidenceFile(null);
      await load();
    } catch (err) {
      setEvidenceMsg(err.message || "Could not upload evidence.");
    } finally {
      setUploading(false);
    }
  };

  const handleComment = async (e) => {
    e.preventDefault();
    if (commentBody.trim().length < 2) return;
    setCommentMsg("");
    try {
      await apiRequest(`/api/v1/reports/${encodeURIComponent(reportId)}/comments`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ body: commentBody.trim() }),
      });
      setCommentBody("");
      setCommentMsg("Comment submitted for moderation review.");
    } catch (err) {
      setCommentMsg(err.message || "Could not post comment.");
    }
  };

  const report = state.report;
  const trace = state.trace;

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Suraksha Network · Case Trace"
        title={report?.title || "Report case dossier"}
        description="Private reporter view, evidence ledger, and seven-stage Scam Solution Exchange traceability."
        action={
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <Link className="vs-button vs-button-secondary" href="/my/reports">My reports</Link>
            <Link className="vs-button vs-button-primary" href="/reports">Report &amp; Trace Hub</Link>
          </div>
        }
      />

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding"><LoadingState label="Loading report case dossier" /></section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding"><ReportAccessError error={state.error} onRetry={load} /></section>
      )}

      {state.status === "success" && report && (
        <div className="space-y-6">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <div className="flex flex-wrap items-center gap-2">
                <span className="vs-pill">{report.category.replaceAll("_", " ")}</span>
                <span className="vs-pill vs-pill-verified">Status: {report.submission_status}</span>
                <span className="vs-pill">Visibility: {report.visibility}</span>
              </div>
              {trace?.case?.workflow_stage && <StagePill stage={trace.case.workflow_stage} />}
            </div>

            <dl className="vs-report-fields">
              <div><dt>Report ID</dt><dd>{report.id}</dd></div>
              <div><dt>Channel</dt><dd>{report.channel || "Not specified"}</dd></div>
              <div><dt>Region</dt><dd>{report.region_code || "Unspecified"}</dd></div>
              <div><dt>Submitted At</dt><dd>{new Date(report.submitted_at).toLocaleString()}</dd></div>
            </dl>
            <p className="vs-report-description">{report.description}</p>
          </section>

          {trace?.case && (
            <section className="vs-card vs-card-padding">
              <h2 className="text-base font-bold mb-3">Exchange Investigation &amp; Resolution Timeline</h2>
              <WorkflowTimeline
                currentStage={trace.case.workflow_stage}
                milestones={trace.case.milestones}
                timeline={trace.timeline}
              />
            </section>
          )}

          <div className="vs-grid-2">
            <section className="vs-card vs-card-padding space-y-4">
              <div className="vs-card-header" style={{ marginBottom: 4 }}>
                <h2>Private Evidence ({state.evidence.length})</h2>
                <span className="vs-pill">Private Bucket · SHA-256 Verified</span>
              </div>
              {state.evidence.length === 0 ? (
                <p className="text-xs text-[var(--vs-text-secondary)]">No evidence files attached yet.</p>
              ) : (
                <div className="vs-list">
                  {state.evidence.map((ev) => (
                    <div className="vs-list-row" key={ev.id}>
                      <div>
                        <strong>{ev.original_filename}</strong>
                        <p>{ev.media_type} · {(ev.byte_size / 1024).toFixed(1)} KB · Scan: {ev.scan_status}</p>
                      </div>
                      <span className="vs-pill">{ev.evidence_status}</span>
                    </div>
                  ))}
                </div>
              )}

              <form onSubmit={handleUploadEvidence} className="space-y-3 pt-2 border-t border-[var(--vs-border)]">
                <label className="block text-xs font-bold" htmlFor="ev-file">Attach additional screenshot, PDF, or text log</label>
                <input
                  id="ev-file"
                  type="file"
                  accept="image/*,application/pdf,text/plain"
                  onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
                />
                <button className="vs-button vs-button-secondary" type="submit" disabled={!evidenceFile || uploading}>
                  {uploading ? "Uploading…" : "Upload private evidence"}
                </button>
                {evidenceMsg && <p role="status" className="text-xs text-[var(--vs-text-secondary)]">{evidenceMsg}</p>}
              </form>
            </section>

            <section className="vs-card vs-card-padding space-y-4">
              <h2>Linked Solutions &amp; Notes</h2>
              {trace?.solutions?.length ? (
                <div className="space-y-2">
                  {trace.solutions.map((sol) => (
                    <Link key={sol.id} href={`/exchange/${sol.solution_ref}`} className="block rounded-xl border border-[var(--vs-border)] p-3 text-xs hover:border-blue-300">
                      <div className="flex flex-wrap items-center gap-2 mb-1">
                        <ProvenanceBadge sourceType={sol.source_type} organizationName={sol.organization?.display_name} />
                        <span className="font-mono">{sol.solution_ref}</span>
                      </div>
                      <strong className="text-sm">{sol.title}</strong>
                    </Link>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[var(--vs-text-secondary)]">
                  No verified or community solutions linked to this report yet.
                </p>
              )}

              <form onSubmit={handleComment} className="vs-form pt-2 border-t border-[var(--vs-border)]">
                <div className="vs-field">
                  <label htmlFor="report-comment">Add follow-up note (moderated)</label>
                  <textarea
                    id="report-comment"
                    minLength={2}
                    maxLength={2000}
                    placeholder="Provide non-sensitive follow-up observations or updates…"
                    value={commentBody}
                    onChange={(e) => setCommentBody(e.target.value)}
                  />
                </div>
                {commentMsg && <p role="status" className="text-xs text-[var(--vs-text-secondary)]">{commentMsg}</p>}
                <button className="vs-button vs-button-primary" type="submit">Post note</button>
              </form>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
