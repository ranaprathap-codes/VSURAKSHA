"use client";

import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportAccessError from "@/components/ReportAccessError";
import { LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function ProfilePage() {
  const [state, setState] = useState({ status: "loading" });
  const [displayName, setDisplayName] = useState("");
  const [locale, setLocale] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const result = await apiRequest("/api/v1/me", { authenticated: true });
      if (!result?.data || typeof result.data.email !== "string") {
        throw new Error("The account profile response did not match its contract.");
      }
      setState({ status: "success", profile: result.data });
      setDisplayName(result.data.display_name || "");
      setLocale(result.data.preferred_locale || "");
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const save = async (event) => {
    event.preventDefault();
    const body = {};
    if (displayName.trim() !== (state.profile.display_name || "")) {
      if (displayName.trim().length < 2 || displayName.trim().length > 80) {
        setMessage("Display name must be 2–80 characters.");
        return;
      }
      body.display_name = displayName.trim();
    }
    if (locale !== (state.profile.preferred_locale || "")) {
      if (locale && !/^[a-z]{2}(?:-[A-Z]{2})?$/.test(locale)) {
        setMessage("Locale must use xx or xx-YY format.");
        return;
      }
      if (!locale) {
        setMessage("The profile API does not support clearing a preferred locale.");
        return;
      }
      body.preferred_locale = locale;
    }
    if (!Object.keys(body).length) {
      setMessage("No profile changes to save.");
      return;
    }
    setSaving(true);
    setMessage("");
    try {
      const result = await apiRequest("/api/v1/me", {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify(body),
      });
      if (!result?.data || typeof result.data.email !== "string") {
        throw new Error("The account profile response did not match its contract.");
      }
      setState({ status: "success", profile: result.data });
      setDisplayName(result.data.display_name || "");
      setLocale(result.data.preferred_locale || "");
      setMessage("Profile updated.");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader eyebrow="Account" title="Profile settings" description="Only display name and preferred locale are editable through the current profile API." />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading profile" />}
        {state.status === "error" && <ReportAccessError error={state.error} onRetry={load} />}
        {state.status === "success" && (
          <form className="vs-form vs-profile-form" onSubmit={save}>
            <div className="vs-field">
              <label htmlFor="display_name">Display name</label>
              <input id="display_name" minLength={2} maxLength={80} value={displayName} onChange={(event) => setDisplayName(event.target.value)} />
            </div>
            <div className="vs-field">
              <label htmlFor="preferred_locale">Preferred locale</label>
              <input id="preferred_locale" placeholder="en or en-US" value={locale} onChange={(event) => setLocale(event.target.value)} />
              <span>Format: xx or xx-YY</span>
            </div>
            {message && <p role="status">{message}</p>}
            <button className="vs-button vs-button-primary" type="submit" disabled={saving}>{saving ? "Saving…" : "Save profile"}</button>
          </form>
        )}
      </section>
    </div>
  );
}
