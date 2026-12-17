"use client";

import Link from "next/link";
import PageHeader from "@/components/PageHeader";
import { useSession } from "@/providers/SessionProvider";

export default function ForbiddenPage() {
  const { actor } = useSession();

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="403 · Access Restricted"
        title="Permission required to view this resource"
        description="V-SURAKSHA enforces least-privilege server-side RBAC, PostgreSQL Row Level Security, and tenant isolation."
        action={<Link className="vs-button vs-button-primary" href="/">Return home</Link>}
      />

      <section className="vs-card vs-card-padding space-y-4">
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          <span className="vs-pill vs-pill-danger">HTTP 403 · Forbidden</span>
          {actor ? (
            <span className="vs-pill">Signed in as {actor.email}</span>
          ) : (
            <span className="vs-pill">Not authenticated</span>
          )}
        </div>

        <p style={{ color: "var(--vs-text-secondary)", maxWidth: "68ch" }}>
          Your current account does not hold the required role permission (`moderator`, `security_analyst`,
          `enterprise_responder`, `assessor`, or `platform_admin`) or tenant membership for this operation.
          Protected victim evidence and moderation queues remain concealed when unauthorized.
        </p>

        {actor?.permissions?.length > 0 && (
          <div>
            <h2 style={{ fontSize: "0.95rem", fontWeight: 700, marginBottom: 8 }}>Your active permissions</h2>
            <div className="vs-permissions">
              {actor.permissions.map((perm) => (
                <span className="vs-pill" key={perm}>{perm}</span>
              ))}
            </div>
          </div>
        )}

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link className="vs-button vs-button-primary" href="/account">View my account & roles</Link>
          <Link className="vs-button vs-button-secondary" href="/sign-in">Switch account</Link>
          <Link className="vs-button vs-button-secondary" href="/exchange">Browse public Solution Exchange</Link>
        </div>
      </section>
    </div>
  );
}
