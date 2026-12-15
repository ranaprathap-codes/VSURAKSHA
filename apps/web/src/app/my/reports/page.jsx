"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportCard from "@/components/ReportCard";
import ReportAccessError from "@/components/ReportAccessError";
import { EmptyState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";
import { getReportList } from "@/lib/reports";

export default function MyReports() {
  const [state, setState] = useState({ status: "loading" });
  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const result = await apiRequest("/api/v1/reports/mine?limit=50", { authenticated: true });
      setState({ status: "success", reports: getReportList(result) });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  return (
    <div className="vs-page">
      <PageHeader eyebrow="Suraksha Network" title="My reports" description="Private reports associated with your authenticated account." action={<Link className="vs-button vs-button-primary" href="/reports/new">Submit report</Link>} />
      <section className="vs-card vs-card-padding" aria-live="polite">
        <div className="vs-card-header"><h2>Recent submissions</h2><span className="vs-pill">Up to 50 · no pagination cursor</span></div>
        {state.status === "loading" && <LoadingState label="Loading your reports" />}
        {state.status === "error" && <ReportAccessError error={state.error} onRetry={load} />}
        {state.status === "success" && (state.reports.length
          ? <div className="vs-list">{state.reports.map((report) => <ReportCard key={report.id} report={report} />)}</div>
          : <EmptyState title="No reports yet" description="Submitted reports will appear here." />)}
      </section>
    </div>
  );
}
