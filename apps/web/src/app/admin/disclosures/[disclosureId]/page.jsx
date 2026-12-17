"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function DisclosureDetailPage() {
  const { disclosureId } = useParams();
  const [state, setState] = useState({ status: "loading" });
  const [notice, setNotice] = useState("");
  const [triageForm, setTriageForm] = useState({ decision: "accepted", severity_assessment: "high", notes: "" });
  const [remedForm, setRemedForm] = useState({ status: "fixed", remediation_summary: "" });
  const [retestForm, setRetestForm] = useState({ result: "pass", notes: "" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest(`/api/v1/disclosures/${disclosureId}`, { authenticated: true });
      setState({ status: "success", data: res.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [disclosureId]);

  useEffect(() => {
    if (disclosureId) load();
  }, [disclosureId, load]);

  const act = async (path, body) => {
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/disclosures/${disclosureId}${path}`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(body),
      });
      setNotice(`Updated disclosure status to ${res.data.status}.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Coordinated Disclosure"
        title={state.data?.title || "Disclosure case"}
        description="Private coordinated vulnerability triage, remediation, retest & controlled publication approval."
        action={<Link className="vs-button vs-button-secondary" href="/admin/disclosures">All disclosures</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p role="status">{notice}</p></section>}
      {state.status === "loading" && <section className="vs-card vs-card-padding"><LoadingState label="Loading disclosure" /></section>}
      {state.status === "error" && <section className="vs-card vs-card-padding"><ErrorState title="Unable to open disclosure" description={state.error.message} onRetry={load} /></section>}
      {state.status === "success" && (
        <div style={{ display: "grid", gap: 16 }}>
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Details</h2>
              <span className="vs-pill">{state.data.status} · {state.data.severity}</span>
            </div>
            <p>{state.data.description}</p>
          </section>

          <div className="vs-grid-3">
            <section className="vs-card vs-card-padding">
              <h3>1. Triage</h3>
              <form className="vs-form" onSubmit={(e) => { e.preventDefault(); act("/triage", triageForm); }}>
                <select value={triageForm.decision} onChange={(e) => setTriageForm((p) => ({ ...p, decision: e.target.value }))}>
                  <option value="accepted">accepted</option>
                  <option value="needs_information">needs_information</option>
                  <option value="rejected">rejected</option>
                </select>
                <input placeholder="Notes" value={triageForm.notes} onChange={(e) => setTriageForm((p) => ({ ...p, notes: e.target.value }))} />
                <button className="vs-button vs-button-primary" type="submit">Record triage</button>
              </form>
            </section>

            <section className="vs-card vs-card-padding">
              <h3>2. Remediation</h3>
              <form className="vs-form" onSubmit={(e) => { e.preventDefault(); act("/remediate", remedForm); }}>
                <select value={remedForm.status} onChange={(e) => setRemedForm((p) => ({ ...p, status: e.target.value }))}>
                  <option value="in_progress">in_progress</option>
                  <option value="fixed">fixed</option>
                  <option value="deferred">deferred</option>
                </select>
                <input minLength={5} placeholder="Remediation summary" value={remedForm.remediation_summary} onChange={(e) => setRemedForm((p) => ({ ...p, remediation_summary: e.target.value }))} required />
                <button className="vs-button vs-button-primary" type="submit">Record remediation</button>
              </form>
            </section>

            <section className="vs-card vs-card-padding">
              <h3>3. Retest</h3>
              <form className="vs-form" onSubmit={(e) => { e.preventDefault(); act("/retest", retestForm); }}>
                <select value={retestForm.result} onChange={(e) => setRetestForm((p) => ({ ...p, result: e.target.value }))}>
                  <option value="pass">pass</option>
                  <option value="fail">fail</option>
                  <option value="inconclusive">inconclusive</option>
                </select>
                <input placeholder="Retest notes" value={retestForm.notes} onChange={(e) => setRetestForm((p) => ({ ...p, notes: e.target.value }))} />
                <button className="vs-button vs-button-primary" type="submit">Record retest</button>
              </form>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
