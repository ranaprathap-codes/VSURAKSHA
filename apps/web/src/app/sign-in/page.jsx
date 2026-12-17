"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import PageHeader from "@/components/PageHeader";
import { isSupabaseConfigured, getSupabaseClient } from "@/lib/supabase";
import { useSession } from "@/providers/SessionProvider";

export default function SignInPage() {
  const router = useRouter();
  const { setAccessToken, error: sessionError } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tokenInput, setTokenInput] = useState("");
  const [state, setState] = useState({ status: "idle" });
  const [tokenBusy, setTokenBusy] = useState(false);
  const configured = isSupabaseConfigured();

  const submit = async (event) => {
    event.preventDefault();
    setState({ status: "submitting" });
    try {
      const { error } = await getSupabaseClient().auth.signInWithPassword({ email, password });
      if (error) throw error;
      router.replace("/my/reports");
    } catch (error) {
      setState({ status: "error", message: error.message });
    }
  };

  const connectToken = async (event) => {
    event.preventDefault();
    setTokenBusy(true);
    const actor = await setAccessToken(tokenInput);
    setTokenBusy(false);
    if (actor) {
      router.replace("/account");
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="V-SURAKSHA Account"
        title="Sign in"
        description="Authenticate via Supabase Auth or connect an environment-issued Bearer JWT. Roles and permissions are loaded server-side from PostgreSQL."
        action={<Link className="vs-button vs-button-secondary" href="/sign-up">Create account</Link>}
      />

      <div className="vs-grid-2">
        <div className="vs-card vs-card-padding">
          <h2>Email &amp; Password (Supabase Auth)</h2>
          <form className="vs-form" style={{ marginTop: 14 }} onSubmit={submit}>
            <div className="vs-field">
              <label htmlFor="email">Email address</label>
              <input id="email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
            </div>
            <div className="vs-field">
              <label htmlFor="password">Password</label>
              <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
            </div>
            {!configured && (
              <p className="vs-form-notice" role="status">
                Supabase browser credentials are not configured (<code>NEXT_PUBLIC_SUPABASE_URL</code> / <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code>). Use the Local JWT Session panel to sign in locally.
              </p>
            )}
            {state.status === "error" && <p className="vs-field-error" role="alert">{state.message}</p>}
            <button className="vs-button vs-button-primary" type="submit" disabled={!configured || state.status === "submitting"}>
              {state.status === "submitting" ? "Signing in…" : "Sign in"}
            </button>
          </form>
        </div>

        <div className="vs-card vs-card-padding">
          <h2>Connect Bearer Session Token (Local / API JWT)</h2>
          <p style={{ fontSize: 13, color: "var(--vs-text-secondary)", marginTop: 6 }}>
            In local mode, generate test tokens with <code>python backend/scripts/local_tokens.py</code> and paste any persona JWT below.
          </p>
          <form className="vs-form" style={{ marginTop: 14 }} onSubmit={connectToken}>
            <div className="vs-field">
              <label htmlFor="bearer-jwt">Bearer Access Token</label>
              <textarea
                id="bearer-jwt"
                rows={4}
                autoComplete="off"
                spellCheck={false}
                placeholder="Paste eyJ... token (with or without Bearer prefix)"
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
                required
              />
            </div>
            {sessionError && <p className="vs-field-error" role="alert">{sessionError}</p>}
            <button className="vs-button vs-button-secondary" type="submit" disabled={tokenBusy}>
              {tokenBusy ? "Verifying token…" : "Verify & Connect Session"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
