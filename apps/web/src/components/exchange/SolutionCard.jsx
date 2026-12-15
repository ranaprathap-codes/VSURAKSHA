import Link from "next/link";
import { DemoBadge, ProvenanceBadge } from "@/components/exchange/ProvenanceBadge";

const CATEGORY_LABELS = {
  upi_payment_fraud: "UPI / Payment Fraud",
  phishing: "Phishing",
  impersonation: "Impersonation",
  fake_support: "Fake Support",
  investment_fraud: "Investment Fraud",
  identity_abuse: "Identity Abuse",
  account_takeover: "Account Takeover",
  malware: "Malware",
  data_exposure: "Data Exposure",
  social_engineering: "Social Engineering",
  vulnerability_disclosure: "Vulnerability Disclosure",
  other: "Other",
};

const SOLUTION_TYPE_LABELS = {
  recovery_guidance: "Recovery Guidance",
  prevention_guide: "Prevention Solution",
  corrective_action: "Corrective Action",
  mitigation_steps: "Mitigation Steps",
  community_workaround: "Community Suggestion",
};

export function SolutionCard({ solution }) {
  return (
    <article className="vs-surface flex flex-col justify-between p-5 transition hover:border-blue-300">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <ProvenanceBadge
            sourceType={solution.source_type}
            organizationName={solution.organization?.display_name}
          />
          {solution.is_demo ? <DemoBadge /> : null}
          <span className="rounded-full bg-[var(--vs-bg-subtle)] px-2.5 py-0.5 text-xs font-medium text-[var(--vs-text-secondary)]">
            {CATEGORY_LABELS[solution.category] || solution.category}
          </span>
        </div>

        <div>
          <div className="flex items-center gap-2 text-xs text-[var(--vs-text-secondary)]">
            <span className="font-mono font-semibold">{solution.solution_ref}</span>
            <span>·</span>
            <span>{SOLUTION_TYPE_LABELS[solution.solution_type] || solution.solution_type}</span>
            <span>·</span>
            <span>v{solution.current_version}</span>
          </div>
          <h3 className="mt-1 text-lg font-semibold text-[var(--vs-text-primary)]">
            <Link href={`/exchange/${solution.solution_ref}`} className="hover:text-[var(--vs-color-primary)]">
              {solution.title}
            </Link>
          </h3>
          <p className="mt-1.5 line-clamp-3 text-sm text-[var(--vs-text-secondary)]">
            {solution.summary}
          </p>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--vs-border)] pt-3 text-xs text-[var(--vs-text-secondary)]">
        <div className="flex items-center gap-3">
          <span title="Average community rating">
            ★ {Number(solution.average_rating || 0).toFixed(1)} ({solution.rating_count})
          </span>
          <span>Helpful: {solution.helpful_count}</span>
          <span>Shares: {solution.share_count}</span>
        </div>
        <Link
          href={`/exchange/${solution.solution_ref}`}
          className="font-semibold text-[var(--vs-color-primary)] hover:underline"
        >
          Inspect solution →
        </Link>
      </div>
    </article>
  );
}
