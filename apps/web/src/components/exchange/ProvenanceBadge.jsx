export function ProvenanceBadge({ sourceType, organizationName }) {
  if (sourceType === "organization_verified") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-teal-200 bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-800">
        <span aria-hidden="true">✓</span>
        <span>
          Organization-Verified Solution
          {organizationName ? ` · ${organizationName}` : ""}
        </span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-800">
      <span aria-hidden="true">👥</span>
      <span>Community Suggestion</span>
    </span>
  );
}

export function DemoBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-bold tracking-wide text-amber-900">
      DEMO DATA
    </span>
  );
}

export function SensitiveClaimBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-800">
      <span aria-hidden="true">⚑</span>
      <span>Sensitive Claim · Human Review Required</span>
    </span>
  );
}

const STAGE_LABELS = {
  reported: "Reported",
  investigating: "Investigating",
  organization_responded: "Organization Responded",
  solution_submitted: "Solution Submitted",
  verified: "Verified",
  published: "Published",
  resolved: "Resolved",
};

export function StagePill({ stage }) {
  const label = STAGE_LABELS[stage] || stage;
  const styles =
    stage === "resolved"
      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
      : stage === "published" || stage === "verified"
        ? "border-teal-200 bg-teal-50 text-teal-800"
        : stage === "investigating" || stage === "organization_responded" || stage === "solution_submitted"
          ? "border-amber-200 bg-amber-50 text-amber-900"
          : "border-slate-200 bg-slate-100 text-slate-700";

  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles}`}>
      {label}
    </span>
  );
}
