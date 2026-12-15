"""RLS and integrity tests for Scam Solution Exchange (migration 023)."""

import uuid

import psycopg2
import pytest

from tests.db.conftest import ALICE, BOB, ORG_A, actor

EXCHANGE_TABLES = [
    "exchange_cases",
    "exchange_case_assignments",
    "exchange_timeline_events",
    "organization_responses",
    "scam_solutions",
    "solution_revisions",
    "solution_evidence",
    "solution_comments",
    "solution_ratings",
    "notifications",
]


def test_exchange_tables_exist_and_rls_enabled(migrated_db):
    with migrated_db.cursor() as cur:
        for table in EXCHANGE_TABLES:
            cur.execute(
                "select relrowsecurity from pg_class c"
                " join pg_namespace n on n.oid = c.relnamespace"
                " where n.nspname = 'network' and c.relname = %s",
                (table,),
            )
            row = cur.fetchone()
            assert row is not None, f"network.{table} missing"
            assert row[0] is True, f"RLS disabled on network.{table}"


class TestExchangeIntegrity:
    def test_cannot_publish_unverified_solution(self, db):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into network.scam_solutions"
                    " (category, source_type, solution_type, submitted_by, title, summary,"
                    "  verification_status, publication_status)"
                    " values ('phishing', 'community_suggestion', 'prevention_guide', %s,"
                    "  'Unverified title', 'A summary long enough for check constraint.',"
                    "  'pending_review', 'published')",
                    (ALICE,),
                )

    def test_org_verified_solution_requires_organization_id(self, db):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into network.scam_solutions"
                    " (category, source_type, solution_type, submitted_by, organization_id,"
                    "  title, summary)"
                    " values ('phishing', 'organization_verified', 'recovery_guidance', %s, null,"
                    "  'Org attribution test', 'A summary long enough for check constraint.')",
                    (ALICE,),
                )


class TestExchangeRLS:
    def test_anon_sees_only_published_verified_solutions(self, db):
        priv_id = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.scam_solutions"
                " (id, category, source_type, solution_type, submitted_by, title, summary,"
                "  verification_status, publication_status)"
                " values (%s, 'phishing', 'community_suggestion', 'prevention_guide', %s,"
                "  'Private draft solution', 'A summary long enough for check constraint.',"
                "  'pending_review', 'private')",
                (priv_id, ALICE),
            )
        with actor(db, role="anon") as cur:
            cur.execute("select id from network.scam_solutions where id = %s", (priv_id,))
            assert cur.fetchone() is None
            cur.execute("select count(*) from network.scam_solutions")
            assert cur.fetchone()[0] >= 2  # seeded published demo solutions

    def test_authenticated_cannot_self_verify_or_self_publish_solution(self, db):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, ALICE) as cur:
                cur.execute(
                    "insert into network.scam_solutions"
                    " (category, source_type, solution_type, submitted_by, title, summary,"
                    "  verification_status, publication_status)"
                    " values ('phishing', 'community_suggestion', 'prevention_guide', %s,"
                    "  'Forged verified title', 'A summary long enough for check constraint.',"
                    "  'verified', 'published')",
                    (ALICE,),
                )

    def test_notifications_isolated_to_recipient(self, db):
        nid = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.notifications"
                " (id, recipient_user_id, notification_type, title, body)"
                " values (%s, %s, 'case_assigned', 'Private alert', 'Secret notification body.')",
                (nid, ALICE),
            )
        with actor(db, BOB) as cur:
            cur.execute("select id from network.notifications where id = %s", (nid,))
            assert cur.fetchone() is None
        with actor(db, ALICE) as cur:
            cur.execute("select id from network.notifications where id = %s", (nid,))
            assert cur.fetchone() is not None

    def test_org_b_cannot_read_org_a_assignments_or_evidence(self, db):
        case_id = uuid.uuid4()
        rep_id = uuid.uuid4()
        sol_id = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.reports (id, reporter_user_id, category, title, description)"
                " values (%s, %s, 'phishing', 'Org isolation test report',"
                "  'A description long enough for check constraint.')",
                (rep_id, ALICE),
            )
            cur.execute(
                "insert into network.exchange_cases (id, report_id, assigned_organization_id)"
                " values (%s, %s, %s)",
                (case_id, rep_id, ORG_A),
            )
            cur.execute(
                "insert into network.exchange_case_assignments (exchange_case_id, organization_id)"
                " values (%s, %s)",
                (case_id, ORG_A),
            )
            cur.execute(
                "insert into network.scam_solutions"
                " (id, exchange_case_id, report_id, category, source_type, solution_type,"
                "  submitted_by, organization_id, title, summary)"
                " values (%s, %s, %s, 'phishing', 'organization_verified', 'recovery_guidance',"
                "  %s, %s, 'Org A private solution', 'A summary long enough for check constraint.')",
                (sol_id, case_id, rep_id, ALICE, ORG_A),
            )
            cur.execute(
                "insert into network.solution_evidence"
                " (solution_id, uploaded_by, object_path, media_type, byte_size)"
                " values (%s, %s, %s, 'application/pdf', 512)",
                (sol_id, ALICE, f"solutions/{sol_id}/{uuid.uuid4()}/doc1"),
            )

        with actor(db, BOB) as cur:  # BOB owns ORG_B, not ORG_A
            cur.execute(
                "select id from network.exchange_case_assignments where organization_id = %s",
                (ORG_A,),
            )
            assert cur.fetchone() is None
            cur.execute(
                "select id from network.solution_evidence where solution_id = %s",
                (sol_id,),
            )
            assert cur.fetchone() is None
            cur.execute(
                "select id from network.exchange_cases where id = %s",
                (case_id,),
            )
            assert cur.fetchone() is None

        with actor(db, ALICE) as cur:
            cur.execute(
                "select id from network.exchange_case_assignments where organization_id = %s",
                (ORG_A,),
            )
            assert cur.fetchone() is not None
            cur.execute(
                "select id from network.solution_evidence where solution_id = %s",
                (sol_id,),
            )
            assert cur.fetchone() is not None
