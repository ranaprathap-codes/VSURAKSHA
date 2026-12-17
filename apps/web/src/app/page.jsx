import Image from "next/image";
import Link from "next/link";
import { Icon } from "@/components/Icon";

const modules = [
  {
    icon: "shield",
    badge: "Solution Exchange",
    title: "Scam Solution Exchange",
    text: "Seven-stage collaborative workflow connecting scam victims, verified organizations, and researchers into public recovery guides.",
    href: "/exchange",
  },
  {
    icon: "globe",
    badge: "Network",
    title: "Suraksha Network",
    text: "Report phishing, UPI fraud, and impersonation with protected evidence uploads, case traceability, and peer researcher collaboration.",
    href: "/reports",
  },
  {
    icon: "brain",
    badge: "AI Intelligence",
    title: "Threat Intelligence Centre",
    text: "3D verified India threat map, interactive indicator Threat Graph, and hybrid AI triage with duplicate and anomaly provenance.",
    href: "/threat-intelligence",
  },
  {
    icon: "check",
    badge: "Verification",
    title: "Human Verification & Disclosure",
    text: "Conflict-checked moderation queues, appeals, evidence review, trusted feeds, authority referrals, and coordinated vulnerability disclosure.",
    href: "/verification",
  },
  {
    icon: "book",
    badge: "Awareness",
    title: "Cyber Awareness Academy",
    text: "Guides, five-question 80% quizzes, token rewards, learning streaks, achievement badges, and privacy-safe weekly top-100 leaderboards.",
    href: "/awareness",
  },
  {
    icon: "lab",
    badge: "Lab & Sim Room",
    title: "Security Lab & Control Room",
    text: "Dual browser and isolated sandbox labs plus Red/Blue/Purple Simulation Control Room with live WebSocket topology and CTFs.",
    href: "/security-lab",
  },
  {
    icon: "building",
    badge: "Enterprise",
    title: "Enterprise Workspaces",
    text: "Strictly tenant-isolated incidents, organization roles and invites, analytics, and attributed official Solution Exchange responses.",
    href: "/enterprise",
  },
  {
    icon: "shield",
    badge: "Assurance",
    title: "V-SEC Security Assurance",
    text: "Company-hosted outbound mTLS agents, signed offline packages, weighted V-SEC scoring, and consent-led certification verification.",
    href: "/assurance",
  },
  {
    icon: "chart",
    badge: "Administration",
    title: "Governance & Audit Operations",
    text: "Server-side RBAC, organization verification, AI operations oversight, outbox delivery workers, and exportable immutable audit trails.",
    href: "/admin/system",
  },
];

const exchangeStages = [
  "1. Reported",
  "2. Investigating",
  "3. Org Responded",
  "4. Solution Submitted",
  "5. Human Verified",
  "6. Published",
  "7. Resolved",
];

export default function HomePage() {
  return (
    <div className="vs-home">
      <section className="vs-hero">
        <div className="vs-hero-copy">
          <p className="vs-eyebrow"><span /> Collaborative cyber defense &amp; trust</p>
          <h1>Understand threats.<br /><span>Strengthen digital trust.</span></h1>
          <p className="vs-hero-lead">
            Connecting citizens, scam victims, researchers, banks, fintechs, and security teams across
            nine integrated defense modules — where every verified scam report becomes actionable public protection.
          </p>
          <div className="vs-hero-actions">
            <Link className="vs-button vs-button-primary" href="/exchange">
              Explore Solution Exchange <Icon name="arrow" size={18} />
            </Link>
            <Link className="vs-button vs-button-secondary" href="/threat-intelligence">
              Explore intelligence
            </Link>
            <Link className="vs-button vs-button-secondary" href="/reports/new">
              Submit a report
            </Link>
          </div>
          <div className="vs-trust-line">
            <span><Icon name="check" size={16} /> Human-only verification &amp; certification</span>
            <span><Icon name="check" size={16} /> Privacy-preserving PII isolation</span>
            <span><Icon name="check" size={16} /> PostgreSQL RLS &amp; tenant boundaries</span>
          </div>
        </div>

        <div className="vs-hero-visual vs-fade-up" aria-label="V-SURAKSHA product modules">
          <div className="vs-orbit vs-orbit-one" />
          <div className="vs-orbit vs-orbit-two" />
          <div className="vs-hero-frame">
            <Image
              src="/images/hero-sentinel.jpg"
              alt="V-SURAKSHA Sentinel Core — 3D cyber defense, AI triage, and verification ecosystem"
              width={800}
              height={600}
              priority
            />
          </div>
          {modules.slice(0, 4).map((module, index) => (
            <Link
              className={`vs-orbit-node vs-orbit-node-${index + 1}`}
              href={module.href}
              key={module.title}
              aria-label={module.title}
            >
              <Icon name={module.icon} size={18} />
              <span>{module.badge}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-[1240px] px-7 pb-8">
        <div className="vs-glass p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div>
              <p className="vs-eyebrow" style={{ marginBottom: 4 }}>Scam Solution Exchange Pipeline</p>
              <h2 className="text-lg font-bold">End-to-end traceable resolution</h2>
            </div>
            <Link className="vs-button vs-button-secondary" href="/exchange">Open Exchange Hub</Link>
          </div>
          <div className="vs-flow-strip">
            {exchangeStages.map((stage) => (
              <div className="vs-flow-step" key={stage}>{stage}</div>
            ))}
          </div>
        </div>
      </section>

      <section className="vs-module-section" aria-labelledby="platform-modules">
        <div className="vs-section-heading">
          <div>
            <p className="vs-eyebrow">Nine unified modules</p>
            <h2 id="platform-modules">Built for collaborative defense</h2>
          </div>
          <p>
            From public scam awareness and 3D threat telemetry to isolated cyber labs and consent-gated
            V-SEC assurance, every capability preserves evidence integrity, provenance, and human accountability.
          </p>
        </div>
        <div className="vs-module-grid">
          {modules.map((module) => (
            <Link className="vs-module-card" href={module.href} key={module.title}>
              <div className="flex items-center justify-between">
                <span className="vs-module-icon"><Icon name={module.icon} size={22} /></span>
                <span className="vs-pill">{module.badge}</span>
              </div>
              <h3>{module.title}</h3>
              <p>{module.text}</p>
              <span className="vs-card-link">Open module <Icon name="arrow" size={16} /></span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
