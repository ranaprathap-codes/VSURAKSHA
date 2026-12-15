"""RLS: tenant isolation across organizations (VS-SEC-005 §7.5, DOC-13 §18.3).

At least two organizations with separate members are exercised, mirroring the
mandatory cross-tenant matrix: incidents, simulations, assessments, membership.
"""

import uuid

import psycopg2
import pytest

from tests.db.conftest import ALICE, ORG_A, ORG_B, actor


def _create_incident(db, org, title="Tenant isolation incident title"):
    iid = uuid.uuid4()
    with actor(db, role="service") as cur:
        cur.execute(
            "insert into enterprise.internal_incidents"
            " (id, organization_id, title, description, incident_category)"
            " values (%s, %s, %s, 'Synthetic description for isolation testing.', 'phishing')",
            (iid, org, title),
        )
    return iid


class TestCrossTenantIncidents:
    def test_member_sees_only_own_tenant_incidents(self, db, org_member):
        own = _create_incident(db, ORG_A)
        other = _create_incident(db, ORG_B)
        with actor(db, org_member) as cur:
            cur.execute("select id from enterprise.internal_incidents")
            seen = {row[0] for row in cur.fetchall()}
            assert own in seen
            assert other not in seen

    def test_member_cannot_read_other_tenant_incident_by_id(self, db, org_member):
        other = _create_incident(db, ORG_B)
        with actor(db, org_member) as cur:
            cur.execute(
                "select id from enterprise.internal_incidents where id = %s", (other,)
            )
            assert cur.fetchone() is None

    def test_member_cannot_insert_into_other_tenant(self, db, org_member):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, org_member) as cur:
                cur.execute(
                    "insert into enterprise.internal_incidents"
                    " (organization_id, title, description, incident_category)"
                    " values (%s, 'Cross-tenant attempt title',"
                    " 'Synthetic description for isolation testing.', 'phishing')",
                    (ORG_B,),
                )

    def test_member_cannot_update_other_tenant_incident(self, db, org_member):
        other = _create_incident(db, ORG_B)
        with actor(db, org_member) as cur:
            cur.execute(
                "update enterprise.internal_incidents set status = 'closed' where id = %s",
                (other,),
            )
            assert cur.rowcount == 0

    def test_revoked_member_loses_access_immediately(self, db, org_member):
        _create_incident(db, ORG_A)
        with actor(db, org_member) as cur:
            cur.execute("select count(*) from enterprise.internal_incidents")
            assert cur.fetchone()[0] >= 1
        with actor(db, role="service") as cur:
            cur.execute(
                "update enterprise.organization_members set membership_status = 'removed'"
                " where user_id = %s and organization_id = %s",
                (org_member, ORG_A),
            )
        with actor(db, org_member) as cur:
            cur.execute("select count(*) from enterprise.internal_incidents")
            assert cur.fetchone()[0] == 0

    def test_anonymous_cannot_read_any_incidents(self, db):
        _create_incident(db, ORG_A)
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, role="anon") as cur:
                cur.execute("select count(*) from enterprise.internal_incidents")
                cur.fetchall()


class TestMembershipRoles:
    def test_viewer_cannot_create_incidents(self, db):
        viewer = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute("insert into auth.users (id, email) values (%s, %s)", (viewer, f"{viewer}@example.test"))
            cur.execute("insert into identity.profiles (id, display_name) values (%s, %s)", (viewer, "Viewer"))
            cur.execute(
                "insert into enterprise.organization_members"
                " (organization_id, user_id, membership_role, membership_status, joined_at)"
                " values (%s, %s, 'viewer', 'active', now())",
                (ORG_A, viewer),
            )
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, viewer) as cur:
                cur.execute(
                    "insert into enterprise.internal_incidents"
                    " (organization_id, title, description, incident_category)"
                    " values (%s, 'Viewer attempt title', 'Synthetic description.', 'phishing')",
                    (ORG_A,),
                )

    def test_analyst_cannot_manage_membership(self, db, org_member):
        newcomer = uuid.uuid4()
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, org_member) as cur:  # analyst role
                cur.execute(
                    "insert into enterprise.organization_members"
                    " (organization_id, user_id, membership_role, membership_status, joined_at)"
                    " values (%s, %s, 'viewer', 'active', now())",
                    (ORG_A, newcomer),
                )

    def test_owner_can_add_member(self, db):
        with actor(db, ALICE) as cur:  # ALICE owns ORG_A (seed)
            newcomer = uuid.uuid4()
            with actor(db, role="service") as cur2:
                cur2.execute(
                    "insert into auth.users (id, email) values (%s, %s)",
                    (newcomer, f"{newcomer}@example.test"),
                )
                cur2.execute(
                    "insert into identity.profiles (id, display_name) values (%s, %s)",
                    (newcomer, "Newcomer"),
                )
            cur.execute(
                "insert into enterprise.organization_members"
                " (organization_id, user_id, membership_role, membership_status, joined_at)"
                " values (%s, %s, 'viewer', 'active', now())"
                " returning membership_role",
                (ORG_A, newcomer),
            )
            assert cur.fetchone()[0] == "viewer"


class TestCrossTenantAssurance:
    def test_org_a_cannot_read_org_b_assessment(self, db, org_member):
        assessment = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into assurance.methodology_versions (id, version, methodology_name, status)"
                " values (%s, '1.0', 'Provisional V-SEC methodology', 'active')"
                " on conflict (version) do nothing",
                (uuid.UUID("90000000-0000-4000-8000-000000000001"),),
            )
            cur.execute(
                "insert into assurance.assessments"
                " (id, organization_id, methodology_version_id, product_name)"
                " values (%s, %s, %s, 'Demo Product A')",
                (assessment, ORG_B, uuid.UUID("90000000-0000-4000-8000-000000000001")),
            )
        with actor(db, org_member) as cur:  # Org A member
            cur.execute("select id from assurance.assessments where id = %s", (assessment,))
            assert cur.fetchone() is None

    def test_reviewer_reads_all_assessments(self, db, org_member):
        assessment = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into assurance.methodology_versions (id, version, methodology_name, status)"
                " values (%s, '1.0', 'Provisional V-SEC methodology', 'active')"
                " on conflict (version) do nothing",
                (uuid.UUID("90000000-0000-4000-8000-000000000001"),),
            )
            cur.execute(
                "insert into assurance.assessments"
                " (id, organization_id, methodology_version_id, product_name)"
                " values (%s, %s, %s, 'Demo Product B')",
                (assessment, ORG_B, uuid.UUID("90000000-0000-4000-8000-000000000001")),
            )
        reviewer = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute("insert into auth.users (id, email) values (%s, %s)", (reviewer, f"{reviewer}@example.test"))
            cur.execute("insert into identity.profiles (id, display_name) values (%s, %s)", (reviewer, "Assessor"))
            cur.execute(
                "insert into identity.user_roles (user_id, role_id)"
                " select %s, id from identity.roles where role_key = 'assessment_reviewer'",
                (reviewer,),
            )
        with actor(db, reviewer) as cur:
            cur.execute("select id from assurance.assessments where id = %s", (assessment,))
            assert cur.fetchone() is not None

    def test_org_contact_can_request_own_assessment(self, db):
        contact = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into assurance.methodology_versions (id, version, methodology_name, status)"
                " values (%s, '1.0', 'Provisional V-SEC methodology', 'active')"
                " on conflict (version) do nothing",
                (uuid.UUID("90000000-0000-4000-8000-000000000001"),),
            )
            cur.execute("insert into auth.users (id, email) values (%s, %s)", (contact, f"{contact}@example.test"))
            cur.execute("insert into identity.profiles (id, display_name) values (%s, %s)", (contact, "Contact"))
            cur.execute(
                "insert into enterprise.organization_members"
                " (organization_id, user_id, membership_role, membership_status, joined_at)"
                " values (%s, %s, 'assessment_contact', 'active', now())",
                (ORG_A, contact),
            )
        with actor(db, contact) as cur:
            cur.execute(
                "insert into assurance.assessments"
                " (organization_id, methodology_version_id, product_name, requested_by)"
                " values (%s, %s, 'Own product', %s) returning id",
                (ORG_A, uuid.UUID("90000000-0000-4000-8000-000000000001"), contact),
            )
            assert cur.fetchone() is not None

    def test_org_a_cannot_read_org_b_score_snapshot(self, db, org_member):
        snapshot = uuid.uuid4()
        assessment = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into assurance.methodology_versions (id, version, methodology_name, status)"
                " values (%s, '1.0', 'Provisional V-SEC methodology', 'active')"
                " on conflict (version) do nothing",
                (uuid.UUID("90000000-0000-4000-8000-000000000001"),),
            )
            cur.execute(
                "insert into assurance.assessments (id, organization_id, methodology_version_id, product_name)"
                " values (%s, %s, %s, 'Product B')",
                (assessment, ORG_B, uuid.UUID("90000000-0000-4000-8000-000000000001")),
            )
            cur.execute(
                "insert into assurance.score_snapshots"
                " (id, assessment_id, methodology_version_id, calculation_version, score, score_band)"
                " values (%s, %s, %s, '1.0', 7.5, 'good')",
                (snapshot, assessment, uuid.UUID("90000000-0000-4000-8000-000000000001")),
            )
        with actor(db, org_member) as cur:
            cur.execute("select id from assurance.score_snapshots where id = %s", (snapshot,))
            assert cur.fetchone() is None

