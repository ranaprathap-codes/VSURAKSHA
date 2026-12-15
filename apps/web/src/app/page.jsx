import Link from "next/link";
import { Icon } from "@/components/Icon";

const modules = [
  { icon: "shield", title: "Scam Solution Exchange", text: "Discover human-verified recovery and prevention solutions with organization attribution.", href: "/exchange" },
  { icon: "globe", title: "Suraksha Network", text: "Community reporting, traceability timelines and human-reviewed threat intelligence.", href: "/reports" },
  { icon: "brain", title: "Threat Intelligence", text: "Trace AI-assisted indicators, duplicates, provenance and analytical context.", href: "/threat-intelligence" },
  { icon: "book", title: "Cyber Awareness", text: "Learn through articles, quizzes, badges, streaks and verified achievements.", href: "/awareness" },
  { icon: "lab", title: "Security Lab & Sim", text: "Explore safe, purpose-built educational and defensive simulations.", href: "/security-lab" },
  { icon: "building", title: "Enterprise & Assurance", text: "Tenant-isolated investigation workspaces, V-SEC readiness and human-approved certification.", href: "/enterprise" },
];

export default function HomePage() {
  return (
    <div className="vs-home">
      <section className="vs-hero">
        <div className="vs-hero-copy">
          <p className="vs-eyebrow"><span /> Collaborative cyber defense</p>
          <h1>Understand threats.<br /><span>Strengthen digital trust.</span></h1>
          <p className="vs-hero-lead">
            A collaborative ecosystem for threat reporting, AI-assisted scam intelligence,
            the Scam Solution Exchange, cyber awareness, safe simulations and independent security assurance.
          </p>
          <div className="vs-hero-actions">
            <Link className="vs-button vs-button-primary" href="/exchange">Explore Solution Exchange <Icon name="arrow" size={18} /></Link>
            <Link className="vs-button vs-button-secondary" href="/threat-intelligence">Explore intelligence</Link>
            <Link className="vs-button vs-button-secondary" href="/reports/new">Submit a report</Link>
          </div>
          <div className="vs-trust-line">
            <span><Icon name="check" size={16} /> Human verification</span>
            <span><Icon name="check" size={16} /> Consent-led sharing</span>
            <span><Icon name="check" size={16} /> Tenant isolation</span>
          </div>
        </div>
        <div className="vs-hero-visual" aria-label="V-SURAKSHA product modules">
          <div className="vs-orbit vs-orbit-one" />
          <div className="vs-orbit vs-orbit-two" />
          <div className="vs-core"><Icon name="shield" size={54} /><strong>V-SURAKSHA</strong><span>DEFENSE NETWORK</span></div>
          {modules.slice(0, 4).map((module, index) => (
            <Link className={`vs-orbit-node vs-orbit-node-${index + 1}`} href={module.href} key={module.title} aria-label={module.title}>
              <Icon name={module.icon} size={21} />
              <span>{module.title.replace("Threat ", "")}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="vs-module-section" aria-labelledby="platform-modules">
        <div className="vs-section-heading">
          <div><p className="vs-eyebrow">One connected platform</p><h2 id="platform-modules">Built for collaborative defense</h2></div>
          <p>From public awareness and verified scam recovery to confidential enterprise assurance, every module preserves privacy, provenance and human accountability.</p>
        </div>
        <div className="vs-module-grid">
          {modules.map((module) => (
            <Link className="vs-module-card" href={module.href} key={module.title}>
              <span className="vs-module-icon"><Icon name={module.icon} size={23} /></span>
              <h3>{module.title}</h3>
              <p>{module.text}</p>
              <span className="vs-card-link">Explore <Icon name="arrow" size={16} /></span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
