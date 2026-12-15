import { Icon } from "./Icon";

export function LoadingState({ label = "Loading…" }) {
  return <div className="vs-state" role="status"><span className="vs-spinner" />{label}</div>;
}

export function EmptyState({ title = "Nothing to show", description }) {
  return (
    <div className="vs-state">
      <span className="vs-state-icon"><Icon name="search" /></span>
      <strong>{title}</strong>
      {description && <p>{description}</p>}
    </div>
  );
}

export function ErrorState({ title = "Unable to load", description, onRetry }) {
  return (
    <div className="vs-state vs-state-error" role="alert">
      <strong>{title}</strong>
      {description && <p>{description}</p>}
      {onRetry && <button className="vs-button vs-button-secondary" type="button" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function UnsupportedState({ capability = "This capability", note }) {
  return (
    <div className="vs-state vs-state-info">
      <span className="vs-status-dot" />
      <strong>{capability} is not available yet</strong>
      <p>{note || "The frontend is ready, but the corresponding backend capability has not been implemented in this checkout."}</p>
    </div>
  );
}
