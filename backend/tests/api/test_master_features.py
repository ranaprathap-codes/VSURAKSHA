"""Integration and unit tests for V-SURAKSHA Master Build enhancements.

Covers:
- Real-database India 3D Threat Map aggregation (zero fabricated data)
- Intelligence Threat Graph (public vs analyst RBAC projection)
- Hybrid AI Gateway status, PII scrubbing & fallback provenance
- Cyber Lab dual execution capabilities & container isolation sandbox-check
- Simulation Control Room team modes & CTF flag verification
- Transactional Outbox -> Notification worker + Admin worker controls
"""

from app.services.ai_gateway import enrich_with_hybrid_ai, scrub_pii
from app.services.worker import process_outbox_once
from tests.api.test_modules_api import _make_admin_headers


class TestIndiaMapAndThreatGraph:
    def test_india_map_aggregates_only_verified_public_reports_and_honors_filters(
        self, api_client, alice_headers, moderator_token
    ):
        # Baseline call succeeds and strictly marks data as non-synthetic
        base = api_client.get("/api/v1/threats/map?days=30")
        assert base.status_code == 200
        bdata = base.json()["data"]
        assert bdata["is_synthetic"] is False
        assert len(bdata["regions"]) == 36
        mh_before = next(r for r in bdata["regions"] if r["region_code"] == "IN-MH")

        # Create a private/unverified report in IN-MH: must NOT increment public map count
        r_res = api_client.post(
            "/api/v1/reports",
            json={
                "category": "upi_payment_fraud",
                "title": "Fake Mumbai electricity refund collect link",
                "description": "Caller requested approval of Rs 4999 UPI collect from refund@okhdfcbank in Maharashtra.",
                "channel": "phone",
                "region_code": "IN-MH",
                "is_ongoing": "yes",
            },
            headers=alice_headers,
        )
        assert r_res.status_code == 201
        report_id = r_res.json()["data"]["id"]

        mid = api_client.get("/api/v1/threats/map?days=30").json()["data"]
        mh_mid = next(r for r in mid["regions"] if r["region_code"] == "IN-MH")
        assert mh_mid["verified_report_count"] == mh_before["verified_report_count"]

        # Verify + publish sanitized report via moderator decision endpoints
        verify_res = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/verify",
            json={"reason_code": "EVIDENCE_OK", "review_notes": "Verified UPI collect lure."},
            headers=moderator_token,
        )
        assert verify_res.status_code == 200
        pub_res = api_client.post(
            f"/api/v1/reviewer/reports/{report_id}/publication",
            json={"approve": True, "reason_code": "SANITIZED_OK"},
            headers=moderator_token,
        )
        assert pub_res.status_code == 200

        after = api_client.get("/api/v1/threats/map?days=30&category=upi_payment_fraud").json()["data"]
        mh_after = next(r for r in after["regions"] if r["region_code"] == "IN-MH")
        assert mh_after["verified_report_count"] >= mh_before["verified_report_count"] + 1
        assert after["is_synthetic"] is False

    def test_intelligence_graph_rbac_projection(
        self, api_client, alice_headers, analyst_token
    ):
        api_client.post(
            "/api/v1/reports",
            json={
                "category": "phishing",
                "title": "Fake PAN verification SMS portal",
                "description": "SMS sent https://pan-verify-fake.example.in asking for bank login.",
                "channel": "sms",
                "region_code": "IN-DL",
            },
            headers=alice_headers,
        )

        # Unauthenticated/public graph omits private report & raw indicator nodes
        pub = api_client.get("/api/v1/intelligence/graph")
        assert pub.status_code == 200
        pdata = pub.json()["data"]
        assert pdata["meta"]["staff_enriched"] is False
        assert all(n["kind"] in ("threat", "campaign", "organization") for n in pdata["nodes"])

        # Analyst graph includes private report & extracted indicator nodes
        staff = api_client.get("/api/v1/intelligence/graph", headers=analyst_token)
        assert staff.status_code == 200
        sdata = staff.json()["data"]
        assert sdata["meta"]["staff_enriched"] is True
        kinds = {n["kind"] for n in sdata["nodes"]}
        assert "report" in kinds or "indicator" in kinds


class TestHybridAiGateway:
    def test_pii_scrubbing_and_offline_fallback(self, api_client, analyst_token):
        scrubbed = scrub_pii("Victim victim@example.org phone +91 9876543210 PAN ABCDE1234F card 1234-5678-9012-3456")
        assert "victim@example.org" not in scrubbed
        assert "9876543210" not in scrubbed
        assert "ABCDE1234F" not in scrubbed
        assert "[REDACTED_EMAIL]" in scrubbed
        assert "[REDACTED_PHONE]" in scrubbed
        assert "[REDACTED_PAN]" in scrubbed
        assert "[REDACTED_CARD]" in scrubbed

        res = enrich_with_hybrid_ai(
            category="upi_payment_fraud",
            title="Urgent UPI PIN",
            description="Called from +91 9876543210",
            local_summary="Local rule triage summary",
        )
        assert res["gateway_mode"] in ("hybrid_external", "local_only", "local_fallback")
        assert res["pii_scrubbed"] is True
        assert isinstance(res["recommended_checks"], list) and len(res["recommended_checks"]) >= 1

        gw = api_client.get("/api/v1/intelligence/gateway-status", headers=analyst_token)
        assert gw.status_code == 200
        assert "mode" in gw.json()["data"]
        assert gw.json()["data"]["privacy_pii_scrubbing"] is True


class TestLabSandboxSimulationFlagsAndWorker:
    def test_lab_capabilities_sandbox_check_and_simulation_ctf_flags(
        self, api_client, alice_headers, bob_headers
    ):
        caps = api_client.get("/api/v1/lab/capabilities")
        assert caps.status_code == 200
        assert caps.json()["data"]["browser_mode_available"] is True
        assert "hardening" in caps.json()["data"]

        scenarios = api_client.get("/api/v1/simulations/scenarios").json()["data"]
        sc_id = scenarios[0]["id"]

        run_res = api_client.post(
            "/api/v1/simulations/runs",
            json={"scenario_id": sc_id, "team_mode": "purple"},
            headers=alice_headers,
        )
        assert run_res.status_code == 201
        run_id = run_res.json()["data"]["id"]

        # Bob cannot trigger sandbox check or submit flags on Alice's isolated run
        assert api_client.post(f"/api/v1/lab/runs/{run_id}/sandbox-check", headers=bob_headers).status_code == 403
        assert (
            api_client.post(
                f"/api/v1/simulations/runs/{run_id}/flags",
                json={"objective_id": "obj-1", "flag": "VSK{TEST_FLAG}"},
                headers=bob_headers,
            ).status_code
            == 403
        )

        # Alice runs isolated sandbox check (honest docker_cli/daemon telemetry or browser fallback)
        sb = api_client.post(f"/api/v1/lab/runs/{run_id}/sandbox-check", headers=alice_headers)
        assert sb.status_code == 200
        assert sb.json()["data"]["executed_in"] in ("isolated_container", "browser_isolation_fallback")

        # Invalid flag rejected; valid VSK{...} flag accepted
        bad_flag = api_client.post(
            f"/api/v1/simulations/runs/{run_id}/flags",
            json={"objective_id": "obj-1", "flag": "WRONG_FLAG"},
            headers=alice_headers,
        )
        assert bad_flag.status_code == 200
        assert bad_flag.json()["data"]["accepted"] is False
        assert bad_flag.json()["data"]["points"] == 0

        good_flag = api_client.post(
            f"/api/v1/simulations/runs/{run_id}/flags",
            json={"objective_id": "obj-1", "flag": "VSK{CONTAINED_SMS_LURE}"},
            headers=alice_headers,
        )
        assert good_flag.status_code == 200
        assert good_flag.json()["data"]["accepted"] is True
        assert good_flag.json()["data"]["points"] == 25

    def test_admin_outbox_worker_status_and_drain(self, api_client, alice_headers):
        admin_headers = _make_admin_headers()

        # Forbidden for ordinary user
        assert api_client.get("/api/v1/admin/workers/status", headers=alice_headers).status_code == 403
        assert api_client.post("/api/v1/admin/workers/outbox/run", json={"limit": 20}, headers=alice_headers).status_code == 403

        # Admin checks worker telemetry & triggers outbox drain
        status_res = api_client.get("/api/v1/admin/workers/status", headers=admin_headers)
        assert status_res.status_code == 200
        assert "outbox_counts" in status_res.json()["data"]
        assert "background_worker_enabled" in status_res.json()["data"]

        run_res = api_client.post("/api/v1/admin/workers/outbox/run", json={"limit": 25}, headers=admin_headers)
        assert run_res.status_code == 200
        assert "processed" in run_res.json()["data"]
        assert isinstance(process_outbox_once(limit=5), dict)
