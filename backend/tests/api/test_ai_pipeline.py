"""Integration tests for the shared AI intelligence pipeline (non-authoritative triage)."""

import uuid


class TestAiIntelligencePipeline:
    def test_report_submission_triggers_non_authoritative_ai_and_extracts_indicators(
        self, api_client, alice_headers, bob_headers, analyst_token
    ):
        payload = {
            "category": "upi_payment_fraud",
            "title": "Fake KYC update requesting urgent UPI PIN approval",
            "description": (
                "Caller from +91 9876543210 sent https://verify-kyc-fake.example.org/login "
                "and asked to pay support-refund@okaxis immediately."
            ),
            "channel": "phone",
            "region_code": "IN-KA",
            "is_ongoing": "yes",
        }
        create_res = api_client.post("/api/v1/reports", json=payload, headers=alice_headers)
        assert create_res.status_code == 201
        report_data = create_res.json()["data"]
        report_id = report_data["id"]

        # AI never independently verifies or rejects a report
        assert report_data["submission_status"] == "submitted"
        assert report_data["ai_triage"]["classification"] in ("upi_payment_fraud", "payment_scam", "phishing", "impersonation")
        assert 0 <= report_data["ai_triage"]["novelty_score"] <= 100
        assert 0 <= report_data["ai_triage"]["review_priority_score"] <= 100

        # Unrelated user cannot read private AI analysis; ordinary user cannot manually trigger analyze
        denied_read = api_client.get(f"/api/v1/intelligence/reports/{report_id}", headers=bob_headers)
        assert denied_read.status_code in (403, 404)
        denied_trigger = api_client.post(f"/api/v1/intelligence/analyze/{report_id}", headers=alice_headers)
        assert denied_trigger.status_code == 403

        # Security analyst can inspect full explainability, provenance, and extracted indicators
        intel = api_client.get(f"/api/v1/intelligence/reports/{report_id}", headers=analyst_token)
        assert intel.status_code == 200
        results = intel.json()["data"]
        assert len(results) >= 1
        latest = results[0]
        assert latest["explainability"] is not None
        assert latest["provenance"] is not None
        values = [i["normalized_value"] for i in latest["indicators"]]
        assert any("verify-kyc-fake.example.org" in v for v in values)
        assert any("support-refund@okaxis" in v for v in values)

    def test_duplicate_matching_suspicious_signals_and_moderation_decision_compat(
        self, api_client, alice_headers, bob_headers, analyst_token, moderator_token
    ):
        base_report = {
            "category": "phishing",
            "title": "Fake bank KYC SMS link",
            "description": "Received SMS saying account blocked unless opening https://phish-bank-alert.example.net within 1 hour.",
            "channel": "messaging_application",
            "is_ongoing": "yes",
        }
        r1 = api_client.post("/api/v1/reports", json=base_report, headers=alice_headers)
        assert r1.status_code == 201

        # Second semantically identical report triggers duplicate detection
        r2 = api_client.post("/api/v1/reports", json=base_report, headers=bob_headers)
        assert r2.status_code == 201
        r2_id = r2.json()["data"]["id"]

        reanalyze = api_client.post(f"/api/v1/intelligence/analyze/{r2_id}", headers=analyst_token)
        assert reanalyze.status_code == 200
        r2_ai = reanalyze.json()["data"]
        assert r2_ai["duplicate_score"] >= 0.85
        assert len(r2_ai["duplicate_candidates"]) >= 1

        # Suspicious/spam-like report flags signals without auto-rejecting
        suspicious_res = api_client.post(
            "/api/v1/reports",
            json={
                "category": "other",
                "title": "FREE CRYPTO GUARANTEED WIN URGENT CLICK NOW",
                "description": "TEST TEST TEST CLICK NOW 10000000 INR GUARANTEED WIN ACT FAST NOW!!!",
                "channel": "website",
                "is_ongoing": "unsure",
            },
            headers=alice_headers,
        )
        assert suspicious_res.status_code == 201
        susp_data = suspicious_res.json()["data"]
        assert susp_data["submission_status"] == "submitted"
        assert susp_data["ai_triage"]["suspicious_report_score"] > 0

        # Moderation queue & /reports/{id}/decisions compatibility works with all documented states
        queue = api_client.get("/api/v1/moderation/reports", headers=moderator_token)
        assert queue.status_code == 200
        dec = api_client.post(
            f"/api/v1/reports/{r2_id}/decisions",
            json={"decision": "more_information_required", "reason": "Requesting original SMS header screenshot."},
            headers=moderator_token,
        )
        assert dec.status_code == 200
        assert dec.json()["data"]["submission_status"] == "more_information_required"
        verify = api_client.post(
            f"/api/v1/reports/{r2_id}/decisions",
            json={"decision": "verified", "reason": "Confirmed duplicate phishing indicator after human inspection."},
            headers=moderator_token,
        )
        assert verify.status_code == 200
        assert verify.json()["data"]["submission_status"] == "verified"

    def test_evidence_reuse_detected_across_reports(self, api_client, alice_headers, bob_headers, analyst_token):
        import psycopg2

        from tests.api.conftest import API_TEST_DSN

        r1 = api_client.post(
            "/api/v1/reports",
            json={
                "category": "impersonation",
                "title": "Executive impersonation request with screenshot",
                "description": "Impersonator emailed asking for gift cards from spoofed CEO domain.",
                "channel": "email",
                "is_ongoing": "no",
            },
            headers=alice_headers,
        ).json()["data"]["id"]
        r2 = api_client.post(
            "/api/v1/reports",
            json={
                "category": "impersonation",
                "title": "Second impersonation report reusing image hash",
                "description": "Another report containing the exact same screenshot file digest.",
                "channel": "email",
                "is_ongoing": "no",
            },
            headers=bob_headers,
        ).json()["data"]["id"]

        shared_sha = "a" * 64
        conn = psycopg2.connect(API_TEST_DSN)
        conn.autocommit = True
        with conn.cursor() as cur:
            for rep_id in (r1, r2):
                ev_id = uuid.uuid4()
                cur.execute(
                    """
                    insert into network.report_evidence
                        (id, report_id, uploaded_by, bucket_name, object_path,
                         original_filename, media_type, byte_size, sha256_hex)
                    values (%s, %s, %s, 'report-evidence', %s, 'proof.png', 'image/png', 1024, %s)
                    """,
                    (
                        ev_id,
                        rep_id,
                        uuid.UUID("11111111-1111-4111-8111-111111111111"),
                        f"reports/{rep_id}/{ev_id}/proof",
                        shared_sha,
                    ),
                )
        conn.close()

        reanalyze = api_client.post(f"/api/v1/intelligence/analyze/{r2}", headers=analyst_token)
        assert reanalyze.status_code == 200
        data = reanalyze.json()["data"]
        assert data["evidence_reuse_score"] > 0.5
        assert len(data["evidence_reuse_matches"]) >= 1
