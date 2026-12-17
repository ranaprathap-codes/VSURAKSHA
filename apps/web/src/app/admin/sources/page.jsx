"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AdminSourcesPage() {
  const [state, setState] = useState({ status: "loading" });
  const [form, setForm] = useState({ source_name: "", source_type: "official", source_url: "https://" });
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/verification/sources", { authenticated: true });
      setState({ status: "success", items: res.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const addSource = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      await apiRequest("/api/v1/verification/sources", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(form),
      });
      setNotice("Trusted source registered (pending approval).");
      setForm({ source_name: "", source_type: "official", source_url: "https://" });
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  const updateStatus = async (id, nextStatus) => {
    setNotice("");
    try {
      await apiRequest(`/api/v1/verification/sources/${id}`, {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify({ verification_status: nextStatus }),
      });
      setNotice(`Source marked ${nextStatus}.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Verification"
        title="Trusted intelligence sources"
        description="Manage verified external advisories, CERT feeds, and partner intelligence publishers."
        action={<Link className="vs-button vs-button-secondary" href="/admin/system">System overview</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p>{notice}</p></section>}
      <div className="vs-grid-2">
        <section className="vs-card vs-card-padding">
          <h2>Add trusted source</h2>
          <form className="vs-form" onSubmit={addSource} style={{ marginTop: 10 }}>
            <div className="vs-field">
              <label htmlFor="src-name">Source name</label>
              <input id="src-name" minLength={2} value={form.source_name} onChange={(e) => setForm((p) => ({ ...p, source_name: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="src-type">Type</label>
              <select id="src-type" value={form.source_type} onChange={(e) => setForm((p) => ({ ...p, source_type: e.target.value }))}>
                <option value="official">official</option>
                <option value="partner">partner</option>
                <option value="community">community</option>
                <option value="researcher">researcher</option>
              </select>
            </div>
            <div className="vs-field">
              <label htmlFor="src-url">URL</label>
              <input id="src-url" type="url" value={form.source_url} onChange={(e) => setForm((p) => ({ ...p, source_url: e.target.value }))} required />
            </div>
            <button className="vs-button vs-button-primary" type="submit">Register source</button>
          </form>
        </section>

        <section className="vs-card vs-card-padding">
          <h2>Registered sources</h2>
          {state.status === "loading" && <LoadingState label="Loading trusted sources" />}
          {state.status === "error" && <ErrorState title="Unable to load sources" description={state.error.message} onRetry={load} />}
          {state.status === "success" && (
            <div className="vs-list" style={{ marginTop: 10 }}>
              {state.items.map((s) => (
                <div className="vs-list-row" key={s.id}>
                  <div>
                    <strong>{s.source_name}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      {s.source_type} · {s.source_url} · {s.verification_status}
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button className="vs-button vs-button-primary" type="button" onClick={() => updateStatus(s.id, "approved")}>Approve</button>
                    <button className="vs-button vs-button-secondary" type="button" onClick={() => updateStatus(s.id, "retired")}>Retire</button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
