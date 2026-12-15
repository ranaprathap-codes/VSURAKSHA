"use client";

import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportCard from "@/components/ReportCard";
import ReportAccessError from "@/components/ReportAccessError";
import { EmptyState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";
import { getReportList } from "@/lib/reports";

export default function ReviewQueue() {
  const [state, setState] = useState({ status: "loading" });
  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const result = await apiRequest("/api/v1/moderation/reports?limit=50", { authenticated: true });
      setState({ status: "success", reports: getReportList(result) });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  return (
    <div className="vs-page">
      <PageHeader eyebrow="Verification" title="Moderation queue" description="Oldest-first reports requiring review. The backend authorizes each request; no client-supplied role or tenant is used." />
      <section className="vs-card vs-card-padding" aria-live="polite">
        <div className="vs-card-header"><h2>Reviewable reports</h2><span className="vs-pill">Up to 50 · oldest first</span></div>
        {state.status === "loading" && <LoadingState label="Loading moderation queue" />}
        {state.status === "error" && <ReportAccessError error={state.error} onRetry={load} />}
        {state.status === "success" && (state.reports.length
          ? <div className="vs-list">{state.reports.map((report) => <ReportCard key={report.id} report={report} moderation />)}</div>
          : <EmptyState title="Queue is empty" description="No reports are currently returned by the moderation queue." />)}
      </section>
    </div>
  );
}
