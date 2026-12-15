export default function PageHeader({ eyebrow, title, description, action }) {
  return (
    <div className="vs-page-header">
      <div>
        {eyebrow && <p className="vs-eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p className="vs-page-description">{description}</p>}
      </div>
      {action && <div className="vs-header-action">{action}</div>}
    </div>
  );
}
