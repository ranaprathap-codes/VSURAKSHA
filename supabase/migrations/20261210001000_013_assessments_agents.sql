-- V-SURAKSHA migration 013 — Assurance: assessments, scopes, agents, packages, runs.
-- Sources: Database Design V2.0 §14.4-§14.8, DOC-13 §11.2/§11.3, DOC-18 §5-§10.
-- No raw private keys are ever stored here (certificate references only, DOC-13 §14.6).

create schema if not exists assurance;

create table assurance.assessments (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references enterprise.organizations (id) on delete restrict,
    assessment_profile_id uuid references assurance.assessment_profiles (id) on delete restrict,
    methodology_version_id uuid not null references assurance.methodology_versions (id) on delete restrict,
    product_name text not null check (char_length(product_name) between 2 and 160),
    product_version text,
    status text not null default 'draft'
        check (status in (
            'draft', 'authorization_pending', 'scope_review', 'scope_revision_required',
            'approved_for_execution', 'agent_setup', 'agent_verified', 'assessment_scheduled',
            'running', 'execution_failed', 'suspended', 'results_validation', 'scoring',
            'review_pending', 'remediation_required', 'retest', 'decision_pending', 'completed')),
    requested_by uuid references identity.profiles (id) on delete set null,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (completed_at is null or started_at is not null)
);

create table assurance.assessment_scopes (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null unique references assurance.assessments (id) on delete cascade,
    scope_description text not null check (char_length(scope_description) between 10 and 8000),
    authorized_assets jsonb not null default '[]'::jsonb,
    excluded_assets jsonb not null default '[]'::jsonb,
    authorization_reference text not null,
    approved_by uuid references identity.profiles (id) on delete set null,
    approved_at timestamptz,
    created_at timestamptz not null default now(),
    check ((approved_by is null) = (approved_at is null))
);

create table assurance.assessment_agents (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    organization_id uuid not null references enterprise.organizations (id) on delete restrict,
    agent_identifier text not null unique check (char_length(agent_identifier) between 6 and 120),
    agent_version text not null,
    certificate_reference text,
    capabilities jsonb not null default '[]'::jsonb,
    status text not null default 'provisioned'
        check (status in ('provisioned', 'registration_pending', 'active', 'restricted', 'update_required', 'suspended', 'revoked')),
    last_seen_at timestamptz,
    revoked_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (revoked_at is null or status = 'revoked')
);

create table assurance.scenario_packages (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    package_version text not null,
    package_digest text not null check (package_digest ~ '^(sha256:)?[0-9a-f]{64}$'),
    signature_reference text,
    valid_from timestamptz not null default now(),
    expires_at timestamptz not null,
    status text not null default 'draft'
        check (status in ('draft', 'signed', 'issued', 'expired', 'revoked')),
    created_at timestamptz not null default now(),
    check (expires_at > valid_from)
);

create table assurance.assessment_runs (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    agent_id uuid not null references assurance.assessment_agents (id) on delete restrict,
    scenario_package_id uuid not null references assurance.scenario_packages (id) on delete restrict,
    run_number integer not null check (run_number >= 1),
    nonce_reference text not null unique,
    status text not null default 'received'
        check (status in (
            'received', 'validating', 'rejected', 'accepted', 'queued', 'running',
            'collecting_results', 'completed', 'failed', 'cancelled', 'expired')),
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    unique (assessment_id, agent_id, run_number)
);

-- Assessment/agent/package/run writes flow through the backend (org requests +
-- service-role provisioning); members read via RLS in migration 017. Authorized
-- organization representatives may INSERT their own assessment requests (policy
-- assessments_insert scopes them to owner/admin/assessment_contact).
grant select, insert on assurance.assessments to authenticated;
grant select on assurance.assessment_scopes,
    assurance.assessment_agents, assurance.scenario_packages, assurance.assessment_runs
    to authenticated;
grant all on all tables in schema assurance to service_role;
