"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function AdminUsersPage() {
  const [state, setState] = useState({ status: "loading" });
  const [notice, setNotice] = useState("");
  const [roleDrafts, setRoleDrafts] = useState({});

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [usersRes, orgsRes] = await Promise.all([
        apiRequest("/api/v1/admin/users", { authenticated: true }),
        apiRequest("/api/v1/admin/organizations", { authenticated: true }),
      ]);
      setState({ status: "success", users: usersRes.data || [], orgs: orgsRes.data || [] });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const grantRole = async (userId) => {
    const roleKey = (roleDrafts[userId] || "").trim();
    if (!roleKey) return;
    setNotice("");
    try {
      await apiRequest(`/api/v1/admin/users/${userId}/roles`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ role_key: roleKey }),
      });
      setNotice(`Granted ${roleKey}.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  const verifyOrg = async (orgId, verificationStatus) => {
    setNotice("");
    try {
      await apiRequest(`/api/v1/admin/organizations/${orgId}/verify`, {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify({ verification_status: verificationStatus }),
      });
      setNotice(`Updated organization verification to ${verificationStatus}.`);
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Administration"
        title="Users, RBAC & organization verification"
        description="Manage global platform roles and verify enterprise organizations for Solution Exchange attribution."
        action={<Link className="vs-button vs-button-secondary" href="/admin/system">System overview</Link>}
      />
      {notice && <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}><p>{notice}</p></section>}
      {state.status === "loading" && <section className="vs-card vs-card-padding"><LoadingState label="Loading governance data" /></section>}
      {state.status === "error" && <section className="vs-card vs-card-padding"><ErrorState title="Admin access required" description={state.error.message} onRetry={load} /></section>}
      {state.status === "success" && (
        <div className="vs-grid-2">
          <section className="vs-card vs-card-padding">
            <div className="vs-card-header"><h2>Users & RBAC</h2><span className="vs-pill">{state.users.length}</span></div>
            <div className="vs-list">
              {state.users.map((u) => (
                <div className="vs-list-row" key={u.id}>
                  <div>
                    <strong>{u.display_name || u.username || u.id.slice(0, 8)}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      Roles: {u.roles.length ? u.roles.join(", ") : "registered_user"}
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <select
                      value={roleDrafts[u.id] || ""}
                      onChange={(e) => setRoleDrafts((p) => ({ ...p, [u.id]: e.target.value }))}
                    >
                      <option value="">Grant role…</option>
                      <option value="moderator">moderator</option>
                      <option value="security_analyst">security_analyst</option>
                      <option value="verified_researcher">verified_researcher</option>
                      <option value="platform_admin">platform_admin</option>
                    </select>
                    <button className="vs-button vs-button-secondary" type="button" onClick={() => grantRole(u.id)}>
                      Grant
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="vs-card vs-card-padding">
            <div className="vs-card-header"><h2>Organizations</h2><span className="vs-pill">{state.orgs.length}</span></div>
            <div className="vs-list">
              {state.orgs.map((o) => (
                <div className="vs-list-row" key={o.id}>
                  <div>
                    <strong>{o.display_name}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                      Status: {o.verification_status} · Members: {o.member_count}
                    </p>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button className="vs-button vs-button-primary" type="button" onClick={() => verifyOrg(o.id, "verified")}>
                      Verify
                    </button>
                    <button className="vs-button vs-button-secondary" type="button" onClick={() => verifyOrg(o.id, "rejected")}>
                      Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
