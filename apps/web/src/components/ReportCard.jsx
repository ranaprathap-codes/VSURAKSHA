import Link from "next/link";

export default function ReportCard({ report, moderation = false }) {
  const target = moderation ? `/admin/review/${encodeURIComponent(report.id)}` : `/reports/${encodeURIComponent(report.id)}`;
  return (
    <article className="vs-list-row">
      <span className="vs-list-icon">R</span>
      <div>
        <Link href={target}><strong>{report.title}</strong></Link>
        <p>{report.category.replaceAll("_", " ")} · {new Date(report.submitted_at).toLocaleString()}</p>
      </div>
      <span className="vs-pill">{report.submission_status.replaceAll("_", " ")}</span>
    </article>
  );
}
