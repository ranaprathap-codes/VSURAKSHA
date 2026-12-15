"""RLS: privilege escalation, audit append-only, awareness answer-key protection,
disclosure isolation, lab event authority, service-role behaviour."""

import uuid

import psycopg2
import pytest

from tests.db.conftest import ALICE, BOB, DEMO_SCENARIO, ORG_A, ORG_B, actor


class TestPrivilegeEscalation:
    def test_user_cannot_grant_themselves_roles(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute(
                    "insert into identity.user_roles (user_id, role_id)"
                    " select %s, id from identity.roles where role_key = 'platform_admin'",
                    (outsider,),
                )

    def test_user_cannot_modify_role_catalogue(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute(
                    "insert into identity.roles (role_key, display_name) values ('hacker', 'Hacker')"
                )

    def test_user_cannot_write_audit_events(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute(
                    "insert into audit.audit_events (actor_user_id, action) values (%s, 'forged.action')",
                    (outsider,),
                )

    def test_user_cannot_read_audit_events(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute("select count(*) from audit.audit_events")

    def test_user_cannot_mutate_outbox(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute(
                    "insert into audit.transactional_outbox (event_type, aggregate_type)"
                    " values ('forged.event', 'report')"
                )

    def test_service_role_writes_audit(self, db, outsider):
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into audit.audit_events (actor_user_id, actor_type, action, outcome)"
                " values (%s, 'user', 'report.submitted', 'success') returning id",
                (outsider,),
            )
            assert cur.fetchone() is not None

    def test_service_role_bypasses_rls_but_grants_still_apply(self, db):
        """service_role bypasses RLS yet append-only GRANTs still block mutation
        of the audit trail — RLS is not the only layer (VS-SEC-005 §8.2)."""
        with actor(db, role="service") as cur:
            cur.execute("select count(*) from network.reports")
            assert cur.fetchone()[0] >= 1
            with pytest.raises(psycopg2.errors.InsufficientPrivilege):
                cur.execute(
                    "delete from audit.audit_events"  # no DELETE grant anywhere
                )


class TestAwarenessAnswerKeyProtection:
    def test_authenticated_cannot_read_question_options(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute("select id, is_correct from awareness.question_options")

    def test_anon_cannot_read_question_options(self, db):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, role="anon") as cur:
                cur.execute("select count(*) from awareness.question_options")

    def test_service_reads_answer_key_for_grading(self, db):
        with actor(db, role="service") as cur:
            cur.execute("select count(*) from awareness.question_options")
            assert cur.fetchone()[0] >= 0

    def test_user_cannot_mint_tokens(self, db, outsider):
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, outsider) as cur:
                cur.execute(
                    "insert into awareness.token_ledger"
                    " (user_id, entry_type, amount, source_type, idempotency_key)"
                    " values (%s, 'earn', 9999, 'admin_adjustment', %s)",
                    (outsider, f"forge-{uuid.uuid4()}"),
                )

    def test_user_cannot_read_others_attempts(self, db):
        attempt = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into awareness.quiz_attempts (id, quiz_id, user_id, status)"
                " values (%s, %s, %s, 'in_progress')",
                (attempt, uuid.UUID("ffffffff-ffff-4fff-8fff-ffffffffffff"), ALICE),
            )
        with actor(db, BOB) as cur:
            cur.execute("select id from awareness.quiz_attempts where id = %s", (attempt,))
            assert cur.fetchone() is None
        with actor(db, ALICE) as cur:
            cur.execute("select id from awareness.quiz_attempts where id = %s", (attempt,))
            assert cur.fetchone() is not None


class TestDisclosureIsolation:
    def test_researcher_sees_own_disclosure(self, db, outsider):
        did = uuid.uuid4()
        with actor(db, outsider) as cur:
            cur.execute(
                "insert into disclosure.disclosure_reports"
                " (id, researcher_id, title, description)"
                " values (%s, %s, 'Private finding title',"
                " 'A responsible disclosure description of adequate length.') returning id",
                (did, outsider),
            )
            assert cur.fetchone()[0] == did

    def test_unrelated_user_cannot_read_disclosure(self, db, outsider):
        did = uuid.uuid4()
        with actor(db, outsider) as cur:
            cur.execute(
                "insert into disclosure.disclosure_reports"
                " (id, researcher_id, title, description)"
                " values (%s, %s, 'Private finding title',"
                " 'A responsible disclosure description of adequate length.')",
                (did, outsider),
            )
        with actor(db, BOB) as cur:
            cur.execute("select id from disclosure.disclosure_reports where id = %s", (did,))
            assert cur.fetchone() is None
        # anon has no grant on disclosure tables at all — denial is by privilege.
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, role="anon") as cur:
                cur.execute("select count(*) from disclosure.disclosure_reports")
                cur.fetchall()

    def test_analyst_reads_all_disclosures(self, db, outsider):
        did = uuid.uuid4()
        with actor(db, outsider) as cur:
            cur.execute(
                "insert into disclosure.disclosure_reports"
                " (id, researcher_id, title, description)"
                " values (%s, %s, 'Private finding title',"
                " 'A responsible disclosure description of adequate length.')",
                (did, outsider),
            )
        analyst = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute("insert into auth.users (id, email) values (%s, %s)", (analyst, f"{analyst}@example.test"))
            cur.execute("insert into identity.profiles (id, display_name) values (%s, %s)", (analyst, "Analyst"))
            cur.execute(
                "insert into identity.user_roles (user_id, role_id)"
                " select %s, id from identity.roles where role_key = 'security_analyst'",
                (analyst,),
            )
        with actor(db, analyst) as cur:
            cur.execute("select id from disclosure.disclosure_reports where id = %s", (did,))
            assert cur.fetchone() is not None


class TestLabEventAuthority:
    def test_browser_cannot_write_simulation_events(self, db, org_member):
        run = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into lab.simulation_runs (id, scenario_id, scenario_version, run_type,"
                " organization_id, started_by)"
                " values (%s, %s, 1, 'enterprise_defensive', %s, %s)",
                (run, DEMO_SCENARIO, ORG_A, org_member),
            )
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            with actor(db, org_member) as cur:
                cur.execute(
                    "insert into lab.simulation_events (run_id, sequence_number, event_type)"
                    " values (%s, 1, 'node.created')",
                    (run,),
                )

    def test_org_a_member_cannot_read_org_b_run_events(self, db, org_member):
        run = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into lab.simulation_runs (id, scenario_id, scenario_version, run_type,"
                " organization_id, started_by)"
                " values (%s, %s, 1, 'enterprise_defensive', %s, null)",
                (run, DEMO_SCENARIO, ORG_B),
            )
            cur.execute(
                "insert into lab.simulation_events (run_id, sequence_number, event_type)"
                " values (%s, 1, 'run.started')",
                (run,),
            )
        with actor(db, org_member) as cur:
            cur.execute("select id from lab.simulation_events where run_id = %s", (run,))
            assert cur.fetchone() is None

    def test_public_scenario_visible_to_anon(self, db):
        with actor(db, role="anon") as cur:
            cur.execute("select count(*) from lab.scenarios where is_published = true")
            assert cur.fetchone()[0] >= 1

    def test_service_writes_and_reads_events(self, db, org_member):
        run = uuid.uuid4()
        with actor(db, role="service") as cur:
            cur.execute(
                "insert into lab.simulation_runs (id, scenario_id, scenario_version, run_type,"
                " organization_id, started_by)"
                " values (%s, %s, 1, 'enterprise_defensive', %s, %s)",
                (run, DEMO_SCENARIO, ORG_A, org_member),
            )
            cur.execute(
                "insert into lab.simulation_events (run_id, sequence_number, event_type)"
                " values (%s, 1, 'run.started') returning id",
                (run,),
            )
            assert cur.fetchone() is not None
        with pytest.raises(psycopg2.errors.UniqueViolation):
            with actor(db, role="service") as cur:
                cur.execute(
                    "insert into lab.simulation_events (run_id, sequence_number, event_type)"
                    " values (%s, 1, 'run.started')",
                    (run,),
                )

