export default function HomePage() {
  return (
    <div className="space-y-8">
      <section className="vs-surface p-8">
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
          Understand threats. Strengthen digital trust.
        </h1>
        <p className="mt-4 max-w-2xl text-[var(--vs-text-secondary)]">
          A collaborative intelligence network connecting cyber awareness, verified
          reporting and defensive security assessment.
        </p>
      </section>

      <section
        aria-label="Implementation status"
        className="rounded-[var(--vs-radius-card)] border border-[var(--vs-color-warning)] bg-amber-50 p-4 text-sm"
      >
        <strong>Planning baseline.</strong> No product features are implemented,
        tested or approved yet. See <code>docs/decision-register.md</code> for
        approved decisions and <code>docs/canonical-register.md</code> for the
        reconciled baseline.
      </section>
    </div>
  );
}
