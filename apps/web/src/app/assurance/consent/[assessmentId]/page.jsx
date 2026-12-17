"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function PublicationConsentPage() {
  const { assessmentId } = useParams();
  const [state, setState] = useState({ status: "loading" });
  const [consentStatus, setConsentStatus] = useState("published");
  const [showScore, setShowScore] = useState(true);
  const [showBand, setShowBand] = useState(true);
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}`, { authenticated: true });
      setState({ status: "success", data: res.data });
      if (res.data.publication_consent?.status) {
        setConsentStatus(res.data.publication_consent.status === "withdrawn" ? "withdrawn" : "published");
      }
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [assessmentId]);

  useEffect(() => {
    if (assessmentId) load();
  }, [assessmentId, load]);

  const updateConsent = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/consent`, {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify({
          status: consentStatus,
          publication_scope: { show_score: showScore, show_band: showBand, show_product: true },
        }),
      });
      setNotice(`Consent updated to '${res.data.consent_status}'.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Assurance Consent"
        title="Revocable certification publication consent"
        description="Unconsented scores and certificates remain strictly private. Only explicitly consented certifications appear in /certifications."
        action={<Link className="vs-button vs-button-secondary" href={`/assurance/reviewer/${assessmentId}`}>Back to assessment</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p role="status">{notice}</p></section>}
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading consent state" />}
        {state.status === "error" && <ErrorState title="Unable to load consent" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          <form className="vs-form" onSubmit={updateConsent}>
            <p>
              Current consent status: <strong>{state.data.publication_consent?.status || "not_requested"}</strong>
            </p>
            <div className="vs-field">
              <label htmlFor="cons-status">Consent decision</label>
              <select id="cons-status" value={consentStatus} onChange={(e) => setConsentStatus(e.target.value)}>
                <option value="published">published (public verifier enabled)</option>
                <option value="granted">granted</option>
                <option value="declined">declined</option>
                <option value="withdrawn">withdrawn (hide immediately)</option>
              </select>
            </div>
            <label style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <input type="checkbox" checked={showScore} onChange={(e) => setShowScore(e.target.checked)} />
              <span>Allow public verifier to show V-SEC score</span>
            </label>
            <label style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <input type="checkbox" checked={showBand} onChange={(e) => setShowBand(e.target.checked)} />
              <span>Allow public verifier to show score band</span>
            </label>
            <button className="vs-button vs-button-primary" type="submit">Save publication consent</button>
          </form>
        )}
      </section>
    </div>
  );
}
