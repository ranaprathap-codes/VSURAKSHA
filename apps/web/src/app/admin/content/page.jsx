"use client";

import Link from "next/link";
import { useState } from "react";
import PageHeader from "@/components/PageHeader";
import { apiRequest } from "@/lib/api";

export default function AdminContentPage() {
  const [notice, setNotice] = useState("");
  const [artForm, setArtForm] = useState({
    title: "",
    slug: "",
    summary: "",
    content: "",
    category: "upi_fraud",
    publish: true,
  });
  const [labForm, setLabForm] = useState({
    scenario_key: "",
    title: "",
    description: "",
    objective: "",
    difficulty: "medium",
  });

  const createArticle = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest("/api/v1/awareness/articles", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(artForm),
      });
      setNotice(`Article '${res.data.slug}' created (${res.data.status}).`);
      setArtForm({ title: "", slug: "", summary: "", content: "", category: "upi_fraud", publish: true });
    } catch (err) {
      setNotice(err.message);
    }
  };

  const createScenario = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest("/api/v1/lab/scenarios", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(labForm),
      });
      setNotice(`Lab scenario '${res.data.scenario_key}' published.`);
      setLabForm({ scenario_key: "", title: "", description: "", objective: "", difficulty: "medium" });
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Administration"
        title="Awareness & Cyber Lab content publishing"
        description="Publish educational scam prevention articles and synthetic Security Lab scenarios."
        action={<Link className="vs-button vs-button-secondary" href="/admin/system">System overview</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p role="status">{notice}</p></section>}
      <div className="vs-grid-2">
        <section className="vs-card vs-card-padding">
          <h2>Publish Awareness article</h2>
          <form className="vs-form" onSubmit={createArticle} style={{ marginTop: 10 }}>
            <div className="vs-field">
              <label htmlFor="art-title">Title (5+ chars)</label>
              <input id="art-title" minLength={5} value={artForm.title} onChange={(e) => setArtForm((p) => ({ ...p, title: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="art-slug">Slug (lowercase-hyphens)</label>
              <input id="art-slug" minLength={3} value={artForm.slug} onChange={(e) => setArtForm((p) => ({ ...p, slug: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="art-sum">Summary (5+ chars)</label>
              <input id="art-sum" minLength={5} value={artForm.summary} onChange={(e) => setArtForm((p) => ({ ...p, summary: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="art-body">Content (20+ chars)</label>
              <textarea id="art-body" minLength={20} value={artForm.content} onChange={(e) => setArtForm((p) => ({ ...p, content: e.target.value }))} required />
            </div>
            <button className="vs-button vs-button-primary" type="submit">Create article</button>
          </form>
        </section>

        <section className="vs-card vs-card-padding">
          <h2>Publish Security Lab scenario</h2>
          <form className="vs-form" onSubmit={createScenario} style={{ marginTop: 10 }}>
            <div className="vs-field">
              <label htmlFor="sc-key">Scenario key</label>
              <input id="sc-key" minLength={3} value={labForm.scenario_key} onChange={(e) => setLabForm((p) => ({ ...p, scenario_key: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="sc-title">Title</label>
              <input id="sc-title" minLength={5} value={labForm.title} onChange={(e) => setLabForm((p) => ({ ...p, title: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="sc-obj">Objective</label>
              <input id="sc-obj" minLength={5} value={labForm.objective} onChange={(e) => setLabForm((p) => ({ ...p, objective: e.target.value }))} required />
            </div>
            <div className="vs-field">
              <label htmlFor="sc-desc">Description</label>
              <textarea id="sc-desc" minLength={10} value={labForm.description} onChange={(e) => setLabForm((p) => ({ ...p, description: e.target.value }))} required />
            </div>
            <button className="vs-button vs-button-primary" type="submit">Publish scenario</button>
          </form>
        </section>
      </div>
    </div>
  );
}
