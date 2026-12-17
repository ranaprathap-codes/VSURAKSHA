"use client";

import Link from "next/link";
import { useState } from "react";
import PageHeader from "@/components/PageHeader";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";

export default function SignUpPage() {
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [state, setState] = useState({ status: "idle" });
  const configured = isSupabaseConfigured();

  const submit = async (event) => {
    event.preventDefault();
    if (!configured) {
      setState({
        status: "error",
        message: "Supabase Auth is not configured in NEXT_PUBLIC_SUPABASE_* environment variables.",
      });
      return;
    }
    if (displayName.trim().length < 2) {
      setState({ status: "error", message: "Display name must be at least 2 characters." });
      return;
    }
    if (!email.trim().includes("@")) {
      setState({ status: "error", message: "Enter a valid email address." });
      return;
    }
    if (password.length < 8) {
      setState({ status: "error", message: "Password must be at least 8 characters." });
      return;
    }
    if (password !== confirmPassword) {
      setState({ status: "error", message: "Passwords do not match." });
      return;
    }

    setState({ status: "submitting" });
    try {
      const supabase = getSupabaseClient();
      const emailRedirectTo = typeof window !== "undefined" ? `${window.location.origin}/verify-email` : undefined;
      const { data, error } = await supabase.auth.signUp({
        email: email.trim(),
        password,
        options: {
          emailRedirectTo,
          data: { display_name: displayName.trim() },
        },
      });
      if (error) throw error;
      setState({
        status: "success",
        needsVerification: !data?.session,
        email: email.trim(),
      });
    } catch (error) {
      setState({ status: "error", message: error.message || "Could not create account." });
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="V-SURAKSHA Identity"
        title="Create your account"
        description="Join V-SURAKSHA to report scams privately, collaborate on Scam Solution Exchange, earn Awareness tokens, and access Cyber Lab."
        action={<Link className="vs-button vs-button-secondary" href="/sign-in">Already have an account? Sign in</Link>}
      />

      <div className="vs-grid-2">
        <section className="vs-card vs-card-padding">
          {!configured && (
            <div className="vs-pill vs-pill-danger" style={{ marginBottom: 14 }}>
              Supabase Auth is not configured in this environment. Use the Session Bar with an ES256 test JWT for local pilot testing.
            </div>
          )}

          {state.status === "success" ? (
            <div className="space-y-4">
              <div className="vs-pill vs-pill-verified">Account registration recorded</div>
              <h2 style={{ fontSize: "1.25rem", fontWeight: 700 }}>
                {state.needsVerification ? "Check your inbox to verify your email" : "Your session is active"}
              </h2>
              <p style={{ color: "var(--vs-text-secondary)", fontSize: "0.9375rem" }}>
                {state.needsVerification
                  ? `We sent a confirmation link and verification code to ${state.email}.`
                  : `Signed in as ${state.email}. Complete your profile onboarding to personalize your workspace.`}
              </p>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <Link className="vs-button vs-button-primary" href={state.needsVerification ? "/verify-email" : "/onboarding"}>
                  {state.needsVerification ? "Verify email" : "Continue to onboarding"}
                </Link>
                <Link className="vs-button vs-button-secondary" href="/exchange">
                  Browse Solution Exchange
                </Link>
              </div>
            </div>
          ) : (
            <form className="vs-form" onSubmit={submit} noValidate>
              <div className="vs-field">
                <label htmlFor="display_name">Full or display name</label>
                <input
                  id="display_name"
                  name="display_name"
                  type="text"
                  autoComplete="name"
                  placeholder="Aarav Mehta"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  required
                />
              </div>
              <div className="vs-field">
                <label htmlFor="email">Email address</label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.org"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
              <div className="vs-field">
                <label htmlFor="password">Password</label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="new-password"
                  placeholder="At least 8 characters"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>
              <div className="vs-field">
                <label htmlFor="confirm_password">Confirm password</label>
                <input
                  id="confirm_password"
                  name="confirm_password"
                  type="password"
                  autoComplete="new-password"
                  placeholder="Re-enter password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                />
              </div>

              {state.status === "error" && (
                <p role="alert" className="vs-field-error">{state.message}</p>
              )}

              <button
                className="vs-button vs-button-primary"
                type="submit"
                disabled={state.status === "submitting"}
              >
                {state.status === "submitting" ? "Creating account…" : "Create account"}
              </button>
            </form>
          )}
        </section>

        <aside className="vs-card vs-card-padding space-y-4">
          <span className="vs-pill vs-pill-verified">Privacy & Governance</span>
          <h2 style={{ fontSize: "1.125rem", fontWeight: 700 }}>Server-enforced RBAC & tenant isolation</h2>
          <p style={{ color: "var(--vs-text-secondary)", fontSize: "0.9rem" }}>
            All new accounts begin with standard citizen & researcher permissions (`report.create`, Exchange participation,
            Awareness learning paths, and Cyber Lab exercises).
          </p>
          <ul style={{ margin: 0, paddingLeft: 18, color: "var(--vs-text-secondary)", fontSize: "0.875rem", display: "grid", gap: 8 }}>
            <li>Organization membership and enterprise moderation roles require admin approval or verified domain onboarding.</li>
            <li>Victim PII and evidence uploads remain isolated behind signed private storage buckets and Row Level Security.</li>
            <li>Already registered? <Link href="/verify-email">Confirm verification</Link> or <Link href="/forgot-password">reset a forgotten password</Link>.</li>
          </ul>
        </aside>
      </div>
    </div>
  );
}
