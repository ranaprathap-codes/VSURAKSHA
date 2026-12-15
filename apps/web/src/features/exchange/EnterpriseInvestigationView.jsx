"use client";

import { useCallback, useEffect, useState } from "react";
import { StagePill } from "@/components/exchange/ProvenanceBadge";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

export function EnterpriseInvestigationView() {
  const { token, actor } = useSession();
  const [selectedOrgId, setSelectedOrgId] = useState("");
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [error, setError] = useState("");
  const [actionMsg, setActionMsg] = useState("");

  const [responseForm, setResponseForm] = useState({
    response_type: "recovery_guidance",
    title: "",
    body: "",
    corrective_actions: "",
  });

  const [solutionForm, setSolutionForm] = useState({
    category: "upi_payment_fraud",
    solution_type: "recovery_guidance",
    title: "",
    summary: "",
    recovery_steps: "",
    prevention_steps: "",
    corrective_actions: "",
  });

  const activeOrgs = (actor?.organizations || []).filter((o) => o.membership_status === "active");

  useEffect(() => {
    if (!selectedOrgId && activeOrgs.length > 0) {
      setSelectedOrgId(activeOrgs[0].organization_id);
    }
  }, [activeOrgs, selectedOrgId]);

  const loadCases = useCallback(async () => {
    if (!token || !selectedOrgId) {
      setCases([]);
      return;
    }
    setError("");
    try {
      const res = await exchangeApi.listOrgCases(selectedOrgId, token);
      setCases(res.data || []);
    } catch (err) {
      setError(err.message || "Could not load organization cases.");
    }
  }, [token, selectedOrgId]);

  useEffect(() => {
    loadCases();
  }, [loadCases]);

  async function handleStartInvestigation(caseId) {
    if (!token || !selectedOrgId) return;
    setError("");
    setActionMsg("");
    try {
      const res = await exchangeApi.startInvestigation(caseId, selectedOrgId, token);
      setActionMsg(`Case moved to stage: ${res.data.workflow_stage}.`);
      await loadCases();
    } catch (err) {
      setError(err.message || "Could not start investigation.");
    }
  }

  async function handleSubmitResponse(e) {
    e.preventDefault();
    if (!token || !selectedOrgId || !selectedCase) return;
    setError("");
    setActionMsg("");
    try {
      const res = await exchangeApi.submitOrgResponse(
        selectedCase.case_id,
        {
          organization_id: selectedOrgId,
          response_type: responseForm.response_type,
          title: responseForm.title,
          body: responseForm.body,
          corrective_actions: responseForm.corrective_actions
            .split("\n")
            .map((s) => s.trim())
            .filter(Boolean),
        },
        token
      );
      setActionMsg(
        `Official organization response submitted (${res.data.review_status}). Case stage: ${res.data.workflow_stage}.`
      );
      setResponseForm({ response_type: "recovery_guidance", title: "", body: "", corrective_actions: "" });
      await loadCases();
    } catch (err) {
      setError(err.message || "Could not submit official response.");
    }
  }

  async function handleSubmitOrgSolution(e) {
    e.preventDefault();
    if (!token || !selectedOrgId || !selectedCase) return;
    setError("");
    setActionMsg("");
    try {
      const res = await exchangeApi.submitSolution(
        {
          report_id: selectedCase.report_id,
          organization_id: selectedOrgId,
          category: selectedCase.category || solutionForm.category,
          solution_type: solutionForm.solution_type,
          submitter_role_label: "organization_member",
          title: solutionForm.title,
          summary: solutionForm.summary,
          recovery_steps: solutionForm.recovery_steps.split("\n").map((s) => s.trim()).filter(Boolean),
          prevention_steps: solutionForm.prevention_steps.split("\n").map((s) => s.trim()).filter(Boolean),
          corrective_actions: solutionForm.corrective_actions.split("\n").map((s) => s.trim()).filter(Boolean),
        },
        token
      );
      setActionMsg(
        `Organization solution ${res.data.solution_ref} submitted for V SURAKSHA human review.`
      );
      setSolutionForm({
        category: "upi_payment_fraud",
        solution_type: "recovery_guidance",
        title: "",
        summary: "",
        recovery_steps: "",
        prevention_steps: "",
        corrective_actions: "",
      });
      await loadCases();
    } catch (err) {
      setError(err.message || "Could not submit organization solution.");
    }
  }

  return (
    <div className="space-y-8">
      <section className="vs-surface p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Enterprise Investigation Workspace</h1>
            <p className="mt-1 text-sm text-[var(--vs-text-secondary)]">
              Authorized verified organizations investigate sanitized scam cases, publish official
              responses, and contribute verified recovery &amp; prevention solutions. Victim PII is
              redacted automatically.
            </p>
          </div>
          {activeOrgs.length > 0 ? (
            <select
              aria-label="Select organization"
              value={selectedOrgId}
              onChange={(e) => setSelectedOrgId(e.target.value)}
              className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
            >
              {activeOrgs.map((o) => (
                <option key={o.organization_id} value={o.organization_id}>
                  Org {o.organization_id.slice(0, 8)} ({o.membership_role})
                </option>
              ))}
            </select>
          ) : null}
        </div>

        {!actor ? (
          <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            Connect an authenticated organization member session in the header to view assigned cases.
          </div>
        ) : activeOrgs.length === 0 ? (
          <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">
            Your account does not currently belong to a verified organization.
          </div>
        ) : null}

        {error ? <p className="mt-4 text-xs text-[var(--vs-color-danger)]">{error}</p> : null}
        {actionMsg ? <p className="mt-4 text-xs font-medium text-[var(--vs-color-verified)]">{actionMsg}</p> : null}
      </section>

      {actor && activeOrgs.length > 0 ? (
        <section className="grid gap-6 lg:grid-cols-3">
          <div className="vs-surface space-y-3 p-5">
            <h2 className="text-base font-semibold">Assigned Sanitized Cases</h2>
            {cases.length === 0 ? (
              <p className="text-xs text-[var(--vs-text-secondary)]">No assigned cases for this organization.</p>
            ) : (
              <ul className="space-y-2.5">
                {cases.map((c) => (
                  <li
                    key={c.case_id}
                    className={`rounded-xl border p-3 text-xs ${
                      selectedCase?.case_id === c.case_id
                        ? "border-blue-400 bg-blue-50/40"
                        : "border-[var(--vs-border)]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">{c.category}</span>
                      <StagePill stage={c.workflow_stage} />
                    </div>
                    <p className="mt-1.5 text-[var(--vs-text-secondary)]">{c.sanitized_case_brief}</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedCase(c)}
                        className="rounded-md bg-[var(--vs-color-primary)] px-2.5 py-1 text-white"
                      >
                        Respond / Solve
                      </button>
                      {c.workflow_stage === "reported" ? (
                        <button
                          type="button"
                          onClick={() => handleStartInvestigation(c.case_id)}
                          className="rounded-md border border-[var(--vs-border)] px-2.5 py-1 font-medium"
                        >
                          Start Investigation
                        </button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="space-y-6 lg:col-span-2">
            {selectedCase ? (
              <>
                <form onSubmit={handleSubmitResponse} className="vs-surface space-y-3 p-6">
                  <h2 className="text-base font-semibold">1. Submit Official Organization Response</h2>
                  <p className="text-xs text-[var(--vs-text-secondary)]">
                    Sanitized Brief: {selectedCase.sanitized_case_brief}
                  </p>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <select
                      value={responseForm.response_type}
                      onChange={(e) =>
                        setResponseForm((f) => ({ ...f, response_type: e.target.value }))
                      }
                      className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                    >
                      <option value="acknowledgment">Acknowledgment</option>
                      <option value="investigation_update">Investigation Update</option>
                      <option value="corrective_action">Corrective Action</option>
                      <option value="recovery_guidance">Recovery Guidance</option>
                      <option value="prevention_advisory">Prevention Advisory</option>
                    </select>
                    <input
                      type="text"
                      required
                      minLength={5}
                      value={responseForm.title}
                      onChange={(e) => setResponseForm((f) => ({ ...f, title: e.target.value }))}
                      placeholder="Response headline"
                      className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                    />
                  </div>
                  <textarea
                    required
                    minLength={20}
                    rows={3}
                    value={responseForm.body}
                    onChange={(e) => setResponseForm((f) => ({ ...f, body: e.target.value }))}
                    placeholder="Official findings, containment, or customer protection guidance"
                    className="w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                  />
                  <textarea
                    rows={2}
                    value={responseForm.corrective_actions}
                    onChange={(e) =>
                      setResponseForm((f) => ({ ...f, corrective_actions: e.target.value }))
                    }
                    placeholder="Corrective actions taken (one per line)"
                    className="w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-[var(--vs-color-verified)] px-4 py-2 text-xs font-semibold text-white"
                  >
                    Submit Official Response
                  </button>
                </form>

                <form onSubmit={handleSubmitOrgSolution} className="vs-surface space-y-3 p-6">
                  <h2 className="text-base font-semibold">
                    2. Submit Organization-Attributed Solution for Verification
                  </h2>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <select
                      value={solutionForm.solution_type}
                      onChange={(e) =>
                        setSolutionForm((f) => ({ ...f, solution_type: e.target.value }))
                      }
                      className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                    >
                      <option value="recovery_guidance">Recovery Guidance</option>
                      <option value="prevention_guide">Prevention Solution</option>
                      <option value="corrective_action">Corrective Action</option>
                      <option value="mitigation_steps">Mitigation Steps</option>
                    </select>
                    <input
                      type="text"
                      required
                      minLength={5}
                      value={solutionForm.title}
                      onChange={(e) => setSolutionForm((f) => ({ ...f, title: e.target.value }))}
                      placeholder="Official solution title"
                      className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                    />
                  </div>
                  <textarea
                    required
                    minLength={20}
                    rows={3}
                    value={solutionForm.summary}
                    onChange={(e) => setSolutionForm((f) => ({ ...f, summary: e.target.value }))}
                    placeholder="Public-safe summary of the solution"
                    className="w-full rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
                  />
                  <div className="grid gap-3 sm:grid-cols-3">
                    <textarea
                      rows={2}
                      value={solutionForm.recovery_steps}
                      onChange={(e) =>
                        setSolutionForm((f) => ({ ...f, recovery_steps: e.target.value }))
                      }
                      placeholder="Recovery steps (1 per line)"
                      className="rounded-lg border border-[var(--vs-border)] px-2.5 py-2 text-xs"
                    />
                    <textarea
                      rows={2}
                      value={solutionForm.prevention_steps}
                      onChange={(e) =>
                        setSolutionForm((f) => ({ ...f, prevention_steps: e.target.value }))
                      }
                      placeholder="Prevention steps (1 per line)"
                      className="rounded-lg border border-[var(--vs-border)] px-2.5 py-2 text-xs"
                    />
                    <textarea
                      rows={2}
                      value={solutionForm.corrective_actions}
                      onChange={(e) =>
                        setSolutionForm((f) => ({ ...f, corrective_actions: e.target.value }))
                      }
                      placeholder="Corrective actions (1 per line)"
                      className="rounded-lg border border-[var(--vs-border)] px-2.5 py-2 text-xs"
                    />
                  </div>
                  <button
                    type="submit"
                    className="rounded-lg bg-[var(--vs-color-primary)] px-4 py-2 text-xs font-semibold text-white"
                  >
                    Submit Organization Solution
                  </button>
                </form>
              </>
            ) : (
              <div className="vs-surface p-8 text-sm text-[var(--vs-text-secondary)]">
                Select an assigned scam case to start investigation, post an official response, or
                submit a verified solution.
              </div>
            )}
          </div>
        </section>
      ) : null}
    </div>
  );
}
