import ModuleDashboard from "@/components/ModuleDashboard";
export default function AgentPage(){return <ModuleDashboard eyebrow="Assurance" title="Assessment agent" description="Deployment instructions and authenticated agent enrollment." links={[{href:"/assurance/agent/status",label:"Agent status",icon:"bolt"}]} capability="Agent deployment and status" />}
