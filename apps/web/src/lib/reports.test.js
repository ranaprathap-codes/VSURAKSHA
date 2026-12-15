import { describe, expect, it } from "vitest";
import {
  getReport,
  getReportList,
  REPORT_CATEGORIES,
  REPORT_CHANNELS,
  REPORT_DECISIONS,
  validateDecision,
  validateReport,
} from "./reports";

describe("report contract validation", () => {
  it("accepts only documented category, channel, and ongoing values", () => {
    expect(REPORT_CATEGORIES).toContain("upi_payment_fraud");
    expect(REPORT_CHANNELS).toContain("messaging_application");
    expect(validateReport({
      category: "upi_payment_fraud",
      title: "Payment scam attempt",
      description: "A person asked me to approve an unknown payment.",
      channel: "messaging_application",
      is_ongoing: "unsure",
    })).toEqual({});
    expect(validateReport({
      category: "made_up",
      title: "A",
      description: "too short",
      channel: "made_up",
      is_ongoing: "maybe",
    })).toEqual(expect.objectContaining({
      category: expect.any(String),
      title: expect.any(String),
      description: expect.any(String),
      channel: expect.any(String),
      is_ongoing: expect.any(String),
    }));
  });

  it("enforces documented moderator decisions and reason length", () => {
    expect(REPORT_DECISIONS).toContain("verified");
    expect(validateDecision({ decision: "verified", reason: "Evidence supports this status." })).toEqual({});
    expect(validateDecision({ decision: "published", reason: "short" })).toEqual({
      decision: "Choose a supported moderation decision.",
      reason: "Reason must be between 10 and 2,000 characters.",
    });
  });

  it("rejects API responses that do not match the documented envelope", () => {
    expect(() => getReportList({ data: {} })).toThrow(/did not match its contract/);
    expect(() => getReport({ data: { id: "x" } })).toThrow(/did not match its contract/);
  });
});
