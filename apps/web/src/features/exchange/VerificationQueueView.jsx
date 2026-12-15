"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ProvenanceBadge,
  SensitiveClaimBadge,
  StagePill,
} from "@/components/exchange/ProvenanceBadge";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

export function VerificationQueueView() {
  const { token, actor } = useSession();
  const [queue, setQueue] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [assignOrgId, setAssignOrgId] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const isReviewer = Boolean(
    actor?.roles?.some((r) => ["moderator", "security_analyst", "platform_admin"].includes(r))
  );

  const loadQueue = useCallback(async () => {
    if (!token || !isReviewer) {
      setQueue(null);
      return;
    }
    setError("");
    try {
      const [qRes, orgRes] = await Promise.all([
        exchangeApi.getModerationQueue(token),
        exchangeApi.listOrganizations(),
      ]);
      setQueue(qRes.data);
      const orgs = orgRes.data || [];
      setOrganizations(orgs);
      if (orgs.length > 0 && !assignOrgId) {
        setAssignOrgId(orgs[0].id);
      }
    } catch (err) {
      setError(err.message || "Could not load moderation queue.");
    }
  }, [token, isReviewer, assignOrgId]);

  useEffect(() => {
    loadQueue();
  }, [loadQueue]);

  async function runAction(fn, successText) {
    setError("");
    setMessage("");
    try {
      await fn();
      setMessage(successText);
      await loadQueue();
    } catch (err) {
      setError(err.message || "Action failed.");
    }
  }

  return (
    <div className="space-y-8">
      <section className="vs-surface p-6">
        <h1 className="text-2xl font-bold tracking-tight">
          Human Verification &amp; Publication Console
        </h1>
        <p className="mt-1 text-sm text-[var(--vs-text-secondary)]">
          V SURAKSHA moderators and security analysts verify submitted solutions, screen sensitive
          claims, route sanitized cases to organizations, approve public publication separately, and
          mark cases resolved. Conflict-of-interest checks hide your own submissions.
        </p>

        {!actor ? (
          <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            Connect a moderator or security analyst session in the header to review submissions.
          </div>
        ) : !isReviewer ? (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
            Moderator, security analyst, or platform admin role required.
          </div>
        ) : null}

        {error ? <p className="mt-3 text-xs text-[var(--vs-color-danger)]">{error}</p> : null}
        {message ? <p className="mt-3 text-xs font-medium text-[var(--vs-color-verified)]">{message}</p> : null}
      </section>

      {queue ? (
        <div className="space-y-6">
          <section className="vs-surface space-y-4 p-6">
            <h2 className="text-lg font-semibold">
              Solutions Pending Verification or Publication ({queue.solutions.length})
            </h2>
            {queue.solutions.length === 0 ? (
              <p className="text-xs text-[var(--vs-text-secondary)]">No pending solutions in queue.</p>
            ) : (
              <div className="space-y-3">
                {queue.solutions.map((sol) => (
                  <div key={sol.id} className="rounded-xl border border-[var(--vs-border)] p-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <ProvenanceBadge
                        sourceType={sol.source_type}
                        organizationName={sol.organization?.display_name}
                      />
                      <span className="font-mono text-xs">{sol.solution_ref}</span>
                      <span className="text-xs text-[var(--vs-text-secondary)]">
                        Verification: <strong>{sol.verification_status}</strong> · Publication:{" "}
                        <strong>{sol.publication_status}</strong>
                      </span>
                      {sol.contains_sensitive_claims ? <SensitiveClaimBadge /> : null}
                    </div>
                    <h3 className="mt-2 font-semibold">{sol.title}</h3>
                    <p className="mt-1 text-xs text-[var(--vs-text-secondary)]">{sol.summary}</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {sol.verification_status !== "verified" ? (
                        <>
                          <button
                            type="button"
                            onClick={() =>
                              runAction(
                                () =>
                                  exchangeApi.reviewSolution(
                                    sol.id,
                                    { decision: "verify", verification_notes: "Verified by moderator." },
                                    token
                                  ),
                                `Verified ${sol.solution_ref}.`
                              )
                            }
                            className="rounded-lg bg-[var(--vs-color-verified)] px-3 py-1.5 text-xs font-semibold text-white"
                          >
                            Verify Solution
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              runAction(
                                () =>
                                  exchangeApi.reviewSolution(
                                    sol.id,
                                    { decision: "request_changes", verification_notes: "Please clarify steps." },
                                    token
                                  ),
                                `Requested changes for ${sol.solution_ref}.`
                              )
                            }
                            className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900"
                          >
                            Request Changes
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              runAction(
                                () =>
                                  exchangeApi.reviewSolution(
                                    sol.id,
                                    { decision: "reject", verification_notes: "Does not meet safety criteria." },
                                    token
                                  ),
                                `Rejected ${sol.solution_ref}.`
                              )
                            }
                            className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-800"
                          >
                            Reject
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          onClick={() =>
                            runAction(
                              () =>
                                exchangeApi.publishSolution(
                                  sol.id,
                                  { approve: true, notes: "Sanitized for public discovery." },
                                  token
                                ),
                              `Published ${sol.solution_ref} to Scam Solution Exchange.`
                            )
                          }
                          className="rounded-lg bg-[var(--vs-color-primary)] px-3 py-1.5 text-xs font-semibold text-white"
                        >
                          Approve Public Publication
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="grid gap-6 md:grid-cols-2">
            <div className="vs-surface space-y-3 p-5">
              <h2 className="text-base font-semibold">
                Pending Organization Responses ({queue.organization_responses.length})
              </h2>
              {queue.organization_responses.map((resp) => (
                <div key={resp.id} className="rounded-xl border border-[var(--vs-border)] p-3.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">
                      {resp.organization_name} · {resp.title}
                    </span>
                    {resp.contains_sensitive_claims ? <SensitiveClaimBadge /> : null}
                  </div>
                  <p className="mt-1 text-[var(--vs-text-secondary)]">{resp.body}</p>
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        runAction(
                          () =>
                            exchangeApi.reviewOrgResponse(
                              resp.id,
                              { decision: "verify", publish_publicly: true },
                              token
                            ),
                          "Organization response verified."
                        )
                      }
                      className="rounded-md bg-[var(--vs-color-verified)] px-2.5 py-1 text-white"
                    >
                      Verify &amp; Publish
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        runAction(
                          () =>
                            exchangeApi.reviewOrgResponse(
                              resp.id,
                              { decision: "reject", publish_publicly: false },
                              token
                            ),
                          "Organization response rejected."
                        )
                      }
                      className="rounded-md border border-rose-200 px-2.5 py-1 text-rose-700"
                    >
                      Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="vs-surface space-y-3 p-5">
              <h2 className="text-base font-semibold">
                Pending Corrections &amp; Flagged Comments ({queue.revisions.length + queue.comments.length})
              </h2>
              {queue.revisions.map((rev) => (
                <div key={rev.id} className="rounded-xl border border-[var(--vs-border)] p-3.5 text-xs">
                  <div className="font-semibold">
                    {rev.solution_ref} · {rev.revision_type} v{rev.version_number}
                  </div>
                  <p className="mt-1 text-[var(--vs-text-secondary)]">Reason: {rev.change_reason}</p>
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        runAction(
                          () => exchangeApi.reviewRevision(rev.id, { decision: "approve" }, token),
                          `Approved ${rev.revision_type} v${rev.version_number}.`
                        )
                      }
                      className="rounded-md bg-[var(--vs-color-primary)] px-2.5 py-1 text-white"
                    >
                      Approve Revision
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        runAction(
                          () => exchangeApi.reviewRevision(rev.id, { decision: "reject" }, token),
                          "Rejected revision."
                        )
                      }
                      className="rounded-md border border-rose-200 px-2.5 py-1 text-rose-700"
                    >
                      Reject
                    </button>
                  </div>
                </div>
              ))}
              {queue.comments.map((c) => (
                <div key={c.id} className="rounded-xl border border-[var(--vs-border)] p-3.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">Comment on {c.solution_ref}</span>
                    {c.contains_sensitive_claims ? <SensitiveClaimBadge /> : null}
                  </div>
                  <p className="mt-1 text-[var(--vs-text-secondary)]">{c.body}</p>
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        runAction(
                          () => exchangeApi.moderateComment(c.id, { decision: "approve" }, token),
                          "Comment approved."
                        )
                      }
                      className="rounded-md bg-[var(--vs-color-verified)] px-2.5 py-1 text-white"
                    >
                      Approve
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        runAction(
                          () => exchangeApi.moderateComment(c.id, { decision: "reject" }, token),
                          "Comment rejected."
                        )
                      }
                      className="rounded-md border border-rose-200 px-2.5 py-1 text-rose-700"
                    >
                      Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="vs-surface space-y-3 p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold">Open Scam Cases ({queue.cases.length})</h2>
              {organizations.length > 0 ? (
                <select
                  aria-label="Target organization for assignment"
                  value={assignOrgId}
                  onChange={(e) => setAssignOrgId(e.target.value)}
                  className="rounded-lg border border-[var(--vs-border)] px-3 py-1.5 text-xs"
                >
                  {organizations.map((o) => (
                    <option key={o.id} value={o.id}>
                      Assign to: {o.display_name}
                    </option>
                  ))}
                </select>
              ) : null}
            </div>
            <div className="space-y-2.5">
              {queue.cases.map((c) => (
                <div key={c.case_id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--vs-border)] p-3.5 text-xs">
                  <div className="max-w-2xl space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">{c.report_title}</span>
                      <StagePill stage={c.workflow_stage} />
                    </div>
                    <p className="text-[var(--vs-text-secondary)]">{c.sanitized_case_brief}</p>
                  </div>
                  <div className="flex gap-2">
                    {assignOrgId ? (
                      <button
                        type="button"
                        onClick={() =>
                          runAction(
                            () =>
                              exchangeApi.assignCase(
                                c.case_id,
                                { organization_id: assignOrgId, start_investigation: true },
                                token
                              ),
                            "Case assigned for investigation."
                          )
                        }
                        className="rounded-lg border border-[var(--vs-border)] px-3 py-1.5 font-semibold"
                      >
                        Assign Org
                      </button>
                    ) : null}
                    {c.workflow_stage === "published" ? (
                      <button
                        type="button"
                        onClick={() =>
                          runAction(
                            () =>
                              exchangeApi.resolveCase(
                                c.case_id,
                                { resolution_summary: "Verified solution published and report resolved." },
                                token
                              ),
                            "Case marked resolved."
                          )
                        }
                        className="rounded-lg bg-[var(--vs-color-success)] px-3 py-1.5 font-semibold text-white"
                      >
                        Mark Resolved
                      </button>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>
      ) : null}
    </div>
  );
}
