import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ExchangeHubView } from "./ExchangeHubView";

vi.mock("@/lib/api/exchangeClient", () => ({
  exchangeApi: {
    listSolutions: vi.fn().mockResolvedValue({
      data: [
        {
          id: "11111111-1111-4111-8111-111111111111",
          solution_ref: "SOL-000001",
          category: "impersonation",
          source_type: "organization_verified",
          solution_type: "recovery_guidance",
          organization: { id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", display_name: "Demo Fintech One" },
          title: "DEMO: Official callback verification",
          summary: "Official guidance for stopping spoofed callbacks.",
          current_version: 1,
          average_rating: 5,
          rating_count: 2,
          helpful_count: 2,
          share_count: 1,
          is_demo: true,
        },
        {
          id: "22222222-2222-4222-8222-222222222222",
          solution_ref: "SOL-000002",
          category: "upi_payment_fraud",
          source_type: "community_suggestion",
          solution_type: "community_workaround",
          organization: null,
          title: "Community checklist for collect requests",
          summary: "Community workaround to check SMS headers.",
          current_version: 1,
          average_rating: 4,
          rating_count: 1,
          helpful_count: 1,
          share_count: 0,
          is_demo: false,
        },
      ],
    }),
    listOrganizations: vi.fn().mockResolvedValue({
      data: [
        {
          id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
          display_name: "Demo Fintech One",
          published_solutions_count: 1,
          total_helpful_votes: 2,
        },
      ],
    }),
  },
}));

describe("ExchangeHubView", () => {
  it("distinguishes organization-verified solutions from community suggestions", async () => {
    render(<ExchangeHubView />);

    expect(await screen.findByText(/DEMO: Official callback verification/i)).toBeInTheDocument();
    expect(screen.getByText(/Organization-Verified Solution · Demo Fintech One/i)).toBeInTheDocument();
    expect(screen.getAllByText("Community Suggestion").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("DEMO DATA")).toBeInTheDocument();
  });
});
