import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { WorkflowTimeline } from "./WorkflowTimeline";

describe("WorkflowTimeline", () => {
  it("renders all 7 traceability stages and timeline audit events", () => {
    render(
      <WorkflowTimeline
        currentStage="verified"
        timeline={[
          {
            id: "ev-1",
            to_stage: "investigating",
            organization_name: "Demo Fintech One",
            summary: "Investigation started on reported scam case.",
            created_at: "2026-12-15T10:00:00Z",
          },
        ]}
      />
    );

    expect(screen.getByText(/1\. Reported/)).toBeInTheDocument();
    expect(screen.getByText(/2\. Investigating/)).toBeInTheDocument();
    expect(screen.getByText(/3\. Org Responded/)).toBeInTheDocument();
    expect(screen.getByText(/4\. Solution Submitted/)).toBeInTheDocument();
    expect(screen.getByText(/5\. Verified/)).toBeInTheDocument();
    expect(screen.getByText(/6\. Published/)).toBeInTheDocument();
    expect(screen.getByText(/7\. Resolved/)).toBeInTheDocument();
    expect(screen.getByText(/Investigation started on reported scam case/i)).toBeInTheDocument();
  });
});
