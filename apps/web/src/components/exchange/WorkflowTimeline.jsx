const STAGES = [
  { key: "reported", label: "Reported" },
  { key: "investigating", label: "Investigating" },
  { key: "organization_responded", label: "Org Responded" },
  { key: "solution_submitted", label: "Solution Submitted" },
  { key: "verified", label: "Verified" },
  { key: "published", label: "Published" },
  { key: "resolved", label: "Resolved" },
];

export function WorkflowTimeline({ currentStage, milestones = {}, timeline = [] }) {
  const currentIdx = Math.max(
    0,
    STAGES.findIndex((s) => s.key === currentStage)
  );

  return (
    <div className="space-y-4">
      <ol aria-label="Case lifecycle stages" className="grid gap-2 sm:grid-cols-7">
        {STAGES.map((stage, idx) => {
          const done = idx < currentIdx || currentStage === "resolved";
          const active = idx === currentIdx && currentStage !== "resolved";
          const tsKey = `${stage.key}_at`;
          const ts = milestones?.[tsKey];
          return (
            <li
              key={stage.key}
              className={`rounded-xl border p-2.5 text-xs ${
                done
                  ? "border-teal-200 bg-teal-50/70 text-teal-900"
                  : active
                    ? "border-blue-300 bg-blue-50 text-blue-900 ring-1 ring-blue-200"
                    : "border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] text-[var(--vs-text-secondary)]"
              }`}
            >
              <div className="flex items-center justify-between font-semibold">
                <span>{idx + 1}. {stage.label}</span>
                <span aria-hidden="true">{done ? "✓" : active ? "●" : "○"}</span>
              </div>
              {ts ? (
                <div className="mt-1 text-[11px] opacity-80">
                  {new Date(ts).toLocaleDateString()}
                </div>
              ) : null}
            </li>
          );
        })}
      </ol>

      {timeline.length > 0 ? (
        <div className="rounded-xl border border-[var(--vs-border)] bg-[var(--vs-bg-surface)] p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-[var(--vs-text-secondary)]">
            Traceability Audit Log
          </h4>
          <ul className="mt-3 space-y-2.5">
            {timeline.map((ev) => (
              <li key={ev.id} className="flex flex-col gap-0.5 border-l-2 border-cyan-500 pl-3 text-sm">
                <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--vs-text-secondary)]">
                  <span className="font-semibold text-[var(--vs-text-primary)]">{ev.to_stage}</span>
                  {ev.organization_name ? <span>· {ev.organization_name}</span> : null}
                  <span>· {new Date(ev.created_at).toLocaleString()}</span>
                </div>
                <p className="text-sm text-[var(--vs-text-primary)]">{ev.summary}</p>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
