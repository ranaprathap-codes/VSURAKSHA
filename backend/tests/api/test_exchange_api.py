"""API tests for Scam Solution Exchange: 7-stage lifecycle, security, moderation,
attribution, evidence, corrections, community ratings/discussion, and notifications.
"""

import uuid

import psycopg2

from tests.api.conftest import ORG_A, ORG_B


class TestScamSolutionExchangeWorkflow:
    def test_full_seven_stage_workflow_and_traceability(
        self, api_client, alice_headers, bob_headers, moderator_token, analyst_token
    ):
        # 1. Reported: Alice submits a scam report containing victim PII + a proposed suggestion
        report_payload = {
            "category": "upi_payment_fraud",
            "title": "Fake UPI refund collect scam via support call",
            "description": (
                "Caller asked victim alice.victim@example.com on +919876543210 "
                "to approve a collect request on demo@okaxis for refund."
            ),
            "channel": "phone_call",
            "region_code": "IN",
            "is_ongoing": "yes",
            "proposed_solution": {
                "title": "Decline collect request and lock UPI PIN immediately",
                "summary": "Community workaround: reject unexpected collect prompts and rotate UPI PIN.",
                "solution_type": "community_workaround",
                "recovery_steps": ["Reject collect notification immediately"],
                "prevention_steps": ["Never enter PIN to receive funds"],
            },
        }
        rep_res = api_client.post("/api/v1/reports", json=report_payload, headers=alice_headers)
        assert rep_res.status_code == 201, rep_res.text
        rep_data = rep_res.json()["data"]
        report_id = rep_data["id"]
        case_id = rep_data["exchange_case_id"]
        assert rep_data["workflow_stage"] == "reported"
        assert rep_data["proposed_solution_id"] is not None

        # Assign case to ORG_A (without auto-starting so org claims investigation)
        assign_res = api_client.post(
            f"/api/v1/exchange/cases/{case_id}/assign",
            json={"organization_id": str(ORG_A), "start_investigation": False},
            headers=moderator_token,
        )
        assert assign_res.status_code == 201, assign_res.text

        # Privacy check: ORG_A sees redacted brief only, never raw victim PII
        org_cases = api_client.get(
            f"/api/v1/exchange/organizations/{ORG_A}/cases", headers=alice_headers
        )
        assert org_cases.status_code == 200
        matched_case = next(c for c in org_cases.json()["data"] if c["case_id"] == case_id)
        assert "[REDACTED_EMAIL]" in matched_case["sanitized_case_brief"]
        assert "[REDACTED_PHONE]" in matched_case["sanitized_case_brief"]
        assert "alice.victim@example.com" not in matched_case["sanitized_case_brief"]
        assert "+919876543210" not in matched_case["sanitized_case_brief"]

        # Cross-tenant check: ORG_B cannot view or investigate ORG_A's case
        org_b_cases = api_client.get(
            f"/api/v1/exchange/organizations/{ORG_B}/cases", headers=bob_headers
        )
        assert all(c["case_id"] != case_id for c in org_b_cases.json()["data"])
        bad_start = api_client.post(
            f"/api/v1/exchange/cases/{case_id}/start-investigation",
            params={"organization_id": str(ORG_B)},
            headers=bob_headers,
        )
        assert bad_start.status_code == 403

        # 2. Investigating: ORG_A starts investigation
        inv_res = api_client.post(
            f"/api/v1/exchange/cases/{case_id}/start-investigation",
            params={"organization_id": str(ORG_A)},
            headers=alice_headers,
        )
        assert inv_res.status_code == 200, inv_res.text
        assert inv_res.json()["data"]["workflow_stage"] == "investigating"

        # 3. Organization Responded: ORG_A posts official response
        resp_res = api_client.post(
            f"/api/v1/exchange/cases/{case_id}/responses",
            json={
                "organization_id": str(ORG_A),
                "response_type": "corrective_action",
                "title": "Blocked spoofed collect handle and issued app alert",
                "body": (
                    "Demo Fintech One identified the impersonation flow and deployed "
                    "an in-app warning for unexpected collect requests."
                ),
                "corrective_actions": ["Blocked offending handle", "Added UI warning"],
            },
            headers=alice_headers,
        )
        assert resp_res.status_code == 201, resp_res.text
        assert resp_res.json()["data"]["workflow_stage"] == "organization_responded"

        # 4. Solution Submitted: ORG_A submits organization solution; Bob submits researcher solution
        org_sol_res = api_client.post(
            "/api/v1/exchange/solutions",
            json={
                "report_id": report_id,
                "organization_id": str(ORG_A),
                "category": "upi_payment_fraud",
                "solution_type": "recovery_guidance",
                "title": "Official Demo Fintech One UPI Collect Freeze Protocol",
                "summary": (
                    "Step-by-step official recovery and fraud-desk escalation flow "
                    "for unauthorized collect requests."
                ),
                "recovery_steps": ["Freeze UPI handle in Security Settings", "Raise ticket"],
                "prevention_steps": ["Verify refund notices only in official app inbox"],
                "corrective_actions": ["Automated collect-request cooling period"],
            },
            headers=alice_headers,
        )
        assert org_sol_res.status_code == 201, org_sol_res.text
        org_sol = org_sol_res.json()["data"]
        assert org_sol["source_type"] == "organization_verified"
        assert org_sol["verification_status"] == "pending_review"
        assert org_sol["publication_status"] == "private"

        researcher_sol_res = api_client.post(
            "/api/v1/exchange/solutions",
            json={
                "report_id": report_id,
                "category": "upi_payment_fraud",
                "solution_type": "prevention_guide",
                "submitter_role_label": "researcher",
                "title": "Researcher guide: spotting social-engineered collect prompts",
                "summary": (
                    "Independent analysis explaining why genuine refunds never require "
                    "approving an outgoing collect request."
                ),
                "prevention_steps": ["Enable per-transaction confirmation thresholds"],
            },
            headers=bob_headers,
        )
        assert researcher_sol_res.status_code == 201
        res_sol = researcher_sol_res.json()["data"]
        assert res_sol["source_type"] == "community_suggestion"

        # Evidence intent on org solution
        ev_res = api_client.post(
            f"/api/v1/exchange/solutions/{org_sol['id']}/evidence-intents",
            json={
                "original_filename": "advisory.pdf",
                "media_type": "application/pdf",
                "byte_size": 2048,
            },
            headers=alice_headers,
        )
        assert ev_res.status_code == 201
        assert ev_res.json()["data"]["bucket"] == "private-evidence"

        # Unverified solution cannot be published (409)
        premature_pub = api_client.post(
            f"/api/v1/exchange/solutions/{org_sol['id']}/publish",
            json={"approve": True},
            headers=moderator_token,
        )
        assert premature_pub.status_code == 409

        # Conflict of interest: Alice cannot verify her own org's solution even if she tried
        self_review = api_client.post(
            f"/api/v1/exchange/solutions/{org_sol['id']}/review",
            json={"decision": "verify"},
            headers=alice_headers,
        )
        assert self_review.status_code == 403

        # 5. Verified: Moderator reviews and verifies both solutions
        ver1 = api_client.post(
            f"/api/v1/exchange/solutions/{org_sol['id']}/review",
            json={
                "decision": "verify",
                "verification_notes": "Confirmed with Demo Fintech One remediation team.",
            },
            headers=moderator_token,
        )
        assert ver1.status_code == 200, ver1.text
        assert ver1.json()["data"]["verification_status"] == "verified"

        ver2 = api_client.post(
            f"/api/v1/exchange/solutions/{res_sol['id']}/review",
            json={"decision": "verify", "verification_notes": "Accurate community guidance."},
            headers=analyst_token,
        )
        assert ver2.status_code == 200

        # 6. Published: Separate human publication decision
        pub1 = api_client.post(
            f"/api/v1/exchange/solutions/{org_sol['id']}/publish",
            json={"approve": True, "notes": "Sanitized and ready for public exchange."},
            headers=moderator_token,
        )
        assert pub1.status_code == 200, pub1.text
        assert pub1.json()["data"]["published"] is True

        pub2 = api_client.post(
            f"/api/v1/exchange/solutions/{res_sol['id']}/publish",
            json={"approve": True, "notes": "Published as community suggestion."},
            headers=analyst_token,
        )
        assert pub2.status_code == 200

        # Public feed distinguishes Organization-Verified Solution vs Community Suggestion
        feed = api_client.get("/api/v1/exchange/solutions").json()["data"]
        by_ref = {item["solution_ref"]: item for item in feed}
        assert org_sol["solution_ref"] in by_ref
        assert res_sol["solution_ref"] in by_ref
        assert by_ref[org_sol["solution_ref"]]["provenance_badge"] == "Organization-Verified Solution"
        assert (
            by_ref[org_sol["solution_ref"]]["organization"]["display_name"] == "Demo Fintech One"
        )
        assert by_ref[res_sol["solution_ref"]]["provenance_badge"] == "Community Suggestion"
        assert by_ref[res_sol["solution_ref"]]["organization"] is None

        # 7. Resolved: Moderator resolves the case
        resolve_res = api_client.post(
            f"/api/v1/exchange/cases/{case_id}/resolve",
            json={
                "resolution_summary": (
                    "Verified organization and community solutions published; scam vector contained."
                )
            },
            headers=moderator_token,
        )
        assert resolve_res.status_code == 200, resolve_res.text
        assert resolve_res.json()["data"]["workflow_stage"] == "resolved"

        # Traceability check: full 7-stage timeline recorded
        trace = api_client.get(
            f"/api/v1/exchange/reports/{report_id}/trace", headers=alice_headers
        ).json()["data"]
        assert trace["case"]["workflow_stage"] == "resolved"
        assert trace["report"]["submission_status"] == "resolved"
        stages_hit = [t["to_stage"] for t in trace["timeline"]]
        for expected_stage in (
            "reported",
            "investigating",
            "organization_responded",
            "solution_submitted",
            "verified",
            "published",
            "resolved",
        ):
            assert expected_stage in stages_hit

        # Notifications delivered to reporter
        notifs = api_client.get("/api/v1/notifications", headers=alice_headers).json()
        assert notifs["meta"]["unread_count"] >= 1
        first_nid = notifs["data"][0]["id"]
        mark_one = api_client.post(f"/api/v1/notifications/{first_nid}/read", headers=alice_headers)
        assert mark_one.status_code == 200
        assert mark_one.json()["data"]["is_read"] is True


class TestSecurityModerationAndCommunity:
    def test_non_member_cannot_spoof_organization_attribution(self, api_client, bob_headers):
        # Bob belongs to ORG_B, not ORG_A
        res = api_client.post(
            "/api/v1/exchange/solutions",
            json={
                "organization_id": str(ORG_A),
                "category": "phishing",
                "solution_type": "recovery_guidance",
                "title": "Spoofed organization solution attempt",
                "summary": "Attempting to claim verified organization attribution improperly.",
            },
            headers=bob_headers,
        )
        assert res.status_code == 403

    def test_sensitive_claims_detected_and_comments_moderated(
        self, api_client, alice_headers, bob_headers, moderator_token
    ):
        # Submit a solution mentioning a data breach + external URL
        sol_res = api_client.post(
            "/api/v1/exchange/solutions",
            json={
                "category": "data_exposure",
                "solution_type": "mitigation_steps",
                "submitter_role_label": "researcher",
                "title": "Mitigating credential stuffing after alleged data breach",
                "summary": (
                    "Users affected by a data breach listed at https://example.invalid/check "
                    "should rotate passwords immediately."
                ),
            },
            headers=bob_headers,
        )
        assert sol_res.status_code == 201
        sol_data = sol_res.json()["data"]
        assert sol_data["contains_sensitive_claims"] is True
        assert sol_data["requires_human_review"] is True
        assert "contains_external_url" in sol_data["sensitive_claim_flags"]
        assert "contains_sensitive_allegation" in sol_data["sensitive_claim_flags"]

        # Hidden from public until verified & published
        public_ids = [s["id"] for s in api_client.get("/api/v1/exchange/solutions").json()["data"]]
        assert sol_data["id"] not in public_ids

        # Moderator verifies & publishes with sanitized summary
        api_client.post(
            f"/api/v1/exchange/solutions/{sol_data['id']}/review",
            json={
                "decision": "verify",
                "sanitized_public_summary": "Rotate credentials and enable MFA on exposed accounts.",
            },
            headers=moderator_token,
        )
        api_client.post(
            f"/api/v1/exchange/solutions/{sol_data['id']}/publish",
            json={"approve": True},
            headers=moderator_token,
        )

        # Community rating & share
        rate_res = api_client.post(
            f"/api/v1/exchange/solutions/{sol_data['id']}/ratings",
            json={"rating": 5, "is_helpful": True, "feedback_note": "Very actionable."},
            headers=alice_headers,
        )
        assert rate_res.status_code == 200
        assert rate_res.json()["data"]["average_rating"] == 5.0

        share_res = api_client.post(f"/api/v1/exchange/solutions/{sol_data['id']}/share")
        assert share_res.status_code == 200
        assert share_res.json()["data"]["share_count"] == 1

        # Comment with external URL is held in 'pending' until moderator approves
        c_res = api_client.post(
            f"/api/v1/exchange/solutions/{sol_data['id']}/comments",
            json={"body": "Check https://phishing-check.example.invalid for guidance."},
            headers=alice_headers,
        )
        assert c_res.status_code == 201
        assert c_res.json()["data"]["moderation_status"] == "pending"

        detail_before = api_client.get(f"/api/v1/exchange/solutions/{sol_data['id']}").json()["data"]
        assert all(c["id"] != c_res.json()["data"]["id"] for c in detail_before["comments"])

        mod_res = api_client.post(
            f"/api/v1/exchange/comments/{c_res.json()['data']['id']}/moderate",
            json={"decision": "approve"},
            headers=moderator_token,
        )
        assert mod_res.status_code == 200
        detail_after = api_client.get(f"/api/v1/exchange/solutions/{sol_data['id']}").json()["data"]
        assert any(c["id"] == c_res.json()["data"]["id"] for c in detail_after["comments"])

        # Post-publication correction creates v2 in pending_review, does not mutate live v1 until approved
        corr_res = api_client.post(
            f"/api/v1/exchange/solutions/{sol_data['id']}/corrections",
            json={
                "revision_type": "correction",
                "title": "Updated credential protection guidance (v2)",
                "summary": "Rotate passwords, revoke active sessions, and enable hardware MFA.",
                "recovery_steps": ["Revoke all active OAuth tokens"],
                "prevention_steps": ["Use passkeys"],
                "corrective_actions": [],
                "change_reason": "Added OAuth session revocation step.",
            },
            headers=bob_headers,
        )
        assert corr_res.status_code == 201
        rev_id = corr_res.json()["data"]["revision_id"]

        live_before = api_client.get(f"/api/v1/exchange/solutions/{sol_data['id']}").json()["data"]
        assert live_before["current_version"] == 1

        approve_rev = api_client.post(
            f"/api/v1/exchange/revisions/{rev_id}/review",
            json={"decision": "approve", "review_notes": "Correction verified."},
            headers=moderator_token,
        )
        assert approve_rev.status_code == 200
        live_after = api_client.get(f"/api/v1/exchange/solutions/{sol_data['id']}").json()["data"]
        assert live_after["current_version"] == 2
        assert live_after["title"] == "Updated credential protection guidance (v2)"
        assert len(live_after["revisions"]) == 2

        # Organization public attribution endpoint works
        contrib = api_client.get(f"/api/v1/exchange/organizations/{ORG_A}/contributions")
        assert contrib.status_code == 200
        assert contrib.json()["data"]["metrics"]["published_solutions_count"] >= 1

        # Audit records persisted
        conn = psycopg2.connect("host=localhost port=54329 dbname=vsuraksha_api_test user=postgres")
        with conn.cursor() as cur:
            cur.execute(
                "select count(*) from audit.audit_events where resource_id = %s",
                (uuid.UUID(sol_data["id"]),),
            )
            assert cur.fetchone()[0] >= 3
        conn.close()
