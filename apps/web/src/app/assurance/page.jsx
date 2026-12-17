"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AssurancePage() {
  const [state, setState] = useState({ status: "loading" });
  const [orgs, setOrgs] = useState([]);
  const [methodology, setMethodology] = useState(null);
  const [form, setForm] = useState({ organization_id: "", product_name: "", scope_description: "", authorized_assets: "" });
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [methRes, orgRes, assessRes] = await Promise.all([
        apiRequest("/api/v1/assurance/methodology"),
        apiRequest("/api/v1/enterprise/organizations", { authenticated: true }).catch(() => ({ data: [] })),
        apiRequest("/api/v1/assurance/assessments", { authenticated: true }),
      ]);
      setMethodology(methRes.data);
      const myOrgs = orgRes.data || [];
      setOrgs(myOrgs);
      if (myOrgs[0]?.id) {
        setForm((prev) => prev.organization_id ? prev : { ...prev, organization_id: myOrgs[0].id });
      }
      setState({ status: "success", assessments: assessRes.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const assets = form.authorized_assets.split(",").map((s) => s.trim()).filter(Boolean);
      const res = await apiRequest("/api/v1/assurance/assessments", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({
          organization_id: form.organization_id,
          product_name: form.product_name,
          scope_description: form.scope_description,
          authorized_assets: assets.length ? assets : ["https://app.example.org"],
        }),
      });
      setNotice(`Assessment requested (${res.data.id}). Status: ${res.data.status}.`);
      setForm((prev) => ({ ...prev, product_name: "", scope_description: "", authorized_assets: "" }));
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Assurance & V-SEC"
        title="Security assurance & certification"
        description="Request scoped V-SEC assessments, run company-hosted mTLS/offline agents, and publish human-approved certifications."
        action={
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <Link className="vs-button vs-button-secondary" href="/assurance/agent">
              Agents &amp; Packages
            </Link>
            <Link className="vs-button vs-button-secondary" href="/assurance/reviewer/queue">
              Reviewer Queue
            </Link>
            <Link className="vs-button vs-button-secondary" href="/assurance/methodology">
              V-SEC Methodology
            </Link>
            <Link className="vs-button vs-button-primary" href="/certifications">
              Public Verifier
            </Link>
          </div>
        }
      />

      {notice && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <p role="status">{notice}</p>
        </section>
      )}

      {methodology && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <div className="vs-card-header">
            <h2>V-SEC Criteria Weights (Provisional 1.0)</h2>
            <span className="vs-pill">{methodology.criteria?.length || 0} criteria</span>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {methodology.criteria?.map((c) => (
              <span className="vs-pill" key={c.id}>
                {c.criterion_name}: {c.weight}%
              </span>
            ))}
          </div>
        </section>
      )}

      {state.status === "loading" && (
        <section className="vs-card vs-card-padding">
          <LoadingState label="Loading assessments" />
        </section>
      )}
      {state.status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Sign in to manage assurance assessments" description={state.error.message} onRetry={load} />
        </section>
      )}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <h2>Request V-SEC assessment</h2>
            <form className="vs-form" onSubmit={handleCreate} style={{ marginTop: 12 }}>
              <div className="vs-field">
                <label htmlFor="assess-org">Organization</label>
                <select
                  id="assess-org"
                  value={form.organization_id}
                  onChange={(e) => setForm((prev) => ({ ...prev, organization_id: e.target.value }))}
                  required
                >
                  <option value="">Select organization</option>
                  {orgs.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.display_name} ({o.membership_role})
                    </option>
                  ))}
                </select>
              </div>
              <div className="vs-field">
                <label htmlFor="assess-product">Product name</label>
                <input
                  id="assess-product"
                  minLength={2}
                  value={form.product_name}
                  onChange={(e) => setForm((prev) => ({ ...prev, product_name: e.target.value }))}
                  required
                />
              </div>
              <div className="vs-field">
                <label htmlFor="assess-assets">Authorized assets (comma separated)</label>
                <input
                  id="assess-assets"
                  placeholder="https://pay.example.org, api.example.org"
                  value={form.authorized_assets}
                  onChange={(e) => setForm((prev) => ({ ...prev, authorized_assets: e.target.value }))}
                  required
                />
              </div>
              <div className="vs-field">
                <label htmlFor="assess-scope">Scope description</label>
                <textarea
                  id="assess-scope"
                  minLength={10}
                  value={form.scope_description}
                  onChange={(e) => setForm((prev) => ({ ...prev, scope_description: e.target.value }))}
                  required
                />
              </div>
              <button className="vs-button vs-button-primary" type="submit">
                Submit assessment request
              </button>
            </form>
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header">
              <h2>Assessments</h2>
              <span className="vs-pill">{state.assessments.length}</span>
            </div>
            {state.assessments.length === 0 ? (
              <EmptyState title="No assessments yet" description="Create an assessment request to begin." />
            ) : (
              <div className="vs-list">
                {state.assessments.map((a) => (
                  <div className="vs-list-row" key={a.id}>
                    <div>
                      <strong>
                        {a.organization_name} · {a.product_name} ({a.product_version})
                      </strong>
                      <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Status: {a.status}</p>
                    </div>
                    <Link
                      className="vs-button vs-button-secondary"
                      href={`/assurance/reviewer/${a.id}`}
                    >
                      Inspect
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
