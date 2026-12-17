import EnterpriseWorkspace from "@/components/enterprise/EnterpriseWorkspace";
import Organizations from "./Organizations";
import { EnterpriseInvestigationView } from "@/features/exchange/EnterpriseInvestigationView";

export const metadata = {
  title: "Enterprise Workspace — V-SURAKSHA",
};

export default function EnterprisePage() {
  return (
    <div className="space-y-8">
      <EnterpriseWorkspace activeTab="overview" />
      <Organizations />
      <div className="mx-auto max-w-6xl px-6 pb-12">
        <EnterpriseInvestigationView />
      </div>
    </div>
  );
}
