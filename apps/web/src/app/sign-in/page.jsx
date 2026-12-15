"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import PageHeader from "@/components/PageHeader";
import { isSupabaseConfigured, getSupabaseClient } from "@/lib/supabase";

export default function SignInPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [state, setState] = useState({ status: "idle" });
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

  return (
    <div className="vs-auth">
      <div className="vs-card vs-card-padding vs-auth-card">
        <PageHeader eyebrow="V-SURAKSHA account" title="Sign in" description="Your Supabase Auth access token is sent to the API as a Bearer token. Permissions remain server-authoritative." />
        <form className="vs-form" onSubmit={submit}>
          <div className="vs-field">
            <label htmlFor="email">Email address</label>
            <input id="email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
          </div>
          <div className="vs-field">
            <label htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
          </div>
          {!configured && <p className="vs-field-error" role="alert">Sign-in configuration is missing. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.</p>}
          {state.status === "error" && <p className="vs-field-error" role="alert">{state.message}</p>}
          <button className="vs-button vs-button-primary" type="submit" disabled={!configured || state.status === "submitting"}>
            {state.status === "submitting" ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </div>
    </div>
  );
}
