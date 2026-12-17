"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import PageHeader from "@/components/PageHeader";
import { apiRequest } from "@/lib/api";

export default function CertificationDecisionPage() {
  const { assessmentId } = useParams();
  const [form, setForm] = useState({
    decision: "approve",
    decision_reason: "",
    scope_summary: "",
    valid_days: 365,
  });
  const [notice, setNotice] = useState("");
  const [cert, setCert] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/assurance/assessments/${assessmentId}/certify`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(form),
      });
      setCert(res.data.certification);
      setNotice(
        res.data.certification
          ? `Issued certificate ${res.data.certification.certification_reference}. Now grant consent before public visibility.`
          : `Decision '${res.data.decision}' recorded.`,
      );
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Assurance Certification Authority"
        title="Human-approved V-SEC certification"
        description="Certifications require prior conflict-free review approval and remain private unless organization consent is granted."
        action={<Link className="vs-button vs-button-secondary" href={`/assurance/reviewer/${assessmentId}`}>Back to assessment</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p role="status">{notice}</p></section>}
      <section className="vs-card vs-card-padding">
        <form className="vs-form" onSubmit={submit}>
          <div className="vs-field">
            <label htmlFor="cert-dec">Certification decision</label>
            <select id="cert-dec" value={form.decision} onChange={(e) => setForm((p) => ({ ...p, decision: e.target.value }))}>
              <option value="approve">approve</option>
              <option value="request_more_evidence">request_more_evidence</option>
              <option value="defer">defer</option>
              <option value="reject">reject</option>
            </select>
          </div>
          <div className="vs-field">
            <label htmlFor="cert-scope">Scope summary (10+ chars)</label>
            <textarea id="cert-scope" minLength={10} value={form.scope_summary} onChange={(e) => setForm((p) => ({ ...p, scope_summary: e.target.value }))} required />
          </div>
          <div className="vs-field">
            <label htmlFor="cert-reason">Decision rationale (10+ chars)</label>
            <textarea id="cert-reason" minLength={10} value={form.decision_reason} onChange={(e) => setForm((p) => ({ ...p, decision_reason: e.target.value }))} required />
          </div>
          <button className="vs-button vs-button-primary" type="submit">Submit certification decision</button>
        </form>
        {cert && (
          <div style={{ marginTop: 16 }}>
            <Link className="vs-button vs-button-secondary" href={`/assurance/consent/${assessmentId}`}>
              Manage publication consent for {cert.certification_reference}
            </Link>
          </div>
        )}
      </section>
    </div>
  );
}
