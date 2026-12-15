"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function CertificateVerification() {
  const { certificateId } = useParams();
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest(`/api/v1/certifications/${certificateId}`);
      setState({ status: "success", cert: res.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [certificateId]);

  useEffect(() => {
    if (certificateId) load();
  }, [certificateId, load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Certification Verifier"
        title="Verify V-SEC certificate"
        description="Public verification exposes only explicitly consented, human-approved certificate metadata."
        action={
          <Link className="vs-button vs-button-secondary" href="/certifications">
            All certifications
          </Link>
        }
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Verifying certificate" />}
        {state.status === "error" && (
          <ErrorState title="Certificate not found or consent withdrawn" description={state.error.message} onRetry={load} />
        )}
        {state.status === "success" && (
          <div style={{ display: "grid", gap: 10 }}>
            <h2>
              {state.cert.certification_reference} · {state.cert.organization_name}
            </h2>
            <p>
              Product: <strong>{state.cert.product_name}</strong>
            </p>
            <p>{state.cert.scope_summary}</p>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <span className="vs-pill">Status: {state.cert.status}</span>
              {state.cert.vsec_score !== null && <span className="vs-pill">V-SEC Score: {state.cert.vsec_score}/10</span>}
              {state.cert.score_band && <span className="vs-pill">Band: {state.cert.score_band}</span>}
              <span className="vs-pill">Issued: {new Date(state.cert.issued_at).toLocaleDateString()}</span>
              <span className="vs-pill">Expires: {new Date(state.cert.expires_at).toLocaleDateString()}</span>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
