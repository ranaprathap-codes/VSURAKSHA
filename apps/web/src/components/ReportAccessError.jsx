import Link from "next/link";
import { reportErrorMessage } from "@/lib/reports";

export default function ReportAccessError({ error, onRetry }) {
  return (
    <div className="vs-state vs-state-error" role="alert">
      <strong>{error.status === 401 ? "Sign in required" : "Unable to load report data"}</strong>
      <p>{reportErrorMessage(error)}{error.requestId ? ` Request ID: ${error.requestId}` : ""}</p>
      {error.status === 401
        ? <Link className="vs-button vs-button-primary" href="/sign-in">Go to sign in</Link>
        : <button className="vs-button vs-button-secondary" type="button" onClick={onRetry}>Try again</button>}
    </div>
  );
}
