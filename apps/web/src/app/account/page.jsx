"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportAccessError from "@/components/ReportAccessError";
import { LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";
import { getSupabaseClient } from "@/lib/supabase";

export default function AccountPage() {
  const [state, setState] = useState({ status: "loading" });
  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const result = await apiRequest("/api/v1/me", { authenticated: true });
      if (!result?.data || typeof result.data.email !== "string" || !Array.isArray(result.data.permissions)) {
        throw new Error("The account profile response did not match its contract.");
      }
      setState({ status: "success", profile: result.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const signOut = async () => {
    try {
      const { error } = await getSupabaseClient().auth.signOut();
      if (error) throw error;
      window.location.assign("/");
    } catch (error) {
      setState({ status: "error", error });
    }
  };

  const profile = state.profile;
  return (
    <div className="vs-page">
      <PageHeader eyebrow="Account" title="Account overview" description="Profile status and permissions are loaded from the authenticated backend identity." action={<button className="vs-button vs-button-secondary" onClick={signOut} type="button">Sign out</button>} />
      <section className="vs-card vs-card-padding" aria-live="polite">
        {state.status === "loading" && <LoadingState label="Loading account" />}
        {state.status === "error" && <ReportAccessError error={state.error} onRetry={load} />}
        {state.status === "success" && profile && (
          <>
            <div className="vs-card-header"><h2>{profile.display_name || profile.email}</h2><span className="vs-pill">{profile.account_status}</span></div>
            <dl className="vs-report-fields">
              <div><dt>Email</dt><dd>{profile.email}</dd></div>
              <div><dt>Email verified</dt><dd>{profile.email_verified ? "Yes" : "No"}</dd></div>
              <div><dt>Preferred locale</dt><dd>{profile.preferred_locale || "Not set"}</dd></div>
            </dl>
            <h3>Effective permissions</h3>
            {profile.permissions?.length
              ? <div className="vs-permissions">{profile.permissions.map((permission) => <span className="vs-pill" key={permission}>{permission}</span>)}</div>
              : <p>No effective permissions were returned.</p>}
            <div className="vs-account-links">
              <Link className="vs-button vs-button-secondary" href="/account/profile">Edit profile</Link>
              <Link className="vs-button vs-button-secondary" href="/enterprise">Organizations</Link>
              <Link className="vs-button vs-button-secondary" href="/my/reports">My reports</Link>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
