"""API tests: authentication, report lifecycle, moderation, publication, threats."""

import uuid

import psycopg2

from tests.api.conftest import ALICE

VALID_REPORT = {
    "category": "upi_payment_fraud",
    "title": "API test report title",
    "description": "A description long enough to pass validation checks.",
    "channel": "messaging_application",
}


class TestAuthentication:
    def test_missing_token_rejected(self, api_client):
        response = api_client.get("/api/v1/reports/mine")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"

    def test_garbage_token_rejected(self, api_client):
        response = api_client.get(
            "/api/v1/me", headers={"Authorization": "Bearer not-a-jwt"}
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "INVALID_TOKEN"

    def test_wrong_issuer_rejected(self, api_client):
        import time

        import jwt as pyjwt

        from tests.api.conftest import TEST_JWT_SECRET
        token = pyjwt.encode(
            {"sub": str(ALICE), "role": "authenticated", "exp": int(time.time()) + 600,
             "iss": "https://evil.example.invalid/", "aud": "authenticated"},
            TEST_JWT_SECRET, algorithm="HS256",
        )
        response = api_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401

    def test_expired_token_rejected(self, api_client):
        import time

        import jwt as pyjwt

        from tests.api.conftest import TEST_JWT_SECRET
        token = pyjwt.encode(
            {"sub": str(ALICE), "role": "authenticated", "exp": int(time.time()) - 10,
             "iss": "https://test-issuer.example.invalid/auth/v1", "aud": "authenticated"},
            TEST_JWT_SECRET, algorithm="HS256",
        )
        response = api_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401

    def test_valid_token_returns_profile(self, api_client, alice_headers):
        response = api_client.get("/api/v1/me", headers=alice_headers)
        assert response.status_code == 200
        body = response.json()["data"]
        assert body["id"] == str(ALICE)
        assert "report.create" in body["permissions"]


class TestReportLifecycle:
    def test_create_report(self, api_client, alice_headers):
        response = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        assert response.status_code == 201
        data = response.json()["data"]
        assert data["submission_status"] == "submitted"
        assert data["visibility"] == "private"

    def test_create_report_idempotent_retry(self, api_client, alice_headers):
        headers = {**alice_headers, "Idempotency-Key": "idem-key-0001"}
        first = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=headers)
        assert first.status_code == 201
        second = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=headers)
        assert second.status_code == 201
        assert second.json()["data"].get("replayed") is True
        assert second.json()["data"]["id"] == first.json()["data"]["id"]

    def test_idempotency_key_reuse_with_different_payload_conflicts(self, api_client, alice_headers):
        headers = {**alice_headers, "Idempotency-Key": "idem-key-0002"}
        first = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=headers)
        assert first.status_code == 201
        different = {**VALID_REPORT, "title": "Different title entirely"}
        second = api_client.post("/api/v1/reports", json=different, headers=headers)
        assert second.status_code == 409
        assert second.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"

    def test_invalid_category_rejected(self, api_client, alice_headers):
        response = api_client.post(
            "/api/v1/reports",
            json={**VALID_REPORT, "category": "not_a_category"},
            headers=alice_headers,
        )
        assert response.status_code == 422

    def test_validation_error_structure(self, api_client, alice_headers):
        response = api_client.post(
            "/api/v1/reports",
            json={**VALID_REPORT, "title": "no"},
            headers=alice_headers,
        )
        assert response.status_code == 422
        body = response.json()
        assert body["error"]["code"] == "VALIDATION_ERROR"
        assert "request_id" in body["meta"]

    def test_my_reports_lists_only_own(self, api_client, alice_headers, bob_headers):
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]

        mine = api_client.get("/api/v1/reports/mine", headers=alice_headers)
        ids = [r["id"] for r in mine.json()["data"]]
        assert report_id in ids

        theirs = api_client.get("/api/v1/reports/mine", headers=bob_headers)
        assert report_id not in [r["id"] for r in theirs.json()["data"]]

    def test_other_user_cannot_read_private_report(self, api_client, alice_headers, bob_headers):
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]
        response = api_client.get(f"/api/v1/reports/{report_id}", headers=bob_headers)
        # Existence concealed (api-contract §6.2).
        assert response.status_code == 404

    def test_rate_limit_on_reports(self, api_client, alice_headers):
        headers = dict(alice_headers)
        last_status = 201
        for i in range(15):
            headers["Idempotency-Key"] = f"rate-key-{i:04d}-{uuid.uuid4().hex[:6]}"
            payload = {**VALID_REPORT, "title": f"Rate limit test {i:02d} t"}
            response = api_client.post("/api/v1/reports", json=payload, headers=headers)
            last_status = response.status_code
            if last_status == 429:
                break
        assert last_status == 429


class TestModerationWorkflow:
    def test_reviewer_sees_queue_not_own_reports(self, api_client, alice_headers, moderator_token):
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]

        verify = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/verify",
            json={"reason_code": "EVIDENCE_OK"},
            headers=moderator_token,
        )
        assert verify.status_code == 200
        # After verification the case is closed → queue should not re-list it.
        queue = api_client.get("/api/v1/reviewer/queue", headers=moderator_token).json()["data"]
        assert report_id not in [c["report_id"] for c in queue]

        # Moderator's own reports never enter their queue (conflict of interest).
        own = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=moderator_token)
        own_id = own.json()["data"]["id"]
        queue2 = api_client.get("/api/v1/reviewer/queue", headers=moderator_token).json()["data"]
        assert own_id not in [c["report_id"] for c in queue2]

    def test_non_reviewer_cannot_access_queue(self, api_client, alice_headers):
        response = api_client.get("/api/v1/reviewer/queue", headers=alice_headers)
        assert response.status_code == 403

    def test_reviewer_cannot_verify_own_report(self, api_client, moderator_token):
        own = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=moderator_token)
        own_id = own.json()["data"]["id"]
        response = api_client.post(
            f"/api/v1/reviewer/reports/{own_id}/verify",
            json={"reason_code": "SELF_DEAL"},
            headers=moderator_token,
        )
        assert response.status_code == 403

    def test_full_verification_and_publication(self, api_client, alice_headers, moderator_token, analyst_token):
        """Complete loop: submit → verify → publish → visible to reviewer scope."""
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]

        verify = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/verify",
            json={"reason_code": "EVIDENCE_OK", "review_notes": "Checks out."},
            headers=moderator_token,
        )
        assert verify.status_code == 200, verify.text
        assert verify.json()["data"]["submission_status"] == "verified"

        # Publication is a separate decision requiring report.publish.
        pub = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/publication",
            json={"approve": True, "reason_code": "SANITIZED_OK"},
            headers=moderator_token,
        )
        assert pub.status_code == 200, pub.text
        assert pub.json()["data"]["published"] is True

        detail = api_client.get(f"/api/v1/reports/{report_id}", headers=analyst_token)
        assert detail.status_code == 200
        assert detail.json()["data"]["visibility"] == "public_sanitized"

    def test_publication_requires_verified_state(self, api_client, alice_headers, moderator_token):
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]
        pub = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/publication",
            json={"approve": True, "reason_code": "TOO_EARLY"},
            headers=moderator_token,
        )
        assert pub.status_code == 409
        assert pub.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    def test_verification_blocked_for_non_reviewer(self, api_client, alice_headers, bob_headers):
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]
        response = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/verify",
            json={"reason_code": "TRY"},
            headers=bob_headers,
        )
        assert response.status_code == 403

    def test_invalid_transition_rejected(self, api_client, alice_headers, moderator_token):
        """Re-verifying an already-verified report is rejected (canonical-register §1.1)."""
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]
        first = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/verify",
            json={"reason_code": "OKAY"},
            headers=moderator_token,
        )
        assert first.status_code == 200
        decision = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/verify",
            json={"reason_code": "AGAIN"},
            headers=moderator_token,
        )
        assert decision.status_code == 409
        assert decision.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


class TestPublicThreats:
    def test_anon_sees_only_verified_public(self, api_client):
        response = api_client.get("/api/v1/threats")
        assert response.status_code == 200
        data = response.json()["data"]
        assert all(t["verification_status"] in ("verified", "resolved") for t in data)
        assert len(data) >= 1  # seed demo threat

    def test_threat_detail(self, api_client):
        feed = api_client.get("/api/v1/threats").json()["data"]
        ref = feed[0]["threat_ref"]
        detail = api_client.get(f"/api/v1/threats/{ref}")
        assert detail.status_code == 200
        assert detail.json()["data"]["threat_ref"] == ref

    def test_private_threat_not_listed(self, api_client):
        conn = psycopg2.connect("host=localhost port=54329 dbname=vsuraksha_api_test user=postgres")
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                "insert into network.threats (title, summary, threat_type)"
                " values ('Hidden threat title', 'A summary long enough here.', 'phishing')"
            )
        conn.close()
        feed = api_client.get("/api/v1/threats").json()["data"]
        assert all(t["title"] != "Hidden threat title" for t in feed)


class TestAuditTrail:
    def test_sensitive_actions_audited(self, api_client, alice_headers):
        created = api_client.post("/api/v1/reports", json=VALID_REPORT, headers=alice_headers)
        report_id = created.json()["data"]["id"]
        conn = psycopg2.connect("host=localhost port=54329 dbname=vsuraksha_api_test user=postgres")
        with conn.cursor() as cur:
            cur.execute(
                "select count(*) from audit.audit_events where resource_id = %s"
                " and action = 'report.submitted'",
                (uuid.UUID(report_id),),
            )
            assert cur.fetchone()[0] == 1
            cur.execute(
                "select count(*) from audit.transactional_outbox where aggregate_id = %s"
                " and event_type = 'report.submitted'",
                (uuid.UUID(report_id),),
            )
            assert cur.fetchone()[0] == 1
        conn.close()


