/**
 * API client for V SURAKSHA Scam Solution Exchange & core endpoints.
 * Talks exclusively to the FastAPI backend; never connects directly to Postgres.
 */

const API_BASE = (
  (typeof process !== "undefined" &&
    (process.env.NEXT_PUBLIC_API_BASE_URL || process.env.NEXT_PUBLIC_API_URL)) ||
  "http://localhost:8000"
).replace(/\/$/, "");

function buildUrl(path, params) {
  const url = new URL(`${API_BASE.replace(/\/$/, "")}/api/v1${path}`);
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        url.searchParams.set(key, String(value));
      }
    });
  }
  return url.toString();
}

export async function apiRequest(path, { method = "GET", token, body, params, headers = {} } = {}) {
  const reqHeaders = {
    "Content-Type": "application/json",
    ...headers,
  };
  if (token) {
    reqHeaders.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(buildUrl(path, params), {
    method,
    headers: reqHeaders,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const err = new Error(payload?.error?.message || `Request failed (${response.status})`);
    err.status = response.status;
    err.code = payload?.error?.code || "API_ERROR";
    err.details = payload?.error?.details || null;
    throw err;
  }
  return payload;
}

export const exchangeApi = {
  getMe(token) {
    return apiRequest("/me", { token });
  },

  // Public Discovery & Attribution
  listSolutions(params) {
    return apiRequest("/exchange/solutions", { params });
  },
  getSolutionDetail(refOrId, token) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(refOrId)}`, { token });
  },
  shareSolution(solutionId) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(solutionId)}/share`, {
      method: "POST",
    });
  },
  listOrganizations() {
    return apiRequest("/exchange/organizations");
  },
  getOrganizationContributions(orgId) {
    return apiRequest(`/exchange/organizations/${encodeURIComponent(orgId)}/contributions`);
  },

  // Community Ratings & Discussion
  rateSolution(solutionId, body, token) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(solutionId)}/ratings`, {
      method: "POST",
      body,
      token,
    });
  },
  addSolutionComment(solutionId, body, token) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(solutionId)}/comments`, {
      method: "POST",
      body,
      token,
    });
  },

  // Reports & Traceability
  createReport(body, token, idempotencyKey) {
    const headers = idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {};
    return apiRequest("/reports", { method: "POST", body, token, headers });
  },
  listMyReports(token) {
    return apiRequest("/reports/mine", { token });
  },
  getReportTrace(reportId, token) {
    return apiRequest(`/exchange/reports/${encodeURIComponent(reportId)}/trace`, { token });
  },

  // Solutions & Corrections
  listMySolutions(token) {
    return apiRequest("/exchange/solutions/mine", { token });
  },
  submitSolution(body, token) {
    return apiRequest("/exchange/solutions", { method: "POST", body, token });
  },
  submitCorrection(solutionId, body, token) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(solutionId)}/corrections`, {
      method: "POST",
      body,
      token,
    });
  },

  // Organization Workspace
  listOrgCases(orgId, token) {
    return apiRequest(`/exchange/organizations/${encodeURIComponent(orgId)}/cases`, { token });
  },
  startInvestigation(caseId, organizationId, token) {
    return apiRequest(`/exchange/cases/${encodeURIComponent(caseId)}/start-investigation`, {
      method: "POST",
      params: organizationId ? { organization_id: organizationId } : undefined,
      token,
    });
  },
  submitOrgResponse(caseId, body, token) {
    return apiRequest(`/exchange/cases/${encodeURIComponent(caseId)}/responses`, {
      method: "POST",
      body,
      token,
    });
  },

  // V SURAKSHA Human Moderation & Verification
  getModerationQueue(token) {
    return apiRequest("/exchange/moderation/queue", { token });
  },
  assignCase(caseId, body, token) {
    return apiRequest(`/exchange/cases/${encodeURIComponent(caseId)}/assign`, {
      method: "POST",
      body,
      token,
    });
  },
  reviewOrgResponse(responseId, body, token) {
    return apiRequest(`/exchange/responses/${encodeURIComponent(responseId)}/review`, {
      method: "POST",
      body,
      token,
    });
  },
  reviewSolution(solutionId, body, token) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(solutionId)}/review`, {
      method: "POST",
      body,
      token,
    });
  },
  publishSolution(solutionId, body, token) {
    return apiRequest(`/exchange/solutions/${encodeURIComponent(solutionId)}/publish`, {
      method: "POST",
      body,
      token,
    });
  },
  reviewRevision(revisionId, body, token) {
    return apiRequest(`/exchange/revisions/${encodeURIComponent(revisionId)}/review`, {
      method: "POST",
      body,
      token,
    });
  },
  moderateComment(commentId, body, token) {
    return apiRequest(`/exchange/comments/${encodeURIComponent(commentId)}/moderate`, {
      method: "POST",
      body,
      token,
    });
  },
  resolveCase(caseId, body, token) {
    return apiRequest(`/exchange/cases/${encodeURIComponent(caseId)}/resolve`, {
      method: "POST",
      body,
      token,
    });
  },

  // Notifications
  listNotifications(token, unreadOnly = false) {
    return apiRequest("/notifications", {
      token,
      params: unreadOnly ? { unread_only: true } : undefined,
    });
  },
  markNotificationRead(id, token) {
    return apiRequest(`/notifications/${encodeURIComponent(id)}/read`, {
      method: "POST",
      token,
    });
  },
  markAllNotificationsRead(token) {
    return apiRequest("/notifications/read-all", {
      method: "POST",
      token,
    });
  },
};
