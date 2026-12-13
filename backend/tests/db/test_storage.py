"""Supabase Storage policy tests (DOC-13 §14, §18.4, canonical-register §5).

Executed against the emulated storage schema; the same policy SQL applies on the
hosted project. Storage authorization is tested independently of table RLS.
"""

import uuid

import psycopg2
import pytest
from conftest import ALICE, BOB, actor

BUCKETS = ["private-evidence", "private-disclosure-evidence",
           "private-assessment-artifacts", "private-report-exports"]


def test_all_private_buckets_registered(db):
    with actor(db, role="service") as cur:
        cur.execute("select id from storage.buckets")
        registered = {row[0] for row in cur.fetchall()}
    assert set(BUCKETS) <= registered
    with actor(db, role="service") as cur:
        cur.execute("select public from storage.buckets where id = any(%s)", (BUCKETS,))
        assert all(row[0] is False for row in cur.fetchall())


def _insert_object(db, bucket, path, owner):
    with actor(db, role="service") as cur:
        cur.execute(
            "insert into storage.objects (bucket_id, name, owner, owner_id)"
            " values (%s, %s, %s, %s) returning id",
            (bucket, path, owner, str(owner)),
        )
        return cur.fetchone()[0]


class TestEvidenceBucketPolicies:
    def test_owner_can_insert_and_read(self, db):
        path = f"reports/{uuid.uuid4()}/{uuid.uuid4()}/obj"
        with actor(db, ALICE) as cur:
            cur.execute(
                "insert into storage.objects (bucket_id, name, owner, owner_id)"
                " values ('private-evidence', %s, %s, %s) returning id",
                (path, ALICE, str(ALICE)),
            )
            oid = cur.fetchone()[0]
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is not None

    def test_anonymous_cannot_read_private_evidence(self, db):
        path = f"reports/{uuid.uuid4()}/{uuid.uuid4()}/obj"
        oid = _insert_object(db, "private-evidence", path, ALICE)
        with actor(db, role="anon") as cur:
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is None

    def test_other_user_cannot_read_evidence(self, db):
        path = f"reports/{uuid.uuid4()}/{uuid.uuid4()}/obj"
        oid = _insert_object(db, "private-evidence", path, ALICE)
        with actor(db, BOB) as cur:
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is None

    def test_moderator_can_review_evidence(self, db):
        path = f"reports/{uuid.uuid4()}/{uuid.uuid4()}/obj"
        oid = _insert_object(db, "private-evidence", path, ALICE)
        moderator = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute("insert into auth.users (id, email) values (%s, %s)", (moderator, f"{moderator}@example.test"))
            cur.execute("insert into identity.profiles (id, display_name) values (%s, %s)", (moderator, "Mod"))
            cur.execute(
                "insert into identity.user_roles (user_id, role_id)"
                " select %s, id from identity.roles where role_key = 'moderator'",
                (moderator,),
            )
        with actor(db, moderator) as cur:
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is not None


class TestAssessmentArtifactPolicies:
    def test_authenticated_cannot_read_assessment_artifacts(self, db, outsider):
        path = f"organizations/{uuid.uuid4()}/assessments/{uuid.uuid4()}/artifact"
        oid = _insert_object(db, "private-assessment-artifacts", path, None)
        with actor(db, outsider) as cur:
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is None

    def test_anon_cannot_read_report_exports(self, db):
        path = f"organizations/{uuid.uuid4()}/assessments/{uuid.uuid4()}/export"
        oid = _insert_object(db, "private-report-exports", path, None)
        with actor(db, role="anon") as cur:
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is None

    def test_service_reads_everything(self, db):
        path = f"organizations/{uuid.uuid4()}/assessments/{uuid.uuid4()}/artifact"
        oid = _insert_object(db, "private-assessment-artifacts", path, None)
        with actor(db, role="service") as cur:
            cur.execute("select id from storage.objects where id = %s", (oid,))
            assert cur.fetchone() is not None
