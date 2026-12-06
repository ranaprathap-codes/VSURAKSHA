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

  it("shows the planning-baseline status so no screen can be mistaken for a live feature", () => {
    render(<HomePage />);
    expect(screen.getByText(/planning baseline/i)).toBeInTheDocument();
  });
});
