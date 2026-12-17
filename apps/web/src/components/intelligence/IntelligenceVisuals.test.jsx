import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import IndiaThreatMap3D from "./IndiaThreatMap3D";
import ThreatGraphCanvas from "./ThreatGraphCanvas";

vi.mock("@/lib/api", () => ({
  apiRequest: vi.fn((path) => {
    if (path.startsWith("/api/v1/threats/map")) {
      return Promise.resolve({
        data: {
          is_synthetic: false,
          days: 30,
          category: null,
          total_verified_regional_reports: 4,
          total_public_verified_threats: 2,
          freshness_timestamp: "2026-12-17T10:00:00Z",
          regions: [
            {
              region_code: "IN-MH",
              state_name: "Maharashtra",
              verified_report_count: 3,
              last_7d_count: 2,
              trend_delta_7d: 1,
              top_category: "upi_payment_fraud",
              latest_published_at: "2026-12-17T09:00:00Z",
            },
            {
              region_code: "IN-KA",
              state_name: "Karnataka",
              verified_report_count: 1,
              last_7d_count: 1,
              trend_delta_7d: 1,
              top_category: "phishing",
              latest_published_at: "2026-12-17T08:00:00Z",
            },
          ],
        },
      });
    }
    if (path.startsWith("/api/v1/intelligence/graph")) {
      return Promise.resolve({
        data: {
          includes_private_intel: false,
          nodes: [
            { id: "campaign:c1", kind: "campaign", label: "KYC Lure Wave", meta: { status: "active" } },
            { id: "threat:t1", kind: "threat", label: "UPI Collect Fraud", meta: { severity: "high" } },
          ],
          links: [{ source: "campaign:c1", target: "threat:t1", relation: "tracks" }],
        },
      });
    }
    return Promise.resolve({ data: null });
  }),
}));

describe("IndiaThreatMap3D & ThreatGraphCanvas", () => {
  it("renders honest database telemetry in 3D India Threat Map and toggles 2D mode", async () => {
    render(<IndiaThreatMap3D />);

    expect(await screen.findByLabelText(/Interactive 3D India Threat Map/i)).toBeInTheDocument();
    expect(screen.getByText(/Total verified regional reports: 4/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Maharashtra/i).length).toBeGreaterThanOrEqual(1);

    const flatBtn = screen.getByRole("button", { name: /2D Flat/i });
    fireEvent.click(flatBtn);
    expect(screen.queryByLabelText(/3D map rotation/i)).not.toBeInTheDocument();
  });

  it("renders connected threat nodes and inspector inside ThreatGraphCanvas", async () => {
    render(<ThreatGraphCanvas />);

    expect(await screen.findByLabelText(/Interactive Threat Graph/i)).toBeInTheDocument();
    expect(screen.getByText(/2 nodes · 1 links/i)).toBeInTheDocument();
    expect(screen.getByText(/Node Inspector/i)).toBeInTheDocument();
  });
});
