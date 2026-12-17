"use client";

import Link from "next/link";
import { useState } from "react";
import PageHeader from "@/components/PageHeader";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";

export default function ResetPasswordPage() {
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [state, setState] = useState({ status: "idle" });
  const configured = isSupabaseConfigured();

  const submit = async (event) => {
    event.preventDefault();
    if (!configured) {
      setState({
        status: "error",
        message: "Supabase Auth is not configured for password updates in this environment.",
      });
      return;
    }
    if (password.length < 8) {
      setState({ status: "error", message: "New password must be at least 8 characters." });
      return;
    }
    if (password !== confirm) {
      setState({ status: "error", message: "Passwords do not match." });
      return;
    }

    setState({ status: "submitting" });
    try {
      const supabase = getSupabaseClient();
      const { error } = await supabase.auth.updateUser({ password });
      if (error) throw error;
      setState({ status: "success" });
    } catch (error) {
      setState({
        status: "error",
        message: error.message || "Could not update password. Open this page from your recovery email link.",
      });
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="V-SURAKSHA Identity"
        title="Set a new password"
        description="Complete password rotation after following the recovery link sent to your verified email."
        action={<Link className="vs-button vs-button-secondary" href="/sign-in">Sign in</Link>}
      />

      <section className="vs-card vs-card-padding" style={{ maxWidth: 560 }}>
        {state.status === "success" ? (
          <div className="space-y-4">
            <span className="vs-pill vs-pill-verified">Password updated</span>
            <p style={{ color: "var(--vs-text-secondary)" }}>
              Your credentials have been updated. You can now access your account and V-SURAKSHA modules.
            </p>
            <div style={{ display: "flex", gap: 10 }}>
              <Link className="vs-button vs-button-primary" href="/account">Go to account</Link>
              <Link className="vs-button vs-button-secondary" href="/exchange">Open Solution Exchange</Link>
            </div>
          </div>
        ) : (
          <form className="vs-form" onSubmit={submit} noValidate>
            <div className="vs-field">
              <label htmlFor="new-password">New password</label>
              <input
                id="new-password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <div className="vs-field">
              <label htmlFor="confirm-new-password">Confirm new password</label>
              <input
                id="confirm-new-password"
                type="password"
                autoComplete="new-password"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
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
              {state.status === "submitting" ? "Updating password…" : "Update password"}
            </button>
          </form>
        )}
      </section>
    </div>
  );
}
