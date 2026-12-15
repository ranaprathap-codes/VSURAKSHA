"""Integration tests for Verification, Disclosure, Enterprise, Assurance & Admin modules."""

import hashlib
import uuid

import psycopg2

from tests.api.conftest import API_TEST_DSN, make_token


def _make_admin_headers():
    admin_id = uuid.UUID("55555555-5555-4555-8555-555555555555")
    conn = psycopg2.connect(API_TEST_DSN)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "insert into auth.users (id, email) values (%s, 'admin@example.test') on conflict (id) do nothing",
            (admin_id,),
        )
        cur.execute(
            "insert into identity.profiles (id, display_name, username) values (%s, 'Platform Admin', 'platformadmin') on conflict (id) do nothing",
            (admin_id,),
        )
        cur.execute(
            "insert into identity.user_roles (user_id, role_id) select %s, id from identity.roles where role_key = 'platform_admin' on conflict do nothing",
            (admin_id,),
        )
    conn.close()
    return {"Authorization": f"Bearer {make_token(admin_id)}"}


class TestEnterpriseAndAssuranceEndToEnd:
    def test_enterprise_tenant_isolation_and_vsec_certification_consent(
        self, api_client, alice_headers, bob_headers, analyst_token
    ):
        admin_headers = _make_admin_headers()

        # 1. Alice creates Enterprise organization & invites Bob later
        org_res = api_client.post(
            "/api/v1/enterprise/organizations",
            json={
                "legal_name": "Suraksha FinTech Pvt Ltd",
                "display_name": "SurakshaPay",
                "country_code": "IN",
                "website": "https://surakshapay.example.org",
            },
            headers=alice_headers,
        )
        assert org_res.status_code == 201
        org_id = org_res.json()["data"]["id"]

        # Admin verifies the organization
        ver_org = api_client.patch(
            f"/api/v1/admin/organizations/{org_id}/verify",
            json={"verification_status": "verified"},
            headers=admin_headers,
        )
        assert ver_org.status_code == 200
        assert ver_org.json()["data"]["organization_status"] == "verified"

        # 2. Private internal incidents are strictly tenant-isolated
        inc_res = api_client.post(
            f"/api/v1/enterprise/organizations/{org_id}/incidents",
            json={
                "title": "Internal phishing attempt on finance desk",
                "description": "SPF-failing spoofed wire transfer request intercepted by gateway.",
                "incident_category": "phishing",
                "severity": "high",
            },
            headers=alice_headers,
        )
        assert inc_res.status_code == 201
        bob_denied = api_client.get(f"/api/v1/enterprise/organizations/{org_id}/incidents", headers=bob_headers)
        assert bob_denied.status_code == 403

        # Analytics & settings
        set_put = api_client.put(
            f"/api/v1/enterprise/organizations/{org_id}/settings/alert_routing",
            json={"setting_value": {"slack": False, "escalation_hours": 4}},
            headers=alice_headers,
        )
        assert set_put.status_code == 200
        analytics = api_client.get(f"/api/v1/enterprise/organizations/{org_id}/analytics", headers=alice_headers)
        assert analytics.status_code == 200
        assert analytics.json()["data"]["incidents_by_status"]["open"] >= 1

        # 3. Invite Bob and accept
        inv = api_client.post(
            f"/api/v1/enterprise/organizations/{org_id}/invites",
            json={"invited_email": "bob@example.test", "membership_role": "analyst"},
            headers=alice_headers,
        )
        assert inv.status_code == 201
        inv_token = inv.json()["data"]["invite_token"]
        acc = api_client.post(
            "/api/v1/enterprise/invites/accept",
            json={"invite_token": inv_token},
            headers=bob_headers,
        )
        assert acc.status_code == 200
        assert acc.json()["data"]["membership_role"] == "analyst"

        # 4. Assurance workflow: request assessment -> approve scope -> register mTLS agent ->
        #    issue signed offline package -> ingest result envelope -> nonce replay guard ->
        #    V-SEC weighted scoring -> independent review -> human certification -> explicit consent!
        assess = api_client.post(
            "/api/v1/assurance/assessments",
            json={
                "organization_id": org_id,
                "product_name": "SurakshaPay Mobile Banking",
                "scope_description": "Full V-SEC 1.0 evaluation for payment gateway and mobile API.",
                "authorized_assets": ["https://api.surakshapay.example.org"],
            },
            headers=alice_headers,
        )
        assert assess.status_code == 201
        assess_id = assess.json()["data"]["id"]

        scope_app = api_client.post(f"/api/v1/assurance/assessments/{assess_id}/approve-scope", headers=analyst_token)
        assert scope_app.status_code == 200

        fp = hashlib.sha256(b"agent-client-cert").hexdigest()
        agent_res = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/agents",
            json={
                "agent_identifier": f"agent-suraksha-{uuid.uuid4().hex[:8]}",
                "transport_mode": "outbound_mtls",
                "mtls_fingerprint_sha256": fp,
            },
            headers=alice_headers,
        )
        assert agent_res.status_code == 201
        agent_id = agent_res.json()["data"]["id"]

        hb = api_client.post(
            f"/api/v1/assurance/agents/{agent_id}/heartbeat",
            headers={**alice_headers, "X-Agent-mTLS-Fingerprint": fp},
        )
        assert hb.status_code == 200

        pkg_res = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/packages",
            json={"package_version": "1.0.0", "valid_hours": 48},
            headers=alice_headers,
        )
        assert pkg_res.status_code == 201
        pkg_id = pkg_res.json()["data"]["id"]
        pkg_digest = pkg_res.json()["data"]["package_digest"]

        # Signed envelope submission with V-SEC 25/20/15/15/15/10 criteria metrics
        metrics_payload = [
            {"criterion_code": "AUTH_ACCESS", "metric_name": "mfa_resilience", "metric_value": 9.0},
            {"criterion_code": "FRAUD_CONTROLS", "metric_name": "velocity_blocks", "metric_value": 8.5},
            {"criterion_code": "DATA_PROTECTION", "metric_name": "pii_masking", "metric_value": 8.0},
            {"criterion_code": "API_SECURITY", "metric_name": "tls_pinning", "metric_value": 8.0},
            {"criterion_code": "MONITORING", "metric_name": "siem_latency", "metric_value": 7.5},
            {"criterion_code": "INCIDENT_RESP", "metric_name": "runbook_drill", "metric_value": 8.0},
        ]
        res_env = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/results",
            json={
                "agent_id": agent_id,
                "scenario_package_id": pkg_id,
                "nonce": f"nonce-{uuid.uuid4().hex}",
                "sequence_number": 1,
                "package_digest": pkg_digest,
                "metrics": metrics_payload,
            },
            headers=alice_headers,
        )
        assert res_env.status_code == 201
        snap = res_env.json()["data"]["score_snapshot"]
        assert 8.0 <= snap["score"] <= 8.5
        assert snap["score_band"] == "strong"

        # Nonce replay MUST fail cleanly with 409
        replay_nonce = f"nonce-replay-{uuid.uuid4().hex[:8]}"
        first_ok = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/results",
            json={
                "agent_id": agent_id,
                "scenario_package_id": pkg_id,
                "nonce": replay_nonce,
                "sequence_number": 2,
                "package_digest": pkg_digest,
                "metrics": metrics_payload,
            },
            headers=alice_headers,
        )
        assert first_ok.status_code == 201
        replay_bad = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/results",
            json={
                "agent_id": agent_id,
                "scenario_package_id": pkg_id,
                "nonce": replay_nonce,
                "sequence_number": 3,
                "package_digest": pkg_digest,
                "metrics": metrics_payload,
            },
            headers=alice_headers,
        )
        assert replay_bad.status_code == 409

        # Independent review + human certification
        rev = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/reviews",
            json={
                "review_type": "independent",
                "decision": "approve",
                "notes": "Evidence verified independently without conflicts.",
                "conflicts_declared": False,
            },
            headers=analyst_token,
        )
        assert rev.status_code == 201

        cert = api_client.post(
            f"/api/v1/assurance/assessments/{assess_id}/certify",
            json={
                "decision": "approve",
                "decision_reason": "All mandatory V-SEC criteria exceed minimum thresholds.",
                "scope_summary": "SurakshaPay Mobile Banking v1.0 payment and authentication perimeter.",
            },
            headers=admin_headers,
        )
        assert cert.status_code == 201
        cert_ref = cert.json()["data"]["certification"]["certification_reference"]
        assert cert_ref.startswith("VSC-")

        # Without consent, public verifier MUST NOT expose certificate
        unconsented = api_client.get(f"/api/v1/certifications/{cert_ref}")
        assert unconsented.status_code == 404

        # Organization grants explicit consent -> visible publicly
        consent = api_client.patch(
            f"/api/v1/assurance/assessments/{assess_id}/consent",
            json={"status": "published", "publication_scope": {"show_score": True, "show_band": True}},
            headers=alice_headers,
        )
        assert consent.status_code == 200
        public_cert = api_client.get(f"/api/v1/certifications/{cert_ref}")
        assert public_cert.status_code == 200
        assert public_cert.json()["data"]["certification_reference"] == cert_ref

        # Withdrawing consent hides public certificate again
        withdraw = api_client.patch(
            f"/api/v1/assurance/assessments/{assess_id}/consent",
            json={"status": "withdrawn"},
            headers=alice_headers,
        )
        assert withdraw.status_code == 200
        after_withdraw = api_client.get(f"/api/v1/certifications/{cert_ref}")
        assert after_withdraw.status_code == 404


class TestVerificationDisclosureAndAdmin:
    def test_disclosure_lifecycle_sources_referrals_and_admin_ops(
        self, api_client, alice_headers, bob_headers, moderator_token, analyst_token
    ):
        admin_headers = _make_admin_headers()

        # Coordinated vulnerability disclosure: submit -> triage -> remediate -> retest -> publish decision
        disc = api_client.post(
            "/api/v1/disclosures",
            json={
                "title": "IDOR on mock enterprise webhook endpoint",
                "description": "Detailed reproduction steps demonstrating unauthenticated access to webhook secret metadata.",
                "severity": "high",
                "assets": [{"asset_identifier": "https://hooks.example.org", "asset_type": "api"}],
            },
            headers=alice_headers,
        )
        assert disc.status_code == 201
        disc_id = disc.json()["data"]["id"]

        # Bob cannot read Alice's private disclosure
        assert api_client.get(f"/api/v1/disclosures/{disc_id}", headers=bob_headers).status_code == 403

        # Triage -> Remediate -> Retest -> Approval
        triage = api_client.post(
            f"/api/v1/disclosures/{disc_id}/triage",
            json={"decision": "accepted", "severity_assessment": "high", "notes": "Reproduced cleanly."},
            headers=analyst_token,
        )
        assert triage.status_code == 200

        rem = api_client.post(
            f"/api/v1/disclosures/{disc_id}/remediate",
            json={"status": "fixed", "remediation_summary": "Enforced tenant ownership check."},
            headers=admin_headers,
        )
        assert rem.status_code == 200

        retest = api_client.post(
            f"/api/v1/disclosures/{disc_id}/retest",
            json={"result": "pass", "notes": "Confirmed 403 returned across tenants."},
            headers=analyst_token,
        )
        assert retest.status_code == 200

        # Trusted sources + referrals
        src = api_client.post(
            "/api/v1/verification/sources",
            json={
                "source_name": "CERT-In Official Advisories",
                "source_type": "official",
                "source_url": "https://www.cert-in.org.in/",
            },
            headers=moderator_token,
        )
        assert src.status_code == 201
        src_id = src.json()["data"]["id"]
        assert (
            api_client.patch(
                f"/api/v1/verification/sources/{src_id}",
                json={"verification_status": "approved"},
                headers=moderator_token,
            ).status_code
            == 200
        )

        # Admin RBAC, AI operations & audit CSV export
        sys_res = api_client.get("/api/v1/admin/system", headers=admin_headers)
        assert sys_res.status_code == 200
        assert sys_res.json()["data"]["users"] >= 3

        ai_ops = api_client.get("/api/v1/admin/ai/operations", headers=admin_headers)
        assert ai_ops.status_code == 200

        audit_csv = api_client.get("/api/v1/admin/audit/export?format=csv", headers=admin_headers)
        assert audit_csv.status_code == 200
        assert "actor_user_id" in audit_csv.text
