import Link from "next/link";
import Organizations from "./Organizations";
import { EnterpriseInvestigationView } from "@/features/exchange/EnterpriseInvestigationView";

export const metadata = {
  title: "Enterprise Workspace — V-SURAKSHA",
};

export default function EnterprisePage() {
  return (
    <div className="space-y-8">
      <div className="mx-auto max-w-6xl px-6 pt-6">
        <nav aria-label="Enterprise sections" className="vs-dashboard-nav">
          <Link href="/enterprise/overview">Overview</Link>
          <Link href="/enterprise/incidents">Internal Incidents</Link>
          <Link href="/enterprise/simulations">Simulations</Link>
          <Link href="/enterprise/assessments">Assessments</Link>
          <Link href="/enterprise/team">Team &amp; Invites</Link>
          <Link href="/enterprise/threat-analytics">Threat Analytics</Link>
          <Link href="/enterprise/settings">Settings</Link>
        </nav>
      </div>
      <Organizations />
      <div className="mx-auto max-w-6xl px-6 pb-12">
        <EnterpriseInvestigationView />
      </div>
    </div>
  );
}
