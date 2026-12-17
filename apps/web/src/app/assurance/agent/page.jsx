"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AssuranceAgentConsolePage() {
  const [assessments, setAssessments] = useState([]);
  const [assessmentId, setAssessmentId] = useState("");
  const [detail, setDetail] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const [agentForm, setAgentForm] = useState({
    agent_identifier: "agent-fintech-01",
    transport_mode: "offline_signed_package",
    mtls_fingerprint_sha256: "",
  });
  const [resultForm, setResultForm] = useState({
    agent_id: "",
    scenario_package_id: "",
    package_digest: "",
    auth_score: 8.5,
    fraud_score: 8.0,
    data_score: 8.0,
  });

  const loadDetail = useCallback(async (id) => {
    if (!id) return;
    const res = await apiRequest(`/api/v1/assurance/assessments/${id}`, { authenticated: true });
    setDetail(res.data);
    if (res.data.agents?.[0]?.id) {
      setResultForm((p) => ({ ...p, agent_id: res.data.agents[0].id }));
    }
    if (res.data.packages?.[0]?.id) {
      setResultForm((p) => ({
        ...p,
        scenario_package_id: res.data.packages[0].id,
        package_digest: res.data.packages[0].package_digest,
      }));
    }
  }, []);

  const load = useCallback(async () => {
    setStatus("loading");
    setError(null);
    try {
      const res = await apiRequest("/api/v1/assurance/assessments", { authenticated: true });
      const list = res.data || [];
      setAssessments(list);
      const nextId = assessmentId && list.some((a) => a.id === assessmentId) ? assessmentId : list[0]?.id || "";
      setAssessmentId(nextId);
      if (nextId) await loadDetail(nextId);
      setStatus("success");
    } catch (err) {
      setError(err);
      setStatus("error");
    }
  }, [assessmentId, loadDetail]);

  useEffect(() => {
    load();
  }, [load]);

  const registerAgent = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const body = {
        agent_identifier: agentForm.agent_identifier,
        transport_mode: agentForm.transport_mode,
        ...(agentForm.mtls_fingerprint_sha256 ? { mtls_fingerprint_sha256: agentForm.mtls_fingerprint_sha256 } : {}),
      };
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/agents`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(body),
      });
      setNotice(`Registered agent ${res.data.agent_identifier}.`);
      await loadDetail(assessmentId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  const issuePackage = async () => {
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/packages`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ package_version: "1.0.0", valid_hours: 72 }),
      });
      setNotice(`Issued signed offline package (${res.data.package_digest.slice(0, 16)}…).`);
      await loadDetail(assessmentId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  const submitResults = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/results`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({
          agent_id: resultForm.agent_id,
          scenario_package_id: resultForm.scenario_package_id,
          nonce: `ui-nonce-${Date.now()}`,
          sequence_number: 1,
          package_digest: resultForm.package_digest,
          metrics: [
            { criterion_code: "AUTH_ACCESS", metric_name: "mfa_resilience", metric_value: Number(resultForm.auth_score) },
            { criterion_code: "FRAUD_CONTROLS", metric_name: "velocity_blocks", metric_value: Number(resultForm.fraud_score) },
            { criterion_code: "DATA_PROTECTION", metric_name: "pii_masking", metric_value: Number(resultForm.data_score) },
          ],
        }),
      });
      setNotice(`Result envelope validated! V-SEC score: ${res.data.score_snapshot.score}/10 (${res.data.score_snapshot.score_band}).`);
      await loadDetail(assessmentId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Assurance Agents"
        title="Company-hosted agents & signed packages"
        description="Register outbound mTLS or offline agents, issue HMAC-SHA256 packages, and ingest nonce-protected V-SEC results."
        action={
          <div style={{ display: "flex", gap: 8 }}>
            <Link className="vs-button vs-button-secondary" href="/assurance/agent/status">Agent Heartbeat</Link>
            <Link className="vs-button vs-button-secondary" href="/assurance">Assurance Portal</Link>
          </div>
        }
      />

      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p role="status">{notice}</p></section>}
      {status === "loading" && <section className="vs-card vs-card-padding"><LoadingState label="Loading agent console" /></section>}
      {status === "error" && <section className="vs-card vs-card-padding"><ErrorState title="Sign in required" description={error.message} onRetry={load} /></section>}

      {status === "success" && (
        <div style={{ display: "grid", gap: 16 }}>
          <section className="vs-card vs-card-padding">
            <label htmlFor="ag-assess" style={{ fontWeight: 600, marginRight: 8 }}>Assessment:</label>
            <select
              id="ag-assess"
              value={assessmentId}
              onChange={(e) => {
                setAssessmentId(e.target.value);
                loadDetail(e.target.value);
              }}
            >
              {assessments.map((a) => (
                <option key={a.id} value={a.id}>{a.product_name} ({a.status})</option>
              ))}
            </select>
            {assessmentId && (
              <button className="vs-button vs-button-secondary" type="button" style={{ marginLeft: 12 }} onClick={issuePackage}>
                Issue signed offline package
              </button>
            )}
          </section>

          {assessmentId && (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <h2>Register agent</h2>
                <form className="vs-form" onSubmit={registerAgent} style={{ marginTop: 10 }}>
                  <div className="vs-field">
                    <label htmlFor="ag-id">Agent identifier</label>
                    <input id="ag-id" minLength={6} value={agentForm.agent_identifier} onChange={(e) => setAgentForm((p) => ({ ...p, agent_identifier: e.target.value }))} required />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="ag-mode">Transport mode</label>
                    <select id="ag-mode" value={agentForm.transport_mode} onChange={(e) => setAgentForm((p) => ({ ...p, transport_mode: e.target.value }))}>
                      <option value="offline_signed_package">offline_signed_package</option>
                      <option value="outbound_mtls">outbound_mtls</option>
                    </select>
                  </div>
                  {agentForm.transport_mode === "outbound_mtls" && (
                    <div className="vs-field">
                      <label htmlFor="ag-fp">mTLS SHA-256 fingerprint (64 hex chars)</label>
                      <input id="ag-fp" pattern="^[0-9a-f]{64}$" value={agentForm.mtls_fingerprint_sha256} onChange={(e) => setAgentForm((p) => ({ ...p, mtls_fingerprint_sha256: e.target.value }))} required />
                    </div>
                  )}
                  <button className="vs-button vs-button-primary" type="submit">Register agent</button>
                </form>
              </section>

              <section className="vs-card vs-card-padding">
                <h2>Ingest V-SEC result envelope</h2>
                <form className="vs-form" onSubmit={submitResults} style={{ marginTop: 10 }}>
                  <div className="vs-field">
                    <label htmlFor="res-agent">Agent</label>
                    <select id="res-agent" value={resultForm.agent_id} onChange={(e) => setResultForm((p) => ({ ...p, agent_id: e.target.value }))} required>
                      <option value="">Select agent</option>
                      {(detail?.agents || []).map((ag) => (
                        <option key={ag.id} value={ag.id}>{ag.agent_identifier}</option>
                      ))}
                    </select>
                  </div>
                  <div className="vs-field">
                    <label htmlFor="res-pkg">Issued package</label>
                    <select
                      id="res-pkg"
                      value={resultForm.scenario_package_id}
                      onChange={(e) => {
                        const pk = (detail?.packages || []).find((x) => x.id === e.target.value);
                        setResultForm((p) => ({
                          ...p,
                          scenario_package_id: e.target.value,
                          package_digest: pk?.package_digest || "",
                        }));
                      }}
                      required
                    >
                      <option value="">Select package</option>
                      {(detail?.packages || []).map((pk) => (
                        <option key={pk.id} value={pk.id}>{pk.package_version} ({pk.package_digest.slice(0, 12)}…)</option>
                      ))}
                    </select>
                  </div>
                  <div className="vs-field">
                    <label htmlFor="res-auth">AUTH_ACCESS (0-10)</label>
                    <input id="res-auth" type="number" step="0.1" min="0" max="10" value={resultForm.auth_score} onChange={(e) => setResultForm((p) => ({ ...p, auth_score: e.target.value }))} />
                  </div>
                  <button className="vs-button vs-button-primary" type="submit">Submit envelope &amp; score</button>
                </form>
              </section>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
