"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

const TABS = [
  { key: "overview", label: "Overview", href: "/enterprise/overview" },
  { key: "incidents", label: "Internal Incidents", href: "/enterprise/incidents" },
  { key: "simulations", label: "Simulations", href: "/enterprise/simulations" },
  { key: "assessments", label: "Assessments", href: "/enterprise/assessments" },
  { key: "team", label: "Team & Invites", href: "/enterprise/team" },
  { key: "threat-analytics", label: "Threat Analytics", href: "/enterprise/threat-analytics" },
  { key: "settings", label: "Settings", href: "/enterprise/settings" },
];

export default function EnterpriseWorkspace({ activeTab = "overview" }) {
  const [orgs, setOrgs] = useState([]);
  const [selectedOrgId, setSelectedOrgId] = useState("");
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const [incidents, setIncidents] = useState([]);
  const [membersData, setMembersData] = useState({ members: [], pending_invites: [] });
  const [analytics, setAnalytics] = useState(null);
  const [settingsList, setSettingsList] = useState([]);
  const [assessments, setAssessments] = useState([]);

  const [orgForm, setOrgForm] = useState({
    legal_name: "",
    display_name: "",
    country_code: "IN",
    website: "https://example.org",
  });
  const [inviteAcceptToken, setInviteAcceptToken] = useState("");
  const [incForm, setIncForm] = useState({
    title: "",
    description: "",
    incident_category: "phishing",
    severity: "high",
  });
  const [inviteForm, setInviteForm] = useState({
    invited_email: "",
    membership_role: "analyst",
  });
  const [settingForm, setSettingForm] = useState({
    setting_key: "alert_routing",
    setting_value: '{"escalation_hours": 4}',
  });

  const loadOrgDetails = useCallback(async (orgId) => {
    if (!orgId) return;
    const [incRes, memRes, anaRes, setRes, assRes] = await Promise.all([
      apiRequest(`/api/v1/enterprise/organizations/${orgId}/incidents`, { authenticated: true }).catch(() => ({ data: [] })),
      apiRequest(`/api/v1/enterprise/organizations/${orgId}/members`, { authenticated: true }).catch(() => ({
        data: { members: [], pending_invites: [] },
      })),
      apiRequest(`/api/v1/enterprise/organizations/${orgId}/analytics`, { authenticated: true }).catch(() => ({ data: null })),
      apiRequest(`/api/v1/enterprise/organizations/${orgId}/settings`, { authenticated: true }).catch(() => ({ data: [] })),
      apiRequest(`/api/v1/assurance/assessments?organization_id=${orgId}`, { authenticated: true }).catch(() => ({ data: [] })),
    ]);
    setIncidents(incRes.data || []);
    setMembersData(memRes.data || { members: [], pending_invites: [] });
    setAnalytics(anaRes.data || null);
    setSettingsList(setRes.data || []);
    setAssessments(assRes.data || []);
  }, []);

  const selectedOrgRef = useRef("");

  const load = useCallback(async () => {
    setStatus("loading");
    setError(null);
    try {
      const orgRes = await apiRequest("/api/v1/enterprise/organizations", { authenticated: true });
      const list = orgRes.data || [];
      setOrgs(list);
      const current = selectedOrgRef.current;
      const nextId = list.some((o) => o.id === current) ? current : list[0]?.id || "";
      selectedOrgRef.current = nextId;
      setSelectedOrgId(nextId);
      if (nextId) {
        await loadOrgDetails(nextId);
      }
      setStatus("success");
    } catch (err) {
      setError(err);
      setStatus("error");
    }
  }, [loadOrgDetails]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSelectOrg = async (orgId) => {
    selectedOrgRef.current = orgId;
    setSelectedOrgId(orgId);
    if (orgId) {
      await loadOrgDetails(orgId);
    }
  };

  const createOrg = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest("/api/v1/enterprise/organizations", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(orgForm),
      });
      setNotice(`Organization '${res.data.display_name}' registered (status: ${res.data.organization_status}).`);
      setOrgForm({ legal_name: "", display_name: "", country_code: "IN", website: "https://example.org" });
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  const acceptInvite = async (e) => {
    e.preventDefault();
    setNotice("");
    try {
      const res = await apiRequest("/api/v1/enterprise/invites/accept", {
        method: "POST",
        authenticated: true,
        body: JSON.stringify({ invite_token: inviteAcceptToken }),
      });
      setNotice(`Joined organization as ${res.data.membership_role}.`);
      setInviteAcceptToken("");
      await load();
    } catch (err) {
      setNotice(err.message);
    }
  };

  const createIncident = async (e) => {
    e.preventDefault();
    if (!selectedOrgId) return;
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/enterprise/organizations/${selectedOrgId}/incidents`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(incForm),
      });
      setNotice(`Recorded private incident ${res.data.title}.`);
      setIncForm({ title: "", description: "", incident_category: "phishing", severity: "high" });
      await loadOrgDetails(selectedOrgId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  const updateIncidentStatus = async (incidentId, nextStatus) => {
    if (!selectedOrgId) return;
    setNotice("");
    try {
      await apiRequest(`/api/v1/enterprise/organizations/${selectedOrgId}/incidents/${incidentId}`, {
        method: "PATCH",
        authenticated: true,
        body: JSON.stringify({ status: nextStatus }),
      });
      setNotice(`Incident status updated to ${nextStatus}.`);
      await loadOrgDetails(selectedOrgId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  const sendInvite = async (e) => {
    e.preventDefault();
    if (!selectedOrgId) return;
    setNotice("");
    try {
      const res = await apiRequest(`/api/v1/enterprise/organizations/${selectedOrgId}/invites`, {
        method: "POST",
        authenticated: true,
        body: JSON.stringify(inviteForm),
      });
      setNotice(`Invite created for ${res.data.invited_email}. Share token securely: ${res.data.invite_token}`);
      setInviteForm({ invited_email: "", membership_role: "analyst" });
      await loadOrgDetails(selectedOrgId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  const saveSetting = async (e) => {
    e.preventDefault();
    if (!selectedOrgId) return;
    setNotice("");
    try {
      let parsed = settingForm.setting_value;
      try {
        parsed = JSON.parse(settingForm.setting_value);
      } catch {
        parsed = { raw: settingForm.setting_value };
      }
      await apiRequest(
        `/api/v1/enterprise/organizations/${selectedOrgId}/settings/${encodeURIComponent(settingForm.setting_key)}`,
        {
          method: "PUT",
          authenticated: true,
          body: JSON.stringify({ setting_value: parsed }),
        },
      );
      setNotice(`Saved setting '${settingForm.setting_key}'.`);
      await loadOrgDetails(selectedOrgId);
    } catch (err) {
      setNotice(err.message);
    }
  };

  const activeOrg = orgs.find((o) => o.id === selectedOrgId) || null;

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Enterprise Workspace"
        title={activeOrg ? `${activeOrg.display_name} (${activeOrg.organization_status})` : "Organizations & Tenant Security"}
        description="Manage organizations, team invitations, strictly tenant-isolated internal incidents, defensive telemetry, and settings."
        action={
          <Link className="vs-button vs-button-secondary" href="/enterprise">
            Full Enterprise View
          </Link>
        }
      />

      <nav aria-label="Enterprise sections" className="vs-dashboard-nav" style={{ marginBottom: 16 }}>
        {TABS.map((t) => (
          <Link
            key={t.key}
            href={t.href}
            className={activeTab === t.key ? "vs-pill" : undefined}
          >
            {t.label}
          </Link>
        ))}
      </nav>

      {notice && (
        <section className="vs-card vs-card-padding" style={{ marginBottom: 16 }}>
          <p role="status">{notice}</p>
        </section>
      )}

      {status === "loading" && (
        <section className="vs-card vs-card-padding"><LoadingState label="Loading enterprise workspace" /></section>
      )}
      {status === "error" && (
        <section className="vs-card vs-card-padding">
          <ErrorState title="Sign in to access Enterprise workspace" description={error.message} onRetry={load} />
        </section>
      )}

      {status === "success" && (
        <div style={{ display: "grid", gap: 16 }}>
          <section className="vs-card vs-card-padding">
            <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap", justifyContent: "space-between" }}>
              <div>
                <label htmlFor="ent-org-select" style={{ fontWeight: 600, marginRight: 8 }}>
                  Active organization:
                </label>
                <select
                  id="ent-org-select"
                  value={selectedOrgId}
                  onChange={(e) => handleSelectOrg(e.target.value)}
                >
                  <option value="">None yet</option>
                  {orgs.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.display_name} ({o.organization_status} · {o.membership_role || "member"})
                    </option>
                  ))}
                </select>
              </div>
              <form onSubmit={acceptInvite} style={{ display: "flex", gap: 8 }}>
                <input
                  placeholder="Paste org invite token…"
                  value={inviteAcceptToken}
                  onChange={(e) => setInviteAcceptToken(e.target.value)}
                  minLength={16}
                  required
                />
                <button className="vs-button vs-button-secondary" type="submit">Join via token</button>
              </form>
            </div>
          </section>

          {(activeTab === "overview" || !activeOrg) && (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <h2>Register new organization</h2>
                <form className="vs-form" onSubmit={createOrg} style={{ marginTop: 10 }}>
                  <div className="vs-field">
                    <label htmlFor="ent-legal">Legal name</label>
                    <input
                      id="ent-legal"
                      minLength={2}
                      value={orgForm.legal_name}
                      onChange={(e) => setOrgForm((p) => ({ ...p, legal_name: e.target.value }))}
                      required
                    />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="ent-disp">Display name</label>
                    <input
                      id="ent-disp"
                      minLength={2}
                      value={orgForm.display_name}
                      onChange={(e) => setOrgForm((p) => ({ ...p, display_name: e.target.value }))}
                      required
                    />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="ent-country">Country code (ISO-2)</label>
                    <input
                      id="ent-country"
                      maxLength={2}
                      minLength={2}
                      value={orgForm.country_code}
                      onChange={(e) => setOrgForm((p) => ({ ...p, country_code: e.target.value.toUpperCase() }))}
                      required
                    />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="ent-web">Website</label>
                    <input
                      id="ent-web"
                      type="url"
                      value={orgForm.website}
                      onChange={(e) => setOrgForm((p) => ({ ...p, website: e.target.value }))}
                      required
                    />
                  </div>
                  <button className="vs-button vs-button-primary" type="submit">Register organization</button>
                </form>
              </section>

              <section className="vs-card vs-card-padding">
                <h2>Your organizations ({orgs.length})</h2>
                <div className="vs-list" style={{ marginTop: 10 }}>
                  {orgs.map((o) => (
                    <div className="vs-list-row" key={o.id}>
                      <div>
                        <strong>{o.display_name}</strong>
                        <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>
                          {o.legal_name} · Verification: {o.verification_status}
                        </p>
                      </div>
                      <span className="vs-pill">{o.membership_role || o.organization_status}</span>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}

          {activeOrg && activeTab === "incidents" && (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <h2>Log private internal incident</h2>
                <form className="vs-form" onSubmit={createIncident} style={{ marginTop: 10 }}>
                  <div className="vs-field">
                    <label htmlFor="inc-title">Title</label>
                    <input
                      id="inc-title"
                      minLength={5}
                      value={incForm.title}
                      onChange={(e) => setIncForm((p) => ({ ...p, title: e.target.value }))}
                      required
                    />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="inc-cat">Category</label>
                    <select
                      id="inc-cat"
                      value={incForm.incident_category}
                      onChange={(e) => setIncForm((p) => ({ ...p, incident_category: e.target.value }))}
                    >
                      <option value="phishing">Phishing</option>
                      <option value="impersonation">Impersonation</option>
                      <option value="account_takeover">Account Takeover</option>
                      <option value="payment_fraud">Payment Fraud</option>
                      <option value="data_exposure">Data Exposure</option>
                      <option value="malware">Malware</option>
                      <option value="social_engineering">Social Engineering</option>
                      <option value="other">Other</option>
                    </select>
                  </div>
                  <div className="vs-field">
                    <label htmlFor="inc-sev">Severity</label>
                    <select
                      id="inc-sev"
                      value={incForm.severity}
                      onChange={(e) => setIncForm((p) => ({ ...p, severity: e.target.value }))}
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="critical">Critical</option>
                    </select>
                  </div>
                  <div className="vs-field">
                    <label htmlFor="inc-desc">Description (strictly private to org)</label>
                    <textarea
                      id="inc-desc"
                      minLength={5}
                      value={incForm.description}
                      onChange={(e) => setIncForm((p) => ({ ...p, description: e.target.value }))}
                      required
                    />
                  </div>
                  <button className="vs-button vs-button-primary" type="submit">Create incident</button>
                </form>
              </section>

              <section className="vs-card vs-card-padding">
                <h2>Private incidents ({incidents.length})</h2>
                <div className="vs-list" style={{ marginTop: 10 }}>
                  {incidents.map((inc) => (
                    <div className="vs-list-row" key={inc.id}>
                      <div>
                        <strong>{inc.title}</strong>
                        <p>{inc.description}</p>
                        <span className="vs-pill">{inc.incident_category} · {inc.severity} · {inc.status}</span>
                      </div>
                      <select
                        value={inc.status}
                        onChange={(e) => updateIncidentStatus(inc.id, e.target.value)}
                      >
                        <option value="open">open</option>
                        <option value="investigating">investigating</option>
                        <option value="contained">contained</option>
                        <option value="resolved">resolved</option>
                        <option value="closed">closed</option>
                      </select>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}

          {activeOrg && activeTab === "team" && (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <h2>Invite member</h2>
                <form className="vs-form" onSubmit={sendInvite} style={{ marginTop: 10 }}>
                  <div className="vs-field">
                    <label htmlFor="inv-email">Email</label>
                    <input
                      id="inv-email"
                      type="email"
                      value={inviteForm.invited_email}
                      onChange={(e) => setInviteForm((p) => ({ ...p, invited_email: e.target.value }))}
                      required
                    />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="inv-role">Role</label>
                    <select
                      id="inv-role"
                      value={inviteForm.membership_role}
                      onChange={(e) => setInviteForm((p) => ({ ...p, membership_role: e.target.value }))}
                    >
                      <option value="admin">admin</option>
                      <option value="analyst">analyst</option>
                      <option value="viewer">viewer</option>
                      <option value="assessment_contact">assessment_contact</option>
                    </select>
                  </div>
                  <button className="vs-button vs-button-primary" type="submit">Generate invite token</button>
                </form>
              </section>

              <section className="vs-card vs-card-padding">
                <h2>Members ({membersData.members?.length || 0})</h2>
                <div className="vs-list" style={{ marginTop: 10 }}>
                  {(membersData.members || []).map((m) => (
                    <div className="vs-list-row" key={m.user_id}>
                      <div>
                        <strong>{m.display_name}</strong>
                        <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Status: {m.membership_status}</p>
                      </div>
                      <span className="vs-pill">{m.membership_role}</span>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}

          {activeOrg && activeTab === "threat-analytics" && (
            <section className="vs-card vs-card-padding">
              <h2>Tenant Analytics — {activeOrg.display_name}</h2>
              {analytics ? (
                <div className="vs-grid-3" style={{ marginTop: 12 }}>
                  <div>
                    <strong>{JSON.stringify(analytics.incidents_by_status || {})}</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Incidents by status</p>
                  </div>
                  <div>
                    <strong>{analytics.exchange?.assigned_cases || 0} cases · {analytics.exchange?.published_solutions || 0} published solutions</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Solution Exchange attribution</p>
                  </div>
                  <div>
                    <strong>{analytics.assurance?.total_assessments || 0} assessments · {analytics.assurance?.active_certifications || 0} active certs</strong>
                    <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Assurance &amp; Simulations ({analytics.simulations?.total_runs || 0} runs)</p>
                  </div>
                </div>
              ) : (
                <p>No analytics recorded yet.</p>
              )}
            </section>
          )}

          {activeOrg && activeTab === "assessments" && (
            <section className="vs-card vs-card-padding">
              <div className="vs-card-header">
                <h2>Organization V-SEC assessments ({assessments.length})</h2>
                <Link className="vs-button vs-button-primary" href="/assurance">Request or manage assessments</Link>
              </div>
              <div className="vs-list">
                {assessments.map((a) => (
                  <div className="vs-list-row" key={a.id}>
                    <div>
                      <strong>{a.product_name} ({a.product_version})</strong>
                      <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Status: {a.status}</p>
                    </div>
                    <Link className="vs-button vs-button-secondary" href={`/assurance/reviewer/${a.id}`}>
                      Open assessment
                    </Link>
                  </div>
                ))}
              </div>
            </section>
          )}

          {activeOrg && activeTab === "simulations" && (
            <section className="vs-card vs-card-padding">
              <div className="vs-card-header">
                <h2>Enterprise defensive simulations</h2>
                <Link className="vs-button vs-button-primary" href="/security-lab">Open Security Lab</Link>
              </div>
              <p style={{ color: "var(--vs-text-secondary)" }}>
                Launch tenant-scoped defensive simulations from the Security Lab or check simulation analytics ({analytics?.simulations?.completed_runs || 0} completed / {analytics?.simulations?.total_runs || 0} total runs).
              </p>
            </section>
          )}

          {activeOrg && activeTab === "settings" && (
            <div className="vs-grid-2">
              <section className="vs-card vs-card-padding">
                <h2>Update tenant setting</h2>
                <form className="vs-form" onSubmit={saveSetting} style={{ marginTop: 10 }}>
                  <div className="vs-field">
                    <label htmlFor="set-key">Setting key (lowercase + underscores/dots)</label>
                    <input
                      id="set-key"
                      pattern="^[a-z_.]{2,80}$"
                      value={settingForm.setting_key}
                      onChange={(e) => setSettingForm((p) => ({ ...p, setting_key: e.target.value }))}
                      required
                    />
                  </div>
                  <div className="vs-field">
                    <label htmlFor="set-val">JSON value</label>
                    <textarea
                      id="set-val"
                      value={settingForm.setting_value}
                      onChange={(e) => setSettingForm((p) => ({ ...p, setting_value: e.target.value }))}
                      required
                    />
                  </div>
                  <button className="vs-button vs-button-primary" type="submit">Save setting</button>
                </form>
              </section>

              <section className="vs-card vs-card-padding">
                <h2>Saved settings ({settingsList.length})</h2>
                <div className="vs-list" style={{ marginTop: 10 }}>
                  {settingsList.map((s) => (
                    <div className="vs-list-row" key={s.setting_key}>
                      <div>
                        <strong>{s.setting_key}</strong>
                        <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>{JSON.stringify(s.setting_value)}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
