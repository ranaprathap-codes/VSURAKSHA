-- V-SURAKSHA migration 025 — Awareness Streaks/Rewards, Lab/Sim Extensions,
-- Assurance Agent/Offline-Package/V-SEC Seed, and Expanded Audit Catalogue.

-- ---------------------------------------------------------------------------
-- 1. Awareness: Learning Streaks + Starter Active Rewards
-- ---------------------------------------------------------------------------

create table if not exists awareness.learning_streaks (
    user_id uuid primary key references identity.profiles (id) on delete cascade,
    current_streak integer not null default 0 check (current_streak >= 0),
    longest_streak integer not null default 0 check (longest_streak >= 0),
    total_passed_quizzes integer not null default 0 check (total_passed_quizzes >= 0),
    last_activity_date date,
    updated_at timestamptz not null default now()
);

drop trigger if exists touch_updated_at on awareness.learning_streaks;
create trigger touch_updated_at before update on awareness.learning_streaks
    for each row execute function shared.touch_updated_at();

alter table awareness.learning_streaks enable row level security;
create policy learning_streaks_owner_read on awareness.learning_streaks
    for select to authenticated
    using (user_id = auth.uid() or identity.has_global_role('platform_admin'));

grant select on awareness.learning_streaks to authenticated;
grant all on awareness.learning_streaks to service_role;

insert into awareness.reward_catalog (name, description, token_cost, stock_quantity, status) values
    ('cyber_defender_certificate', 'Digital Cyber Defender awareness completion recognition.', 20, 1000, 'active'),
    ('phishing_spotter_toolkit',   'Downloadable community phishing-spotter checklist pack.', 30, 500, 'active')
on conflict (name) do nothing;

-- ---------------------------------------------------------------------------
-- 2. Cyber Lab & Simulation Commands / Events Extensions
-- ---------------------------------------------------------------------------

alter table lab.simulation_runs
    add column if not exists updated_at timestamptz not null default now();

do $$
declare
    v_constraint text;
begin
    select conname into v_constraint
    from pg_constraint
    where conrelid = 'lab.simulation_commands'::regclass
      and contype = 'c'
      and pg_get_constraintdef(oid) like '%command_type%';
    if v_constraint is not null then
        execute format('alter table lab.simulation_commands drop constraint %I', v_constraint);
    end if;
end $$;

alter table lab.simulation_commands
    add constraint simulation_commands_command_type_check check (
        command_type in ('pause', 'resume', 'step', 'cancel', 'exercise_action', 'snapshot', 'reset')
    );

do $$
declare
    v_constraint text;
begin
    select conname into v_constraint
    from pg_constraint
    where conrelid = 'lab.simulation_events'::regclass
      and contype = 'c'
      and pg_get_constraintdef(oid) like '%event_type%';
    if v_constraint is not null then
        execute format('alter table lab.simulation_events drop constraint %I', v_constraint);
    end if;
end $$;

alter table lab.simulation_events
    add constraint simulation_events_event_type_check check (
        event_type in (
            'run.created', 'run.started', 'run.paused', 'run.resumed', 'run.step_completed',
            'run.completed', 'run.failed', 'run.reset', 'node.created', 'node.state_changed',
            'node.removed', 'edge.created', 'edge.state_changed', 'edge.removed',
            'signal.generated', 'signal.observed', 'alert.raised', 'alert.acknowledged',
            'control.action_recorded', 'metric.updated', 'snapshot.created',
            'snapshot.restored', 'exercise.action_evaluated'
        )
    );

-- ---------------------------------------------------------------------------
-- 3. Assurance: mTLS Agent Metadata, Signed Offline Packages & Replay Protection
-- ---------------------------------------------------------------------------

alter table assurance.assessment_agents
    add column if not exists mtls_fingerprint_sha256 text check (
        mtls_fingerprint_sha256 is null or mtls_fingerprint_sha256 ~ '^[0-9a-f]{64}$'
    ),
    add column if not exists transport_mode text not null default 'offline_signed_package'
        check (transport_mode in ('offline_signed_package', 'outbound_mtls')),
    add column if not exists last_heartbeat_at timestamptz;

alter table assurance.scenario_packages
    add column if not exists package_payload jsonb not null default '{}'::jsonb,
    add column if not exists hmac_signature text;

create table if not exists assurance.agent_nonces (
    id uuid primary key default gen_random_uuid(),
    agent_id uuid not null references assurance.assessment_agents (id) on delete cascade,
    nonce text not null check (char_length(nonce) between 8 and 160),
    used_at timestamptz not null default now(),
    expires_at timestamptz not null,
    unique (agent_id, nonce)
);

alter table assurance.agent_nonces enable row level security;
grant all on assurance.agent_nonces to service_role;

-- Seed provisional V-SEC 1.0 methodology & 6 weighted dimensions (25/20/15/15/15/10)
insert into assurance.methodology_versions (id, version, methodology_name, status) values
    ('90000000-0000-4000-8000-000000000001', '1.0', 'Provisional V-SEC methodology', 'active')
on conflict (version) do nothing;

insert into assurance.assessment_criteria
    (methodology_version_id, profile_id, criterion_code, criterion_name, weight, minimum_threshold, is_mandatory)
select
    m.id,
    p.id,
    c.code,
    c.name,
    c.weight,
    c.threshold,
    c.mandatory
from assurance.methodology_versions m
cross join assurance.assessment_profiles p
cross join (
    values
        ('AUTH_ACCESS',     'Authentication & Access Resilience', 25.00, 6.0, true),
        ('FRAUD_CONTROLS',  'Transaction & Fraud Controls',       20.00, 6.0, true),
        ('DATA_PROTECTION', 'Data Protection & Privacy',          15.00, 5.0, true),
        ('API_SECURITY',    'API & Transport Security',           15.00, 5.0, false),
        ('MONITORING',      'Detection & Telemetry Readiness',    15.00, 5.0, false),
        ('INCIDENT_RESP',   'Incident & Recovery Readiness',      10.00, 5.0, false)
) as c(code, name, weight, threshold, mandatory)
where m.version = '1.0' and p.profile_name = 'fintech_default_v1'
on conflict (methodology_version_id, profile_id, criterion_code) do nothing;

-- ---------------------------------------------------------------------------
-- 4. Expand audit.write_event Catalogue for All 9 Modules
-- ---------------------------------------------------------------------------

create or replace function audit.write_event(
    p_actor_user_id uuid,
    p_actor_type text,
    p_action text,
    p_outcome text,
    p_organization_id uuid,
    p_resource_type text,
    p_resource_id uuid,
    p_request_id text,
    p_reason_code text,
    p_event_metadata jsonb
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_allowed text[] := array[
        'report.submitted', 'report.updated', 'evidence.requested', 'evidence.completed',
        'evidence.scanned', 'review.case_opened', 'review.decision_recorded',
        'review.publication_approved', 'appeal.submitted', 'appeal.decided',
        'trusted_source.updated', 'referral.created', 'referral.updated',
        'disclosure.submitted', 'disclosure.triaged', 'disclosure.remediated',
        'disclosure.retested', 'disclosure.publication_decided',
        'intelligence.analyzed', 'intelligence.relationship_reviewed',
        'awareness.attempt_evaluated', 'awareness.badge_earned', 'awareness.reward_claimed',
        'awareness.content_managed', 'token.earned',
        'lab.run_started', 'lab.command_executed', 'lab.snapshot_created', 'lab.run_reset',
        'simulation.event_recorded', 'simulation.completed',
        'org.created', 'org.verified', 'org.member_invited', 'org.member_role_changed',
        'org.member_removed', 'enterprise.incident_created', 'enterprise.incident_updated',
        'enterprise.setting_updated',
        'assessment.requested', 'assessment.scope_approved', 'assurance.agent_registered',
        'assurance.package_issued', 'assurance.envelope_received', 'assurance.scored',
        'assurance.reviewed', 'assurance.certification_decided', 'assurance.consent_updated',
        'admin.role_granted', 'admin.role_revoked', 'admin.audit_exported',
        'exchange.case_assigned', 'exchange.stage_changed', 'exchange.org_responded',
        'exchange.solution_submitted', 'exchange.solution_evidence_requested',
        'exchange.solution_evidence_completed', 'exchange.solution_reviewed',
        'exchange.solution_published', 'exchange.correction_submitted',
        'exchange.correction_reviewed', 'exchange.solution_rated',
        'exchange.comment_submitted', 'exchange.comment_moderated',
        'network.collaboration_submitted'
    ];
    v_allowed_types text[] := array['user', 'service', 'agent', 'system'];
    v_allowed_outcomes text[] := array['success', 'failure', 'denied'];
    v_id uuid;
begin
    if not (p_action = any (v_allowed)) then
        raise exception 'audit action not in catalogue: %', p_action
            using errcode = 'check_violation';
    end if;
    if not (p_actor_type = any (v_allowed_types)) then
        raise exception 'actor_type not allowed: %', p_actor_type
            using errcode = 'check_violation';
    end if;
    if not (p_outcome = any (v_allowed_outcomes)) then
        raise exception 'outcome not allowed: %', p_outcome
            using errcode = 'check_violation';
    end if;

    insert into audit.audit_events
        (actor_user_id, actor_type, organization_id, action, resource_type,
         resource_id, request_id, outcome, reason_code, event_metadata)
    values
        (p_actor_user_id, p_actor_type, p_organization_id, p_action, p_resource_type,
         p_resource_id, p_request_id, p_outcome, p_reason_code,
         coalesce(p_event_metadata, '{}'::jsonb))
    returning id into v_id;
    return v_id;
end;
$$;
