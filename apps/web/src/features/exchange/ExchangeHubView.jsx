"use client";

import { useCallback, useEffect, useState } from "react";
import { SolutionCard } from "@/components/exchange/SolutionCard";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

const CATEGORIES = [
  { key: "", label: "All Categories" },
  { key: "upi_payment_fraud", label: "UPI / Payment Fraud" },
  { key: "phishing", label: "Phishing" },
  { key: "impersonation", label: "Impersonation" },
  { key: "fake_support", label: "Fake Support" },
  { key: "investment_fraud", label: "Investment Fraud" },
  { key: "identity_abuse", label: "Identity Abuse" },
  { key: "account_takeover", label: "Account Takeover" },
  { key: "malware", label: "Malware" },
  { key: "data_exposure", label: "Data Exposure" },
  { key: "social_engineering", label: "Social Engineering" },
  { key: "vulnerability_disclosure", label: "Vulnerability Disclosure" },
  { key: "other", label: "Other" },
];

export function ExchangeHubView({ initialSolutions = [], initialOrganizations = [] }) {
  const { token, actor } = useSession();
  const [solutions, setSolutions] = useState(initialSolutions);
  const [organizations, setOrganizations] = useState(initialOrganizations);
  const [loading, setLoading] = useState(initialSolutions.length === 0);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [sourceType, setSourceType] = useState("");
  const [sort, setSort] = useState("recent");

  const [showSubmit, setShowSubmit] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitMessage, setSubmitMessage] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [form, setForm] = useState({
    category: "upi_payment_fraud",
    solution_type: "community_workaround",
    submitter_role_label: "community_member",
    title: "",
    summary: "",
    recovery_steps: "",
    prevention_steps: "",
    contains_sensitive_claims: false,
  });

  const loadFeed = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [solRes, orgRes] = await Promise.all([
        exchangeApi.listSolutions({
          category: category || undefined,
          source_type: sourceType || undefined,
          q: search || undefined,
          sort,
        }),
        exchangeApi.listOrganizations(),
      ]);
      setSolutions(solRes.data || []);
      setOrganizations(orgRes.data || []);
    } catch (err) {
      setError(err.message || "Could not load Scam Solution Exchange.");
    } finally {
      setLoading(false);
    }
  }, [category, sourceType, search, sort]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  async function handleSubmitSolution(e) {
    e.preventDefault();
    if (!token) {
      setSubmitError("Connect your authenticated session first to submit a solution.");
      return;
    }
    setSubmitting(true);
    setSubmitError("");
    setSubmitMessage("");
    try {
      const payload = {
        category: form.category,
        solution_type: form.solution_type,
        submitter_role_label: form.submitter_role_label,
        title: form.title,
        summary: form.summary,
        recovery_steps: form.recovery_steps
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        prevention_steps: form.prevention_steps
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        contains_sensitive_claims: form.contains_sensitive_claims,
      };
      const res = await exchangeApi.submitSolution(payload, token);
      setSubmitMessage(
        `Submitted ${res.data.solution_ref} for V SURAKSHA human verification before public publication.`
      );
      setForm({
        category: "upi_payment_fraud",
        solution_type: "community_workaround",
        submitter_role_label: "community_member",
        title: "",
        summary: "",
        recovery_steps: "",
        prevention_steps: "",
        contains_sensitive_claims: false,
      });
    } catch (err) {
      setSubmitError(err.message || "Could not submit solution.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-8">
      <section className="vs-surface p-6 sm:p-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-3xl space-y-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-200 bg-cyan-50 px-3 py-1 text-xs font-semibold text-cyan-800">
              Scam Solution Exchange · Verified Collaborative Defense
            </span>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              Discover verified scam recovery &amp; prevention solutions
            </h1>
            <p className="text-sm text-[var(--vs-text-secondary)]">
              Every solution is reviewed by V SURAKSHA moderators before public publication.
              Organization-verified guidance is clearly distinguished from community and researcher suggestions,
              and victim details are always protected.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowSubmit((v) => !v)}
            className="shrink-0 rounded-xl bg-[var(--vs-color-primary)] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
          >
            {showSubmit ? "Close Submission Form" : "+ Propose Solution"}
          </button>
        </div>

        {showSubmit ? (
          <form
            onSubmit={handleSubmitSolution}
            className="mt-6 space-y-4 rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold">
                Submit a Community or Researcher Solution
              </h2>
              <span className="text-xs text-[var(--vs-text-secondary)]">
                {actor ? "Submitted for V SURAKSHA human review" : "Sign in via Connect Session to submit"}
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="block text-xs font-semibold">Category</label>
                <select
                  value={form.category}
                  onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))}
                  className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
                >
                  {CATEGORIES.filter((c) => c.key).map((c) => (
                    <option key={c.key} value={c.key}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold">Solution Type</label>
                <select
                  value={form.solution_type}
                  onChange={(e) => setForm((f) => ({ ...f, solution_type: e.target.value }))}
                  className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
                >
                  <option value="community_workaround">Community Suggestion</option>
                  <option value="recovery_guidance">Recovery Guidance</option>
                  <option value="prevention_guide">Prevention Guide</option>
                  <option value="mitigation_steps">Mitigation Steps</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold">Contributor Role</label>
                <select
                  value={form.submitter_role_label}
                  onChange={(e) => setForm((f) => ({ ...f, submitter_role_label: e.target.value }))}
                  className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
                >
                  <option value="community_member">Community Member</option>
                  <option value="researcher">Security Researcher</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold">Solution Title</label>
              <input
                type="text"
                required
                minLength={5}
                maxLength={200}
                value={form.title}
                onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
                placeholder="Concise, actionable title (no victim PII)"
                className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold">Summary</label>
              <textarea
                required
                minLength={20}
                maxLength={4000}
                rows={3}
                value={form.summary}
                onChange={(e) => setForm((f) => ({ ...f, summary: e.target.value }))}
                placeholder="Explain how this protects users or helps victims recover."
                className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold">Recovery Steps (one per line)</label>
                <textarea
                  rows={3}
                  value={form.recovery_steps}
                  onChange={(e) => setForm((f) => ({ ...f, recovery_steps: e.target.value }))}
                  placeholder="Step 1&#10;Step 2"
                  className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold">Prevention Steps (one per line)</label>
                <textarea
                  rows={3}
                  value={form.prevention_steps}
                  onChange={(e) => setForm((f) => ({ ...f, prevention_steps: e.target.value }))}
                  placeholder="Prevention tip 1&#10;Prevention tip 2"
                  className="mt-1 w-full rounded-lg border border-[var(--vs-border)] bg-white px-3 py-2 text-sm"
                />
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs text-[var(--vs-text-secondary)]">
              <input
                type="checkbox"
                checked={form.contains_sensitive_claims}
                onChange={(e) =>
                  setForm((f) => ({ ...f, contains_sensitive_claims: e.target.checked }))
                }
              />
              This submission mentions named organizations, breaches, or sensitive claims requiring priority human review.
            </label>

            {submitError ? (
              <p role="alert" className="text-xs font-medium text-[var(--vs-color-danger)]">
                {submitError}
              </p>
            ) : null}
            {submitMessage ? (
              <p className="text-xs font-medium text-[var(--vs-color-verified)]">{submitMessage}</p>
            ) : null}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-[var(--vs-color-primary)] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {submitting ? "Submitting..." : "Submit for Verification"}
              </button>
            </div>
          </form>
        ) : null}
      </section>

      <section aria-label="Filter solutions" className="vs-surface p-4">
        <div className="grid gap-3 md:grid-cols-4">
          <input
            type="search"
            aria-label="Search solutions"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search scam solutions..."
            className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
          />
          <select
            aria-label="Filter by category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
          >
            {CATEGORIES.map((c) => (
              <option key={c.key} value={c.key}>
                {c.label}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by provenance"
            value={sourceType}
            onChange={(e) => setSourceType(e.target.value)}
            className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
          >
            <option value="">All Sources (Verified &amp; Community)</option>
            <option value="organization_verified">Organization-Verified Solutions Only</option>
            <option value="community_suggestion">Community Suggestions Only</option>
          </select>
          <select
            aria-label="Sort solutions"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="rounded-lg border border-[var(--vs-border)] px-3 py-2 text-sm"
          >
            <option value="recent">Most Recent</option>
            <option value="highest_rated">Highest Rated</option>
            <option value="most_helpful">Most Helpful</option>
          </select>
        </div>
      </section>

      {error ? (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="vs-surface p-8 text-center text-sm text-[var(--vs-text-secondary)]">
          Loading verified solutions...
        </div>
      ) : solutions.length === 0 ? (
        <div className="vs-surface p-8 text-center text-sm text-[var(--vs-text-secondary)]">
          No published solutions match your filters yet.
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {solutions.map((solution) => (
            <SolutionCard key={solution.id} solution={solution} />
          ))}
        </div>
      )}

      {organizations.length > 0 ? (
        <section className="vs-surface p-6">
          <h2 className="text-lg font-semibold">Verified Contributing Organizations</h2>
          <p className="mt-1 text-xs text-[var(--vs-text-secondary)]">
            Banks, fintech companies, and security teams recognized for verified scam remediation and public guidance.
          </p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {organizations.map((org) => (
              <div
                key={org.id}
                className="rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[var(--vs-text-primary)]">
                    {org.display_name}
                  </span>
                  <span className="rounded-full border border-teal-200 bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-800">
                    Verified Org
                  </span>
                </div>
                <div className="mt-2 flex gap-4 text-xs text-[var(--vs-text-secondary)]">
                  <span>Published Solutions: {org.published_solutions_count}</span>
                  <span>Helpful Votes: {org.total_helpful_votes}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
