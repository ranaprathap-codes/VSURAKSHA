"use client";

import Link from "next/link";
import { useState } from "react";
import PageHeader from "@/components/PageHeader";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [state, setState] = useState({ status: "idle" });
  const configured = isSupabaseConfigured();

  const submit = async (event) => {
    event.preventDefault();
    if (!configured) {
      setState({
        status: "error",
        message: "Supabase Auth is not configured for password recovery in this environment.",
      });
      return;
    }
    if (!email.trim().includes("@")) {
      setState({ status: "error", message: "Enter the email associated with your account." });
      return;
    }

    setState({ status: "submitting" });
    try {
      const supabase = getSupabaseClient();
      const redirectTo = typeof window !== "undefined" ? `${window.location.origin}/reset-password` : undefined;
      const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), { redirectTo });
      if (error) throw error;
      setState({ status: "success", email: email.trim() });
    } catch (error) {
      setState({ status: "error", message: error.message || "Could not send recovery email." });
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="V-SURAKSHA Identity"
        title="Recover your password"
        description="Request a secure time-limited recovery link via Supabase Auth."
        action={<Link className="vs-button vs-button-secondary" href="/sign-in">Back to sign in</Link>}
      />

      <section className="vs-card vs-card-padding" style={{ maxWidth: 560 }}>
        {state.status === "success" ? (
          <div className="space-y-4">
            <span className="vs-pill vs-pill-verified">Recovery link dispatched</span>
            <p style={{ color: "var(--vs-text-secondary)" }}>
              If an account exists for <strong>{state.email}</strong>, a recovery email has been sent with a link to{" "}
              <code>/reset-password</code>.
            </p>
            <div style={{ display: "flex", gap: 10 }}>
              <Link className="vs-button vs-button-primary" href="/sign-in">Return to sign in</Link>
              <button className="vs-button vs-button-secondary" type="button" onClick={() => setState({ status: "idle" })}>
                Send to another address
              </button>
            </div>
          </div>
        ) : (
          <form className="vs-form" onSubmit={submit} noValidate>
            <div className="vs-field">
              <label htmlFor="recovery-email">Registered email address</label>
              <input
                id="recovery-email"
                type="email"
                autoComplete="email"
                placeholder="you@example.org"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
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
              {state.status === "submitting" ? "Sending recovery link…" : "Send password reset link"}
            </button>
          </form>
        )}
      </section>
    </div>
  );
}
