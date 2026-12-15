import Link from "next/link";
import PageHeader from "./PageHeader";
import { Icon } from "./Icon";
import { UnsupportedState } from "./State";

export default function ModuleDashboard({ eyebrow, title, description, action, links = [], endpoint, capability }) {
  return (
    <div className="vs-page">
      <PageHeader eyebrow={eyebrow} title={title} description={description} action={action} />
      {links.length > 0 && (
        <nav className="vs-dashboard-nav" aria-label={`${title} sections`}>
          {links.map((link) => (
            <Link href={link.href} key={link.href}><Icon name={link.icon || "chart"} size={18} />{link.label}</Link>
          ))}
        </nav>
      )}
      <div className="vs-card vs-card-padding">
        {endpoint ? <UnsupportedState capability={capability || title} /> : <UnsupportedState capability={capability || title} />}
      </div>
    </div>
  );
}
