"use client";

import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import ReportAccessError from "@/components/ReportAccessError";
import { EmptyState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

const PAGE_SIZE = 50;

export default function Organizations() {
  const [state, setState] = useState({ status: "loading", organizations: [], meta: null });
  const load = useCallback(async (offset = 0, append = false) => {
    setState((current) => ({ ...current, status: append ? "loading-more" : "loading" }));
    try {
      const result = await apiRequest(`/api/v1/me/organizations?limit=${PAGE_SIZE}&offset=${offset}`, { authenticated: true });
      if (!Array.isArray(result?.data) || !result?.meta ||
          typeof result.meta.has_more !== "boolean" ||
          typeof result.meta.total !== "number" ||
          typeof result.meta.offset !== "number") {
        throw new Error("The organization membership response did not match its contract.");
      }
      setState((current) => ({
        status: "success",
        organizations: append ? [...current.organizations, ...result.data] : result.data,
        meta: result.meta,
      }));
    } catch (error) {
      setState((current) => ({ ...current, status: "error", error }));
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  return (
    <div className="vs-page">
      <PageHeader eyebrow="Enterprise" title="Your organizations" description="Active memberships in verified organizations, resolved from your authenticated account. Organization IDs are displayed as returned and are never sent as client-selected tenant context." />
      <section className="vs-card vs-card-padding" aria-live="polite">
        <div className="vs-card-header"><h2>Organization memberships</h2>{state.meta && <span className="vs-pill">{state.meta.total} total</span>}</div>
        {state.status === "loading" && <LoadingState label="Loading organization memberships" />}
        {state.status === "error" && <ReportAccessError error={state.error} onRetry={() => load()} />}
        {state.status === "success" && (state.organizations.length
          ? <div className="vs-table-wrap"><table className="vs-table"><thead><tr><th>Organization</th><th>Status</th><th>Your membership</th><th>Joined</th></tr></thead><tbody>
            {state.organizations.map((organization) => <tr key={organization.organization_id}>
              <td><strong>{organization.display_name}</strong></td>
              <td><span className="vs-pill">{organization.organization_status}</span></td>
              <td>{organization.membership_role}</td>
              <td>{new Date(organization.joined_at).toLocaleDateString()}</td>
            </tr>)}
          </tbody></table></div>
          : <EmptyState title="No organization memberships" description="Only active memberships in verified organizations are returned." />)}
        {state.status === "success" && state.meta?.has_more && (
          <button className="vs-button vs-button-secondary" type="button" onClick={() => load(state.organizations.length, true)}>Load more</button>
        )}
        {state.status === "loading-more" && <LoadingState label="Loading more organizations" />}
      </section>
    </div>
  );
}
