"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import PageHeader from "@/components/PageHeader";
import ReportAccessError from "@/components/ReportAccessError";
import { Icon } from "@/components/Icon";
import { apiRequest } from "@/lib/api";
import {
  REPORT_CATEGORIES,
  REPORT_CHANNELS,
  ONGOING_OPTIONS,
  getReport,
  reportErrorMessage,
  validateReport,
} from "@/lib/reports";

export default function ReportForm() {
  const router = useRouter();
  const [values, setValues] = useState({
    category: "",
    title: "",
    description: "",
    channel: "",
    is_ongoing: "",
  });
  const [errors, setErrors] = useState({});
  const [state, setState] = useState({ status: "idle" });

  const update = (event) => {
    setValues((current) => ({ ...current, [event.target.name]: event.target.value }));
    setErrors((current) => ({ ...current, [event.target.name]: undefined }));
  };

  const submit = async (event) => {
    event.preventDefault();
    const validation = validateReport(values);
    setErrors(validation);
    if (Object.keys(validation).length) return;

    const payload = {
      category: values.category,
      title: values.title.trim(),
      description: values.description.trim(),
      ...(values.channel ? { channel: values.channel } : {}),
      ...(values.is_ongoing ? { is_ongoing: values.is_ongoing } : {}),
    };
    setState({ status: "submitting" });
    try {
      const result = await apiRequest("/api/v1/reports", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(payload),
      });
      const report = getReport(result);
      router.push(`/reports/${encodeURIComponent(report.id)}`);
    } catch (error) {
      setState({ status: "error", error });
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Suraksha Network"
        title="Submit a threat report"
        description="Share observable facts for human review. The server assigns status and visibility."
      />
      {state.status === "success" && <div role="status">Report submitted.</div>}
      <div className="vs-grid-2">
        <form className="vs-card vs-card-padding vs-form" onSubmit={submit} noValidate>
          <div className="vs-field">
            <label htmlFor="category">Category <span aria-hidden="true">*</span></label>
            <select id="category" name="category" value={values.category} onChange={update} aria-invalid={Boolean(errors.category)} aria-describedby={errors.category ? "category-error" : undefined} required>
              <option value="">Select category</option>
              {REPORT_CATEGORIES.map((category) => <option value={category} key={category}>{category.replaceAll("_", " ")}</option>)}
            </select>
            {errors.category && <span className="vs-field-error" id="category-error">{errors.category}</span>}
          </div>
          <div className="vs-field">
            <label htmlFor="title">Report title <span aria-hidden="true">*</span></label>
            <input id="title" name="title" minLength={5} maxLength={180} value={values.title} onChange={update} aria-invalid={Boolean(errors.title)} aria-describedby={errors.title ? "title-error" : undefined} required />
            {errors.title && <span className="vs-field-error" id="title-error">{errors.title}</span>}
          </div>
          <div className="vs-field">
            <label htmlFor="description">What happened? <span aria-hidden="true">*</span></label>
            <textarea id="description" name="description" minLength={20} maxLength={20000} value={values.description} onChange={update} aria-invalid={Boolean(errors.description)} aria-describedby={errors.description ? "description-error" : "description-help"} required />
            <span id="description-help">20–20,000 characters. Do not include passwords, OTPs, or payment credentials.</span>
            {errors.description && <span className="vs-field-error" id="description-error">{errors.description}</span>}
          </div>
          <div className="vs-field">
            <label htmlFor="channel">Channel (optional)</label>
            <select id="channel" name="channel" value={values.channel} onChange={update} aria-invalid={Boolean(errors.channel)} aria-describedby={errors.channel ? "channel-error" : undefined}>
              <option value="">Not specified</option>
              {REPORT_CHANNELS.map((channel) => <option value={channel} key={channel}>{channel.replaceAll("_", " ")}</option>)}
            </select>
            {errors.channel && <span className="vs-field-error" id="channel-error">{errors.channel}</span>}
          </div>
          <div className="vs-field">
            <label htmlFor="is_ongoing">Is it ongoing? (optional)</label>
            <select id="is_ongoing" name="is_ongoing" value={values.is_ongoing} onChange={update} aria-invalid={Boolean(errors.is_ongoing)} aria-describedby={errors.is_ongoing ? "ongoing-error" : undefined}>
              <option value="">Not specified</option>
              {ONGOING_OPTIONS.map((option) => <option value={option} key={option}>{option}</option>)}
            </select>
            {errors.is_ongoing && <span className="vs-field-error" id="ongoing-error">{errors.is_ongoing}</span>}
          </div>
          <p className="vs-form-notice">Evidence upload is not yet available. This endpoint does not support idempotency keys; do not retry if the submission result is uncertain.</p>
          {state.status === "error" && (
            <div role="alert" className="vs-state vs-state-error">
              <strong>Submission not confirmed</strong>
              <p>{reportErrorMessage(state.error)}{state.error.requestId ? ` Request ID: ${state.error.requestId}` : ""}</p>
              {state.error.status === 401 && <Link className="vs-button vs-button-secondary" href="/sign-in">Sign in</Link>}
            </div>
          )}
          <button className="vs-button vs-button-primary" type="submit" disabled={state.status === "submitting"}>
            <Icon name="report" size={18} /> {state.status === "submitting" ? "Submitting…" : "Submit report"}
          </button>
        </form>
        <aside className="vs-card vs-card-padding">
          <h2>Before you submit</h2>
          <p>Reports are private by default and remain unverified until a human reviewer makes an authorized decision. Reporter, visibility, and status are assigned by the service.</p>
          <Link className="vs-card-header-link" href="/my/reports">View my reports <Icon name="arrow" size={16} /></Link>
        </aside>
      </div>
    </div>
  );
}
