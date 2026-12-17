"use client";

import Link from "next/link";
import { useState } from "react";
import PageHeader from "@/components/PageHeader";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";
import { useSession } from "@/providers/SessionProvider";

export default function VerifyEmailPage() {
  const { actor } = useSession();
  const configured = isSupabaseConfigured();
  const [email, setEmail] = useState(actor?.email || "");
  const [otp, setOtp] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const verifyCode = async (event) => {
    event.preventDefault();
    if (!configured) {
      setErrorMsg("Supabase Auth is not configured in this environment.");
      return;
    }
    if (!email.trim() || !otp.trim()) {
      setErrorMsg("Enter both your email address and verification token.");
      return;
    }
    setBusy(true);
    setErrorMsg("");
    setStatusMsg("");
    try {
      const supabase = getSupabaseClient();
      const { error } = await supabase.auth.verifyOtp({
        email: email.trim(),
        token: otp.trim(),
        type: "signup",
      });
      if (error) throw error;
      setStatusMsg("Email verified successfully. Your account session is now confirmed.");
    } catch (error) {
      setErrorMsg(error.message || "Could not verify code.");
    } finally {
      setBusy(false);
    }
  };

  const resend = async () => {
    if (!configured) {
      setErrorMsg("Supabase Auth is not configured in this environment.");
      return;
    }
    if (!email.trim()) {
      setErrorMsg("Enter your email address first to resend verification.");
      return;
    }
    setBusy(true);
    setErrorMsg("");
    setStatusMsg("");
    try {
      const supabase = getSupabaseClient();
      const { error } = await supabase.auth.resend({
        type: "signup",
        email: email.trim(),
      });
      if (error) throw error;
      setStatusMsg(`Verification link resent to ${email.trim()}.`);
    } catch (error) {
      setErrorMsg(error.message || "Could not resend verification email.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="V-SURAKSHA Identity"
        title="Verify your email address"
        description="Confirm email ownership to unlock report submission, Solution Exchange feedback, and Awareness rewards."
        action={<Link className="vs-button vs-button-secondary" href="/account">Account overview</Link>}
      />

      <section className="vs-card vs-card-padding" style={{ maxWidth: 620 }}>
        {actor?.email_verified ? (
          <div className="space-y-4">
            <span className="vs-pill vs-pill-verified">Email verified</span>
            <p style={{ color: "var(--vs-text-secondary)" }}>
              Your active session (<strong>{actor.email}</strong>) is already verified.
            </p>
            <div style={{ display: "flex", gap: 10 }}>
              <Link className="vs-button vs-button-primary" href="/onboarding">Complete onboarding</Link>
              <Link className="vs-button vs-button-secondary" href="/reports/new">Submit a report</Link>
            </div>
          </div>
        ) : (
          <form className="vs-form" onSubmit={verifyCode} noValidate>
            <div className="vs-field">
              <label htmlFor="verify-email">Email address</label>
              <input
                id="verify-email"
                type="email"
                placeholder="you@example.org"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="vs-field">
              <label htmlFor="verify-otp">6-digit confirmation code</label>
              <input
                id="verify-otp"
                type="text"
                inputMode="numeric"
                placeholder="123456"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
              />
              <span>Or click the verification link directly inside your Supabase confirmation email.</span>
            </div>
            {errorMsg && <p role="alert" className="vs-field-error">{errorMsg}</p>}
            {statusMsg && <p role="status" className="vs-pill vs-pill-verified">{statusMsg}</p>}
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button className="vs-button vs-button-primary" type="submit" disabled={busy}>
                {busy ? "Verifying…" : "Verify code"}
              </button>
              <button className="vs-button vs-button-secondary" type="button" onClick={resend} disabled={busy}>
                Resend confirmation email
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
