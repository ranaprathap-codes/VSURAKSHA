"""Migration application, schema inventory and data-integrity tests (DOC-13 §18.1/§23.3)."""

import uuid

import psycopg2
import pytest
from conftest import ALICE, BOB, ORG_A, ORG_B, actor

EXPECTED_SCHEMAS = {
    "shared", "identity", "enterprise", "network", "intelligence", "verification",
    "disclosure", "awareness", "lab", "assurance", "audit",
}

EXPECTED_TABLES = {
    "identity": ["profiles", "roles", "permissions", "role_permissions", "user_roles"],
    "enterprise": ["organizations", "internal_incidents", "organization_members",
                   "organization_invites", "enterprise_settings"],
    "network": ["reports", "report_evidence", "comments", "threats", "incidents",
                "campaigns", "report_threat_links", "incident_threat_links",
                "incident_report_links", "threat_campaign_links"],
    "intelligence": ["intelligence_sources", "analysis_jobs", "analysis_results",
                     "indicators", "indicator_observations", "threat_relationships"],
    "verification": ["review_cases", "review_decisions", "appeals", "trusted_sources",
                     "authority_referrals"],
    "disclosure": ["disclosure_reports", "disclosure_evidence", "disclosure_assets",
                   "disclosure_triage_events", "disclosure_assignments",
                   "disclosure_communications", "disclosure_remediation_events",
                   "disclosure_retests", "disclosure_publication_approvals"],
    "awareness": ["articles", "quizzes", "questions", "question_options",
                  "quiz_attempts", "quiz_attempt_answers", "token_ledger", "badges",
                  "user_badges", "leaderboard_periods", "leaderboard_entries",
                  "reward_catalog", "reward_claims", "reward_fulfillment"],
    "lab": ["scenarios", "simulation_runs", "simulation_nodes", "simulation_edges",
            "simulation_events", "simulation_commands", "simulation_snapshots",
            "simulation_results", "simulation_metrics"],
    "assurance": ["assessment_profiles", "methodology_versions", "assessment_criteria",
                  "assessments", "assessment_scopes", "assessment_agents",
                  "scenario_packages", "assessment_runs", "result_envelopes",
                  "assessment_metrics", "score_snapshots", "assessment_reports",
                  "assessment_reviews", "certification_decisions",
                  "publication_consents", "certifications", "certification_events"],
    "audit": ["audit_events", "transactional_outbox"],
}


def test_all_documented_schemas_exist(migrated_db):
    with migrated_db.cursor() as cur:
        cur.execute("select nspname from pg_namespace")
        schemas = {row[0] for row in cur.fetchall()}
    assert EXPECTED_SCHEMAS <= schemas


def test_all_documented_tables_exist(migrated_db):
    with migrated_db.cursor() as cur:
        for schema, tables in EXPECTED_TABLES.items():
            cur.execute(
                "select tablename from pg_tables where schemaname = %s", (schema,)
            )
            found = {row[0] for row in cur.fetchall()}
            missing = set(tables) - found
            assert not missing, f"{schema} missing tables: {missing}"


def test_rls_enabled_on_sensitive_tables(migrated_db):
    """Every table holding protected user/tenant/security data must have RLS on."""
    protected = [
        ("identity", "profiles"), ("identity", "user_roles"),
        ("enterprise", "organizations"), ("enterprise", "internal_incidents"),
        ("enterprise", "organization_members"),
        ("network", "reports"), ("network", "report_evidence"), ("network", "threats"),
        ("intelligence", "indicators"), ("verification", "review_cases"),
        ("disclosure", "disclosure_reports"), ("awareness", "token_ledger"),
        ("awareness", "quiz_attempts"), ("lab", "simulation_runs"),
        ("lab", "simulation_events"), ("assurance", "assessments"),
        ("assurance", "score_snapshots"), ("audit", "audit_events"),
        ("audit", "transactional_outbox"), ("storage", "objects"),
    ]
    with migrated_db.cursor() as cur:
        for schema, table in protected:
            cur.execute(
                "select relrowsecurity from pg_class c join pg_namespace n on n.oid = c.relnamespace"
                " where n.nspname = %s and c.relname = %s",
                (schema, table),
            )
            row = cur.fetchone()
            assert row is not None, f"{schema}.{table} does not exist"
            assert row[0] is True, f"RLS not enabled on {schema}.{table}"


def test_taxonomy_reference_seeded(migrated_db):
    with migrated_db.cursor() as cur:
        cur.execute("select count(*) from shared.categories where taxonomy_version = 1")
        assert cur.fetchone()[0] == 12


def test_seed_demo_data_present(migrated_db):
    with migrated_db.cursor() as cur:
        cur.execute("select submission_status, visibility from network.reports where id = %s",
                    (uuid.UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc"),))
        assert cur.fetchone() == ("submitted", "private")
        cur.execute(
            "select publication_status, verification_status from network.threats where id = %s",
            (uuid.UUID("dddddddd-dddd-4ddd-8ddd-dddddddddddd"),),
        )
        assert cur.fetchone() == ("public", "verified")


class TestIntegrityConstraints:
    def test_invalid_report_category_rejected(self, db):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into network.reports (reporter_user_id, category, title, description)"
                    " values (%s, 'not_a_category', 'Valid title here', 'A long enough description.')",
                    (ALICE,),
                )

    def test_published_report_requires_public_visibility(self, db):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into network.reports (reporter_user_id, category, title, description,"
                    " visibility, published_at) values (%s, 'phishing', 'Valid title here',"
                    " 'A long enough description.', 'private', now())",
                    (ALICE,),
                )

    def test_duplicate_membership_rejected(self, db):
        with pytest.raises(psycopg2.errors.UniqueViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into enterprise.organization_members"
                    " (organization_id, user_id, membership_role, membership_status, joined_at)"
                    " values (%s, %s, 'analyst', 'active', now())",
                    (ORG_A, ALICE),  # ALICE is already owner of ORG_A via seed
                )

    def test_evidence_object_path_pattern_enforced(self, db):
        report = str(uuid.uuid4())
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.reports (id, reporter_user_id, category, title, description)"
                " values (%s, %s, 'phishing', 'Valid title here', 'A long enough description.')",
                (uuid.UUID(report), ALICE),
            )
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into network.report_evidence"
                    " (report_id, object_path, media_type, byte_size)"
                    " values (%s, 'reports/../etc/passwd', 'image/png', 10)",
                    (uuid.UUID(report),),
                )

    def test_evidence_sha256_pattern_enforced(self, db):
        report = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.reports (id, reporter_user_id, category, title, description)"
                " values (%s, %s, 'phishing', 'Valid title here', 'A long enough description.')",
                (report, ALICE),
            )
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into network.report_evidence"
                    " (report_id, object_path, media_type, byte_size, sha256_hex)"
                    " values (%s, %s, 'image/png', 10, 'nothex')",
                    (report, f"reports/{report}/{uuid.uuid4()}/obj1"),
                )

    def test_token_ledger_rejects_zero_amount(self, db):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into awareness.token_ledger"
                    " (user_id, entry_type, amount, source_type, idempotency_key)"
                    " values (%s, 'earn', 0, 'admin_adjustment', %s)",
                    (ALICE, f"test-{uuid.uuid4()}"),
                )

    def test_token_ledger_idempotency_key_unique(self, db):
        key = f"test-{uuid.uuid4()}"
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into awareness.token_ledger"
                " (user_id, entry_type, amount, source_type, source_id, idempotency_key)"
                " values (%s, 'earn', 10, 'quiz_attempt', %s, %s)",
                (ALICE, uuid.UUID("ffffffff-ffff-4fff-8fff-ffffffffffff"), key),
            )
        with pytest.raises(psycopg2.errors.UniqueViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into awareness.token_ledger"
                    " (user_id, entry_type, amount, source_type, source_id, idempotency_key)"
                    " values (%s, 'earn', 10, 'quiz_attempt', %s, %s)",
                    (ALICE, uuid.UUID("ffffffff-ffff-4fff-8fff-ffffffffffff"), key),
                )

    def test_quiz_answer_option_must_belong_to_question(self, db):
        quiz = uuid.uuid4()
        attempt = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into awareness.quizzes (id, article_id, title, status)"
                " values (%s, %s, 'Integrity quiz title', 'published')",
                (quiz, uuid.UUID("eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee")),
            )
            cur.execute(
                "insert into awareness.questions (id, quiz_id, question_text) values"
                " (%s, %s, 'Q1 text?')",
                (uuid.UUID("10000000-0000-4000-8000-000000000001"), quiz),
            )
            cur.execute(
                "insert into awareness.questions (id, quiz_id, question_text) values"
                " (%s, %s, 'Q2 text?')",
                (uuid.UUID("10000000-0000-4000-8000-000000000002"), quiz),
            )
            cur.execute(
                "insert into awareness.question_options (id, question_id, option_text, is_correct)"
                " values (%s, %s, 'opt', true)",
                (uuid.UUID("20000000-0000-4000-8000-000000000001"),
                 uuid.UUID("10000000-0000-4000-8000-000000000002")),
            )
            cur.execute(
                "insert into awareness.quiz_attempts (id, quiz_id, user_id, status)"
                " values (%s, %s, %s, 'in_progress')",
                (attempt, quiz, ALICE),
            )
        with pytest.raises(psycopg2.errors.ForeignKeyViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into awareness.quiz_attempt_answers"
                    " (attempt_id, question_id, selected_option_id)"
                    " values (%s, %s, %s)",
                    (attempt,
                     uuid.UUID("10000000-0000-4000-8000-000000000001"),  # Q1
                     uuid.UUID("20000000-0000-4000-8000-000000000001")),  # option of Q2
                )

    def test_threat_numbers_sequential_and_formatted(self, db):
        ids = [uuid.uuid4(), uuid.uuid4()]
        with actor(db, role="service") as cur:
            for tid in ids:
                cur.execute(
                    "insert into network.threats (id, title, summary, threat_type)"
                    " values (%s, 'Threat title ' || %s, 'A summary long enough here.', 'phishing')"
                    " returning threat_number, threat_id",
                    (tid, str(tid)[:6]),
                )
                number, threat_id = cur.fetchone()
                assert threat_id == f"VS-{number:06d}"

    def test_leaderboard_periods_cannot_overlap(self, db):
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into awareness.leaderboard_periods (id, starts_at, ends_at)"
                " values (%s, now() - interval '2 days', now() - interval '1 day')",
                (uuid.uuid4(),),
            )
        with pytest.raises(psycopg2.errors.ExclusionViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into awareness.leaderboard_periods (id, starts_at, ends_at)"
                    " values (%s, now() - interval '36 hours', now())",
                    (uuid.uuid4(),),
                )

    def test_enterprise_run_requires_organization(self, db):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into lab.simulation_runs (scenario_id, scenario_version, run_type,"
                    " organization_id, started_by)"
                    " select id, scenario_version, 'enterprise_defensive', null, null"
                    " from lab.scenarios limit 1",
                )

    def test_updated_at_trigger_maintained(self, db):
        rid = uuid.UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc")
        with actor(db, role="service") as cur:
            cur.execute("select updated_at from network.reports where id = %s", (rid,))
            before = cur.fetchone()[0]
            cur.execute("update network.reports set title = title where id = %s", (rid,))
            cur.execute("select updated_at from network.reports where id = %s", (rid,))
            after = cur.fetchone()[0]
            # clock_timestamp() moves even inside one transaction, so a triggered
            # update must strictly advance updated_at.
            assert after > before
