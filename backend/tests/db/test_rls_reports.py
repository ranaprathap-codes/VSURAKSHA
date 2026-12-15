"""RLS: report ownership, cross-user denial and reviewer access (DOC-13 §18.3)."""

import uuid

import psycopg2
import pytest

from tests.db.conftest import ALICE, BOB, DEMO_REPORT, actor


def _create_report(db, reporter, category="phishing"):
    rid = uuid.uuid4()
    with actor(db, role="service") as cur:
        cur.execute(
            "insert into network.reports (id, reporter_user_id, category, title, description)"
            " values (%s, %s, %s, 'RLS test report title',"
            " 'A description long enough to satisfy the check constraint.')",
            (rid, reporter, category),
        )
    return rid


class TestReportOwnership:
    def test_owner_sees_own_report(self, db):
        rid = _create_report(db, ALICE)
        with actor(db, ALICE) as cur:
            cur.execute("select id from network.reports where id = %s", (rid,))
            assert cur.fetchone() is not None

    def test_other_user_cannot_read_private_report(self, db):
        rid = _create_report(db, ALICE)
        with actor(db, BOB) as cur:
            cur.execute("select id from network.reports where id = %s", (rid,))
            assert cur.fetchone() is None

    def test_anonymous_cannot_read_private_reports(self, db):
        rid = _create_report(db, ALICE)
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, role="anon") as cur:
                cur.execute("select id from network.reports where id = %s", (rid,))
                cur.fetchall()

    def test_moderator_can_read_reports_for_review(self, db, reviewer):
        rid = _create_report(db, ALICE)
        with actor(db, reviewer) as cur:
            cur.execute("select id from network.reports where id = %s", (rid,))
            assert cur.fetchone() is not None

    def test_owner_cannot_insert_report_for_someone_else(self, db):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, BOB) as cur:
                cur.execute(
                    "insert into network.reports (reporter_user_id, category, title, description)"
                    " values (%s, 'phishing', 'Forged report title',"
                    " 'A description long enough to satisfy the check constraint.')",
                    (ALICE,),
                )

    def test_owner_insert_with_own_id_succeeds(self, db):
        with actor(db, ALICE) as cur:
            cur.execute(
                "insert into network.reports (reporter_user_id, category, title, description)"
                " values (%s, 'phishing', 'Self-submitted report title',"
                " 'A description long enough to satisfy the check constraint.')"
                " returning id, submission_status, visibility",
                (ALICE,),
            )
            rid, status, visibility = cur.fetchone()
            assert status == "submitted"
            assert visibility == "private"
            assert rid is not None

    def test_other_user_cannot_update_report(self, db):
        rid = _create_report(db, ALICE)
        with actor(db, BOB) as cur:
            cur.execute(
                "update network.reports set title = 'Hijacked title' where id = %s", (rid,)
            )
            assert cur.rowcount == 0

    def test_owner_cannot_self_publish(self, db):
        """A report cannot become public through an ordinary user update: the RLS
        WITH CHECK clause rejects the new row (WF-006 §8.3, canonical-register §1.2)."""
        rid = _create_report(db, ALICE)
        with actor(db, ALICE) as cur:
            with pytest.raises(psycopg2.errors.InsufficientPrivilege):
                cur.execute(
                    "update network.reports set visibility = 'public_sanitized',"
                    " published_at = now() where id = %s and submission_status = 'submitted'",
                    (rid,),
                )

    def test_seeded_report_visible_only_to_owner_and_reviewers(self, db, outsider):
        with actor(db, ALICE) as cur:
            cur.execute("select count(*) from network.reports where id = %s", (DEMO_REPORT,))
            assert cur.fetchone()[0] == 1
        with actor(db, outsider) as cur:
            cur.execute("select count(*) from network.reports where id = %s", (DEMO_REPORT,))
            assert cur.fetchone()[0] == 0


class TestPublicThreats:
    def test_anon_sees_only_public_verified_threats(self, db):
        private_threat = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.threats (id, title, summary, threat_type,"
                " publication_status, verification_status)"
                " values (%s, 'Private threat title', 'A summary long enough here.',"
                " 'phishing', 'private', 'under_investigation')",
                (private_threat,),
            )
        with actor(db, role="anon") as cur:
            cur.execute(
                "select count(*) from network.threats where publication_status = 'private'"
            )
            assert cur.fetchone()[0] == 0
            cur.execute("select threat_id from network.threats")
            rows = cur.fetchall()
            assert len(rows) == 1  # only the seeded public/verified demo threat
            assert rows[0][0].startswith("VS-")

    def test_analyst_sees_private_threats(self, db, reviewer):
        with actor(db, reviewer) as cur:
            cur.execute("select count(*) from network.threats where publication_status = 'public'")
            public_count = cur.fetchone()[0]
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.threats (id, title, summary, threat_type)"
                " values (%s, 'Internal threat title', 'A summary long enough here.', 'phishing')",
                (uuid.uuid4(),),
            )
        with actor(db, reviewer) as cur:
            cur.execute("select count(*) from network.threats")
            assert cur.fetchone()[0] == public_count + 1


class TestEvidenceNestedAccess:
    def test_evidence_of_other_users_report_hidden(self, db):
        rid = _create_report(db, ALICE)
        path = f"reports/{rid}/{uuid.uuid4()}/obj1"
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into network.report_evidence (report_id, uploaded_by, object_path,"
                " media_type, byte_size, scan_status)"
                " values (%s, %s, %s, 'image/png', 100, 'clean')",
                (rid, ALICE, path),
            )
        with actor(db, BOB) as cur:
            cur.execute("select id from network.report_evidence where object_path = %s", (path,))
            assert cur.fetchone() is None
        with actor(db, ALICE) as cur:
            cur.execute("select id from network.report_evidence where object_path = %s", (path,))
            assert cur.fetchone() is not None

    def test_owner_cannot_upload_evidence_to_anothers_report(self, db):
        rid = _create_report(db, ALICE)
        path = f"reports/{rid}/{uuid.uuid4()}/obj2"
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, BOB) as cur:
                cur.execute(
                    "insert into network.report_evidence (report_id, uploaded_by, object_path,"
                    " media_type, byte_size) values (%s, %s, %s, 'image/png', 100)",
                    (rid, BOB, path),
                )

