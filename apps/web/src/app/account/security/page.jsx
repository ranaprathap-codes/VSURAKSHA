"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AccountSecurityPage() {
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/me", { authenticated: true });
      setState({ status: "success", actor: res.data });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Account Security"
        title="Session, RBAC roles & permissions"
        description="Authoritative roles and organization memberships loaded from PostgreSQL for your active bearer token."
        action={<Link className="vs-button vs-button-secondary" href="/account/profile">Profile settings</Link>}
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Inspecting session" />}
        {state.status === "error" && <ErrorState title="Not signed in" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          <div style={{ display: "grid", gap: 12 }}>
            <p><strong>User ID:</strong> {state.actor.id}</p>
            <p><strong>Account Status:</strong> {state.actor.account_status}</p>
            <p><strong>Global Roles:</strong> {(state.actor.roles || []).join(", ") || "registered_user"}</p>
            <p><strong>Active Permissions ({state.actor.permissions?.length || 0}):</strong> {(state.actor.permissions || []).join(", ") || "None"}</p>
          </div>
        )}
      </section>
    </div>
  );
}
