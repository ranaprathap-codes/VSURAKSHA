"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { Icon } from "@/components/Icon";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function ThreatIntelligencePage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [threatsRes, campaignsRes, indicatorsRes] = await Promise.all([
        apiRequest("/api/v1/threats"),
        apiRequest("/api/v1/intelligence/campaigns", { authenticated: true }).catch(() => ({ data: [] })),
        apiRequest("/api/v1/intelligence/indicators", { authenticated: true }).catch(() => ({ data: [] })),
      ]);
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

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Threat intelligence"
        title="Live scam & threat intelligence"
        description="Verified public threat patterns, correlated campaigns, and extracted scam indicators with human-reviewed provenance."
        action={
          <div style={{ display: "flex", gap: 8 }}>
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

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding">
          <LoadingState label="Loading published intelligence" />
        </section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState
            title="Unable to load threats"
            description={state.error.message}
            onRetry={load}
          />
        </section>
      )}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Verified threat feed</h2>
              <span className="vs-pill">{state.threats.length} published</span>
            </div>
            {state.threats.length === 0 ? (
              <EmptyState
                title="No published threats yet"
                description="Verified and published scam patterns appear here once human moderation completes."
              />
            ) : (
              <div className="vs-list">
                {state.threats.map((t) => (
                  <div className="vs-list-row" key={t.id}>
                    <div>
                      <strong>
                        {t.threat_id ? `${t.threat_id} · ` : ""}
                        {t.title}
                      </strong>
                      <p style={{ marginTop: 4 }}>{t.summary}</p>
                      <div style={{ display: "flex", gap: 6, marginTop: 6, flexWrap: "wrap" }}>
                        <span className="vs-pill">{t.threat_type}</span>
                        <span className="vs-pill">Severity: {t.severity}</span>
                        <span className="vs-pill">Confidence: {t.confidence ?? "—"}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <div style={{ display: "grid", gap: 16 }}>
            <section className="vs-card vs-card-padding">
              <div className="vs-card-header">
                <h2>Correlated campaigns</h2>
                <span className="vs-pill">{state.campaigns.length}</span>
              </div>
              {state.campaigns.length === 0 ? (
                <p style={{ color: "var(--vs-text-secondary)", fontSize: 13 }}>
                  No active correlated scam campaigns recorded yet.
                </p>
              ) : (
                <div className="vs-list">
                  {state.campaigns.map((c) => (
                    <div className="vs-list-row" key={c.id}>
                      <div>
                        <strong>{c.campaign_reference} · {c.title}</strong>
                        <p>{c.summary}</p>
                      </div>
                      <span className="vs-pill">{c.campaign_status}</span>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="vs-card vs-card-padding">
              <div className="vs-card-header">
                <h2>Extracted scam indicators</h2>
                <span className="vs-pill">{state.indicators.length}</span>
              </div>
              {state.indicators.length === 0 ? (
                <p style={{ color: "var(--vs-text-secondary)", fontSize: 13 }}>
                  URL, domain, UPI handle, and phone indicators from analyzed reports appear here once observed.
                </p>
              ) : (
                <div className="vs-list">
                  {state.indicators.slice(0, 12).map((ind) => (
                    <div className="vs-list-row" key={ind.id}>
                      <div>
                        <strong>{ind.display_value}</strong>
                        <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                          Type: {ind.indicator_type} · Confidence: {ind.confidence}
                        </p>
                      </div>
                      <span className="vs-pill">{ind.status}</span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
