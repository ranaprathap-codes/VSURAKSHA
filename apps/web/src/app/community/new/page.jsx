"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { apiRequest } from "@/lib/api";

export default function NewCommunityNotePage() {
  const [threats, setThreats] = useState([]);
  const [reports, setReports] = useState([]);
  const [form, setForm] = useState({
    threat_id: "",
    report_id: "",
    contribution_type: "indicator_context",
    title: "",
    body: "",
  });
  const [notice, setNotice] = useState("");
  const [createdId, setCreatedId] = useState("");

  useEffect(() => {
    apiRequest("/api/v1/threats")
      .then((res) => {
        const list = res.data || [];
        setThreats(list);
        if (list[0]?.id) {
          setForm((p) => (p.threat_id || p.report_id ? p : { ...p, threat_id: list[0].id }));
        }
      })
      .catch(() => {});
    apiRequest("/api/v1/reports/mine", { authenticated: true })
      .then((res) => setReports(res.data || []))
      .catch(() => {});
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const payload = {
        contribution_type: form.contribution_type,
        title: form.title,
        body: form.body,
        ...(form.threat_id ? { threat_id: form.threat_id } : {}),
        ...(form.report_id ? { report_id: form.report_id } : {}),
      };
      const res = await apiRequest("/api/v1/network/collaborations", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(payload),
      });
      setCreatedId(res.data.id);
      setNotice("Collaboration note submitted for moderation!");
      setForm((p) => ({ ...p, title: "", body: "" }));
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Network Collaboration"
        title="Share researcher note"
        description="Attach technical indicators, campaign links, or mitigation notes to a published threat or your report."
        action={<Link className="vs-button vs-button-secondary" href="/community">Back to community</Link>}
      />
      {notice && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <p role="status">{notice}</p>
          {createdId && <Link href={`/community/${createdId}`} className="vs-button vs-button-secondary" style={{ marginTop: 8 }}>View note</Link>}
        </section>
      )}
      <section className="vs-card vs-card-padding">
        <form className="vs-form" onSubmit={submit}>
          <div className="vs-field">
            <label htmlFor="cn-threat">Related published threat</label>
            <select
              id="cn-threat"
              value={form.threat_id}
              onChange={(e) => setForm((p) => ({ ...p, threat_id: e.target.value }))}
            >
              <option value="">None (use report below)</option>
              {threats.map((t) => (
                <option key={t.id} value={t.id}>{t.threat_id || t.id.slice(0, 8)} · {t.title}</option>
              ))}
            </select>
          </div>
          <div className="vs-field">
            <label htmlFor="cn-report">Or one of your reports (optional)</label>
            <select
              id="cn-report"
              value={form.report_id}
              onChange={(e) => setForm((p) => ({ ...p, report_id: e.target.value }))}
            >
              <option value="">None</option>
              {reports.map((r) => (
                <option key={r.id} value={r.id}>{r.title} ({r.submission_status})</option>
              ))}
            </select>
          </div>
          <div className="vs-field">
            <label htmlFor="cn-type">Contribution type</label>
            <select id="cn-type" value={form.contribution_type} onChange={(e) => setForm((p) => ({ ...p, contribution_type: e.target.value }))}>
              <option value="indicator_context">indicator_context</option>
              <option value="campaign_link">campaign_link</option>
              <option value="mitigation_note">mitigation_note</option>
              <option value="evidence_verification">evidence_verification</option>
              <option value="peer_review">peer_review</option>
            </select>
          </div>
          <div className="vs-field">
            <label htmlFor="cn-title">Title (4+ chars)</label>
            <input id="cn-title" minLength={4} value={form.title} onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))} required />
          </div>
          <div className="vs-field">
            <label htmlFor="cn-body">Body (10+ chars)</label>
            <textarea id="cn-body" minLength={10} value={form.body} onChange={(e) => setForm((p) => ({ ...p, body: e.target.value }))} required />
          </div>
          <button className="vs-button vs-button-primary" type="submit">Submit collaboration note</button>
        </form>
      </section>
    </div>
  );
}
