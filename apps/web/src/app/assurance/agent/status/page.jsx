"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AgentStatusPage() {
  const [state, setState] = useState({ status: "loading" });
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const assessRes = await apiRequest("/api/v1/assurance/assessments", { authenticated: true });
      const details = await Promise.all(
        (assessRes.data || []).slice(0, 10).map((a) =>
          apiRequest(`/api/v1/assurance/assessments/${a.id}`, { authenticated: true }).then((r) => r.data),
        ),
      );
      const agents = details.flatMap((d) =>
        (d.agents || []).map((ag) => ({ ...ag, product_name: d.product_name })),
      );
      setState({ status: "success", agents });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const sendHeartbeat = async (agentId) => {
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/agents/${agentId}/heartbeat`, {
        method: "POST",
        authenticated: true,
      });
      setNotice(`Heartbeat acknowledged at ${res.data.last_heartbeat_at} (${res.data.pending_packages?.length || 0} pending packages).`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Assurance Agents"
        title="Agent health & outbound mTLS heartbeats"
        description="Monitor company-hosted assurance agent check-ins and pending scenario packages."
        action={<Link className="vs-button vs-button-secondary" href="/assurance/agent">Agent Console</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p>{notice}</p></section>}
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading agent statuses" />}
        {state.status === "error" && <ErrorState title="Unable to load agents" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          <div className="vs-list">
            {state.agents.map((ag) => (
              <div className="vs-list-row" key={ag.id}>
                <div>
                  <strong>{ag.agent_identifier} ({ag.product_name})</strong>
                  <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                    Mode: {ag.transport_mode} · Status: {ag.status} · Last heartbeat: {ag.last_heartbeat_at || "Never"}
                  </p>
                </div>
                <button className="vs-button vs-button-secondary" type="button" onClick={() => sendHeartbeat(ag.id)}>
                  Ping heartbeat
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
