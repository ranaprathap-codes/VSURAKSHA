import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import HomePage from "./page";

describe("HomePage", () => {
  it("renders the product heading", () => {
    render(<HomePage />);
    expect(
      screen.getByRole("heading", { name: /understand threats/i })
    ).toBeInTheDocument();
  });

  it("links to the Scam Solution Exchange, intelligence, and report flows", () => {
    render(<HomePage />);
    expect(screen.getByRole("link", { name: /explore solution exchange/i })).toHaveAttribute("href", "/exchange");
    expect(screen.getByRole("link", { name: /explore intelligence/i })).toHaveAttribute("href", "/threat-intelligence");
    expect(screen.getByRole("link", { name: /submit a report/i })).toHaveAttribute("href", "/reports/new");
  });
});
