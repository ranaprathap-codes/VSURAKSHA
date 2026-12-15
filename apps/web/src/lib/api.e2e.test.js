import { readFile } from "node:fs/promises";
import { describe, expect, it } from "vitest";
import { apiRequest } from "./api";

const tokenFile = process.env.VSURAKSHA_E2E_TOKEN_FILE;
const e2e = tokenFile ? describe : describe.skip;

e2e("disposable PostgreSQL report API workflows", () => {
  it("persists reports, enforces ownership/RBAC, and serves profile/org data", async () => {
    const tokenData = JSON.parse(await readFile(tokenFile, "utf8"));
    const tokens = tokenData.tokens;
    for (const actor of ["owner", "other", "moderator"]) {
      expect(tokens[actor], `${actor} token must exist in the local test file`).toBeTruthy();
    }

    const as = (actor, path, options = {}) =>
      apiRequest(path, {
        ...options,
        headers: {
          ...options.headers,
          Authorization: `Bearer ${tokens[actor]}`,
        },
      });

    const profile = await as("owner", "/api/v1/me");
    expect(profile.data.email).toEqual(expect.any(String));
    expect(profile.data.permissions).toBeInstanceOf(Array);

    const name = `E2E owner ${Date.now()}`;
    const updatedProfile = await as("owner", "/api/v1/me", {
      method: "PATCH",
      body: JSON.stringify({ display_name: name }),
    });
    expect(updatedProfile.data.display_name).toBe(name);

    const organizations = await as("owner", "/api/v1/me/organizations?limit=50&offset=0");
    expect(organizations.data).toBeInstanceOf(Array);
    expect(organizations.meta).toEqual(expect.objectContaining({
      limit: 50,
      offset: 0,
      total: expect.any(Number),
      has_more: expect.any(Boolean),
    }));

    const created = await as("owner", "/api/v1/reports", {
      method: "POST",
      body: JSON.stringify({
        category: "other",
        title: `E2E report ${Date.now()}`,
        description: "Disposable PostgreSQL integration test report for API workflow verification.",
        channel: "other",
        is_ongoing: "no",
      }),
    });
    const reportId = created.data.id;
    expect(reportId).toEqual(expect.any(String));
    expect(created.data.submission_status).toBe("submitted");

    const mine = await as("owner", "/api/v1/reports/mine?limit=100");
    expect(mine.data.some((report) => report.id === reportId)).toBe(true);

    const ownerDetail = await as("owner", `/api/v1/reports/${encodeURIComponent(reportId)}`);
    expect(ownerDetail.data.id).toBe(reportId);
    await expect(
      as("other", `/api/v1/reports/${encodeURIComponent(reportId)}`),
    ).rejects.toMatchObject({ status: 404 });

    await expect(
      as("owner", "/api/v1/moderation/reports?limit=100"),
    ).rejects.toMatchObject({ status: 403 });
    await expect(
      as("owner", `/api/v1/reports/${encodeURIComponent(reportId)}/decisions`, {
        method: "POST",
        body: JSON.stringify({
          decision: "under_review",
          reason: "Owner must not moderate their own report.",
        }),
      }),
    ).rejects.toMatchObject({ status: 403 });

    const queue = await as("moderator", "/api/v1/moderation/reports?limit=100");
    expect(queue.data.some((report) => report.id === reportId)).toBe(true);

    const decision = await as(
      "moderator",
      `/api/v1/reports/${encodeURIComponent(reportId)}/decisions`,
      {
        method: "POST",
        body: JSON.stringify({
          decision: "under_review",
          reason: "Beginning human review of this disposable test report.",
        }),
      },
    );
    expect(decision.data.submission_status).toBe("under_review");

    const persisted = await as("owner", `/api/v1/reports/${encodeURIComponent(reportId)}`);
    expect(persisted.data.submission_status).toBe("under_review");
  }, 60000);
});
