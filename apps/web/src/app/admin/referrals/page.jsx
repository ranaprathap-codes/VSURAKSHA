"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AdminReferralsPage() {
  const [state, setState] = useState({ status: "loading" });
  const [form, setForm] = useState({ report_id: "", referral_type: "cybercrime_portal", destination_reference: "" });
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/verification/referrals", { authenticated: true });
      setState({ status: "success", items: res.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const create = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      await apiRequest("/api/v1/verification/referrals", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(form),
      });
      setNotice("Authority referral created.");
      setForm({ report_id: "", referral_type: "cybercrime_portal", destination_reference: "" });
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  const advance = async (id, nextStatus) => {
    setNotice("");
    try {
      await apiRequest(`/api/v1/verification/referrals/${id}`, {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify({ referral_status: nextStatus }),
      });
      setNotice(`Referral updated to ${nextStatus}.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Verification"
        title="Authority referrals"
        description="Track moderated scam escalations to CERTs, bank fraud desks, and cybercrime authorities."
        action={<Link className="vs-button vs-button-secondary" href="/admin/system">System overview</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p>{notice}</p></section>}
      <div className="vs-grid-2">
        <section className="vs-card vs-card-padding">
          <h2>Create referral</h2>
          <form className="vs-form" onSubmit={create} style={{ marginTop: 10 }}>
            <div className="vs-field">
              <label htmlFor="ref-rid">Report UUID</label>
              <input id="ref-rid" value={form.report_id} onChange={(e) => setForm((p) => ({ ...p, report_id: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="ref-type">Destination type</label>
              <select id="ref-type" value={form.referral_type} onChange={(e) => setForm((p) => ({ ...p, referral_type: e.target.value }))}>
                <option value="cybercrime_portal">cybercrime_portal</option>
                <option value="bank_fraud_team">bank_fraud_team</option>
                <option value="sector_cert">sector_cert</option>
                <option value="other">other</option>
              </select>
            </div>
            <div className="vs-field">
              <label htmlFor="ref-dest">Reference ID / Desk</label>
              <input id="ref-dest" minLength={2} value={form.destination_reference} onChange={(e) => setForm((p) => ({ ...p, destination_reference: e.target.value }))} required />
            </div>
            <button className="vs-button vs-button-primary" type="submit">Create referral</button>
          </form>
        </section>

        <section className="vs-card vs-card-padding">
          <h2>Referrals</h2>
          {state.status === "loading" && <LoadingState label="Loading referrals" />}
          {state.status === "error" && <ErrorState title="Reviewer access required" description={state.error.message} onRetry={load} />}
          {state.status === "success" && (
            <div className="vs-list" style={{ marginTop: 10 }}>
              {state.items.map((r) => (
                <div className="vs-list-row" key={r.id}>
                  <div>
                    <strong>{r.report_title}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      {r.referral_type} · {r.destination_reference} · Status: {r.referral_status}
                    </p>
                  </div>
                  <select value={r.referral_status} onChange={(e) => advance(r.id, e.target.value)}>
                    <option value="approved">approved</option>
                    <option value="submitted">submitted</option>
                    <option value="acknowledged">acknowledged</option>
                    <option value="closed">closed</option>
                  </select>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
