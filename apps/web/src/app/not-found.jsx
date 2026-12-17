import Link from "next/link";
import PageHeader from "@/components/PageHeader";

export default function NotFound() {
  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="404 · Route Not Found"
        title="This V-SURAKSHA route does not exist"
        description="The requested threat dossier, report, or module page could not be located."
        action={<Link className="vs-button vs-button-primary" href="/">Back to homepage</Link>}
      />

      <section className="vs-card vs-card-padding space-y-4">
        <span className="vs-pill">HTTP 404</span>
        <p style={{ color: "var(--vs-text-secondary)", maxWidth: "64ch" }}>
          Private scam reports and unreleased intelligence cases intentionally return 404 when accessed without permission.
          Use the verified module links below to continue exploring V-SURAKSHA.
        </p>
        <div className="vs-grid-3">
          <Link className="vs-list-row" href="/exchange">
            <div>
              <strong>Scam Solution Exchange</strong>
              <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Verified guidance & case trace</p>
            </div>
          </Link>
          <Link className="vs-list-row" href="/threat-intelligence">
            <div>
              <strong>Threat Intelligence</strong>
              <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>3D India map & threat graph</p>
            </div>
          </Link>
          <Link className="vs-list-row" href="/security-lab">
            <div>
              <strong>Cyber Lab & Simulation</strong>
              <p style={{ fontSize: 12, color: "var(--vs-text-secondary)" }}>Exercises & Control Room</p>
            </div>
          </Link>
        </div>
      </section>
    </div>
  );
}
