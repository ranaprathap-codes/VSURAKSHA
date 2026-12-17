"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { apiRequest } from "@/lib/api";
import { useSession } from "@/providers/SessionProvider";

const LOCALES = [
  { code: "en-IN", label: "English (India)" },
  { code: "en-US", label: "English (Global)" },
  { code: "hi-IN", label: "Hindi" },
  { code: "ta-IN", label: "Tamil" },
  { code: "te-IN", label: "Telugu" },
  { code: "mr-IN", label: "Marathi" },
];

export default function OnboardingPage() {
  const { actor, token, refresh } = useSession();
  const [displayName, setDisplayName] = useState("");
  const [preferredLocale, setPreferredLocale] = useState("en-IN");
  const [roleTrack, setRoleTrack] = useState("citizen");
  const [state, setState] = useState({ status: "idle" });

  useEffect(() => {
    if (actor) {
      if (actor.display_name) setDisplayName(actor.display_name);
      if (actor.preferred_locale) setPreferredLocale(actor.preferred_locale);
    }
  }, [actor]);

  const saveProfile = async (event) => {
    event.preventDefault();
    if (!token) {
      setState({ status: "error", message: "Sign in first to save your onboarding profile." });
      return;
    }
    if (displayName.trim().length < 2 || displayName.trim().length > 80) {
      setState({ status: "error", message: "Display name must be 2–80 characters." });
      return;
    }
    setState({ status: "saving" });
    try {
      await apiRequest("/api/v1/me", {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify({
          display_name: displayName.trim(),
          preferred_locale: preferredLocale,
        }),
      });
      await refresh();
      setState({ status: "saved" });
    } catch (error) {
      setState({ status: "error", message: error.message || "Could not update profile." });
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Workspace Onboarding"
        title="Configure your V-SURAKSHA profile"
        description="Set your display identity, regional language preference, and choose your starting cybersecurity workflow."
        action={<Link className="vs-button vs-button-secondary" href="/account">Account overview</Link>}
      />

      <div className="vs-grid-2">
        <section className="vs-card vs-card-padding">
          <h2 style={{ fontSize: "1.15rem", fontWeight: 700, marginBottom: 12 }}>1. Identity & Language</h2>
          {!token && (
            <p className="vs-pill" style={{ marginBottom: 12 }}>
              Sign in via <Link href="/sign-in">/sign-in</Link> or the Session Bar to persist your profile to PostgreSQL.
            </p>
          )}
          <form className="vs-form" onSubmit={saveProfile} noValidate>
            <div className="vs-field">
              <label htmlFor="onboard_name">Display name</label>
              <input
                id="onboard_name"
                type="text"
                minLength={2}
                maxLength={80}
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Your public contributor name"
                required
              />
            </div>
            <div className="vs-field">
              <label htmlFor="onboard_locale">Preferred locale</label>
              <select
                id="onboard_locale"
                value={preferredLocale}
                onChange={(e) => setPreferredLocale(e.target.value)}
              >
                {LOCALES.map((loc) => (
                  <option key={loc.code} value={loc.code}>
                    {loc.label} ({loc.code})
                  </option>
                ))}
              </select>
            </div>
            <div className="vs-field">
              <label htmlFor="onboard_track">Primary focus</label>
              <select
                id="onboard_track"
                value={roleTrack}
                onChange={(e) => setRoleTrack(e.target.value)}
              >
                <option value="citizen">Citizen / Scam Reporter & Awareness Learner</option>
                <option value="researcher">Security Researcher / Intelligence Analyst</option>
                <option value="organization">Bank / Fintech / Enterprise Security Responder</option>
              </select>
            </div>

            {state.status === "error" && <p role="alert" className="vs-field-error">{state.message}</p>}
            {state.status === "saved" && (
              <p role="status" className="vs-pill vs-pill-verified">Profile saved to V-SURAKSHA database.</p>
            )}

            <button className="vs-button vs-button-primary" type="submit" disabled={state.status === "saving"}>
              {state.status === "saving" ? "Saving…" : "Save onboarding settings"}
            </button>
          </form>
        </section>

        <aside className="vs-card vs-card-padding space-y-4">
          <span className="vs-pill vs-pill-network">2. Recommended Next Steps</span>
          <h2 style={{ fontSize: "1.15rem", fontWeight: 700 }}>Start in your selected track</h2>
          <div className="vs-list">
            <Link className="vs-list-row" href="/reports/new">
              <div>
                <strong>Report a scam or suspicious incident</strong>
                <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Submit private evidence for human verification & AI triage.</p>
              </div>
              <span className="vs-pill">Network</span>
            </Link>
            <Link className="vs-list-row" href="/exchange">
              <div>
                <strong>Explore Scam Solution Exchange</strong>
                <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Browse official organization guidance and community workarounds.</p>
              </div>
              <span className="vs-pill vs-pill-verified">Exchange</span>
            </Link>
            <Link className="vs-list-row" href="/awareness">
              <div>
                <strong>Complete a 5-question scam defense quiz</strong>
                <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Score 4/5 (80%) to earn Knowledge Tokens and streaks.</p>
              </div>
              <span className="vs-pill vs-pill-ai">Awareness</span>
            </Link>
            <Link className="vs-list-row" href="/enterprise">
              <div>
                <strong>Request organization or fintech workspace</strong>
                <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Coordinate incident investigations and verified official responses.</p>
              </div>
              <span className="vs-pill">Enterprise</span>
            </Link>
          </div>
        </aside>
      </div>
    </div>
  );
}
