"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import IndiaThreatMap3D from "@/components/intelligence/IndiaThreatMap3D";
import ThreatGraphCanvas from "@/components/intelligence/ThreatGraphCanvas";
import PageHeader from "@/components/PageHeader";
import { Icon } from "@/components/Icon";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function ThreatIntelligencePage() {
  const [state, setState] = useState({ status: "loading" });
  const [gateway, setGateway] = useState(null);
  const [activeTab, setActiveTab] = useState("map");
  const [analyzeReportId, setAnalyzeReportId] = useState("");
  const [analysisOutput, setAnalysisOutput] = useState(null);
  const [analyzeError, setAnalyzeError] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [threatsRes, gwRes, campaignsRes, indicatorsRes] = await Promise.all([
        apiRequest("/api/v1/threats"),
        apiRequest("/api/v1/intelligence/gateway-status").catch(() => ({ data: null })),
        apiRequest("/api/v1/intelligence/campaigns", { authenticated: true }).catch(() => ({ data: [] })),
        apiRequest("/api/v1/intelligence/indicators", { authenticated: true }).catch(() => ({ data: [] })),
      ]);
      setGateway(gwRes?.data || null);
      setState({
        status: "success",
        threats: threatsRes?.data || [],
        campaigns: campaignsRes?.data || [],
        indicators: indicatorsRes?.data || [],
      });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const runAnalyzer = async (e) => {
    e.preventDefault();
    setAnalyzeError("");
    setAnalysisOutput(null);
    try {
      const res = await apiRequest(`/api/v1/intelligence/analyze/${encodeURIComponent(analyzeReportId.trim())}`, {
        method: "POST",
        authenticated: true,
      });
      setAnalysisOutput(res.data);
    } catch (err) {
      setAnalyzeError(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="AI Intelligence Centre"
        title="Threat Intelligence & Correlation"
        description="Interactive 3D India regional telemetry, connected Threat Graph, hybrid AI explainability gateway, and human-verified scam patterns."
        action={
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <Link className="vs-button vs-button-secondary" href="/exchange">
              Solution Exchange
            </Link>
            <Link className="vs-button vs-button-primary" href="/reports/new">
              <Icon name="report" size={18} />
              Submit report
            </Link>
          </div>
        }
      />

      {gateway && (
        <section className="vs-glass p-4 mb-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="vs-pill vs-pill-ai">Hybrid AI Gateway: {gateway.mode}</span>
            <span className="vs-pill">Engine: {gateway.local_engine}</span>
            <span className="vs-pill vs-pill-verified">PII Scrubbing Active</span>
            <span className="vs-pill">Human Verification Gate Required</span>
          </div>
          <span className="text-xs text-[var(--vs-text-secondary)]">
            External LLM API: {gateway.external_configured ? `Enabled (${gateway.external_model})` : "Local Fallback Active"}
          </span>
        </section>
      )}

      <nav className="vs-dashboard-nav" aria-label="Intelligence views">
        <button type="button" onClick={() => setActiveTab("map")} className="vs-card vs-card-padding text-left font-bold text-xs cursor-pointer" style={{ borderColor: activeTab === "map" ? "var(--vs-color-primary)" : undefined }}>
          3D India Threat Map
        </button>
        <button type="button" onClick={() => setActiveTab("graph")} className="vs-card vs-card-padding text-left font-bold text-xs cursor-pointer" style={{ borderColor: activeTab === "graph" ? "var(--vs-color-ai)" : undefined }}>
          Interactive Threat Graph
        </button>
        <button type="button" onClick={() => setActiveTab("feed")} className="vs-card vs-card-padding text-left font-bold text-xs cursor-pointer" style={{ borderColor: activeTab === "feed" ? "var(--vs-color-network)" : undefined }}>
          Verified Feed &amp; Campaigns
        </button>
        <button type="button" onClick={() => setActiveTab("ai")} className="vs-card vs-card-padding text-left font-bold text-xs cursor-pointer" style={{ borderColor: activeTab === "ai" ? "var(--vs-color-ai)" : undefined }}>
          AI Triage &amp; Explainability
        </button>
      </nav>

      {activeTab === "map" && <IndiaThreatMap3D />}
      {activeTab === "graph" && <ThreatGraphCanvas />}

      {activeTab === "feed" && (
        <>
          {state.status === "loading" && <section className="vs-card vs-card-padding"><LoadingState label="Loading intelligence feed" /></section>}
          {state.status === "error" && <section className="vs-card vs-card-padding"><ErrorState title="Unable to load threats" description={state.error.message} onRetry={load} /></section>}
          {state.status === "success" && (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <div className="vs-card-header">
                  <h2>Verified threat feed</h2>
                  <span className="vs-pill">{state.threats.length} published</span>
                </div>
                {state.threats.length === 0 ? (
                  <EmptyState title="No published threats yet" description="Verified scam patterns appear after human moderation." />
                ) : (
                  <div className="vs-list">
                    {state.threats.map((t) => (
                      <div className="vs-list-row" key={t.id}>
                        <div>
                          <strong>{t.threat_ref ? `${t.threat_ref} · ` : ""}{t.title}</strong>
                          <p>{t.summary}</p>
                        </div>
                        <span className="vs-pill">{t.severity}</span>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <div className="grid gap-4">
                <section className="vs-card vs-card-padding">
                  <div className="vs-card-header"><h2>Correlated campaigns</h2><span className="vs-pill">{state.campaigns.length}</span></div>
                  {state.campaigns.length === 0 ? (
                    <p className="text-xs text-[var(--vs-text-secondary)]">Sign in as a security analyst/moderator to inspect restricted campaigns.</p>
                  ) : (
                    <div className="vs-list">
                      {state.campaigns.map((c) => (
                        <div className="vs-list-row" key={c.id}>
                          <div><strong>{c.campaign_reference} · {c.title}</strong><p>{c.summary}</p></div>
                          <span className="vs-pill">{c.campaign_status}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </section>

                <section className="vs-card vs-card-padding">
                  <div className="vs-card-header"><h2>Extracted indicators (IOCs)</h2><span className="vs-pill">{state.indicators.length}</span></div>
                  {state.indicators.length === 0 ? (
                    <p className="text-xs text-[var(--vs-text-secondary)]">Restricted to authorized intelligence analysts and moderators.</p>
                  ) : (
                    <div className="vs-list">
                      {state.indicators.slice(0, 12).map((ind) => (
                        <div className="vs-list-row" key={ind.id}>
                          <div><strong>{ind.display_value}</strong><p>{ind.indicator_type} · Confidence: {ind.confidence}%</p></div>
                          <span className="vs-pill">{ind.status}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            </div>
          )}
        </>
      )}

      {activeTab === "ai" && (
        <section className="vs-card vs-card-padding grid gap-4">
          <div>
            <h2>Hybrid AI Report Analyzer (Advisory Only)</h2>
            <p className="text-xs text-[var(--vs-text-secondary)] mt-1">
              Runs deterministic duplicate/suspicious checks, local NLP scoring, and optional PII-scrubbed external LLM enrichment. Requires analyst, moderator, or admin role.
            </p>
          </div>
          <form onSubmit={runAnalyzer} className="flex flex-wrap gap-2">
            <input
              className="flex-1 border border-[var(--vs-border)] rounded-lg px-3 py-2 text-sm bg-white"
              placeholder="Enter report UUID to analyze…"
              value={analyzeReportId}
              onChange={(e) => setAnalyzeReportId(e.target.value)}
              required
            />
            <button className="vs-button vs-button-primary" type="submit">Run Hybrid Analysis</button>
          </form>
          {analyzeError && <p className="vs-field-error">{analyzeError}</p>}
          {analysisOutput && (
            <pre className="text-xs bg-[var(--vs-bg-subtle)] p-4 rounded-xl overflow-auto">
              {JSON.stringify(analysisOutput, null, 2)}
            </pre>
          )}
        </section>
      )}
    </div>
  );
}
