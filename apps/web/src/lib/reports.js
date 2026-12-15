export const REPORT_CATEGORIES = [
  "upi_payment_fraud",
  "phishing",
  "impersonation",
  "fake_support",
  "investment_fraud",
  "identity_abuse",
  "account_takeover",
  "malware",
  "data_exposure",
  "social_engineering",
  "vulnerability_disclosure",
  "other",
];

export const REPORT_CHANNELS = [
  "messaging_application",
  "phone",
  "email",
  "website",
  "social_media",
  "other",
];

export const ONGOING_OPTIONS = ["yes", "no", "unsure"];

export const REPORT_DECISIONS = [
  "under_review",
  "more_information_required",
  "verified",
  "rejected",
  "restricted",
  "resolved",
  "archived",
];

export function validateReport(input) {
  const errors = {};
  const title = input.title?.trim() || "";
  const description = input.description?.trim() || "";

  if (!REPORT_CATEGORIES.includes(input.category)) {
    errors.category = "Choose a valid report category.";
  }
  if (title.length < 5 || title.length > 180) {
    errors.title = "Title must be between 5 and 180 characters.";
  }
  if (description.length < 20 || description.length > 20000) {
    errors.description = "Description must be between 20 and 20,000 characters.";
  }
  if (input.channel && !REPORT_CHANNELS.includes(input.channel)) {
    errors.channel = "Choose a valid reporting channel.";
  }
  if (input.is_ongoing && !ONGOING_OPTIONS.includes(input.is_ongoing)) {
    errors.is_ongoing = "Choose yes, no, or unsure.";
  }

  return errors;
}

export function validateDecision(input) {
  const errors = {};
  const reason = input.reason?.trim() || "";
  if (!REPORT_DECISIONS.includes(input.decision)) {
    errors.decision = "Choose a supported moderation decision.";
  }
  if (reason.length < 10 || reason.length > 2000) {
    errors.reason = "Reason must be between 10 and 2,000 characters.";
  }
  return errors;
}

export function getReportList(payload) {
  if (!Array.isArray(payload?.data)) {
    throw new Error("The API report-list response did not match its contract.");
  }
  return payload.data.map((report) => getReport({ data: report }));
}

export function getReport(payload) {
  const report = payload?.data;
  if (!report || typeof report !== "object" || typeof report.id !== "string" ||
      typeof report.title !== "string" || typeof report.submission_status !== "string") {
    throw new Error("The API report response did not match its contract.");
  }
  return report;
}

export function reportErrorMessage(error) {
  if (error.status === 401) return "Your session is missing or expired. Sign in again.";
  if (error.status === 403) return "Your account is not permitted to perform this action.";
  if (error.status === 404) return "This report is unavailable or you do not have permission to view it.";
  if (error.status === 409) return "The report state changed. Reload it before trying again.";
  if (error.status === 422) return error.message || "The report did not meet server validation.";
  if (error.status === 503) return "The report service is temporarily unavailable.";
  return error.message || "The request could not be completed.";
}
