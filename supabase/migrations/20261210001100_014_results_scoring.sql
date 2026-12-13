-- V-SURAKSHA migration 014 — Assurance: result envelopes, metrics, score snapshots,
-- confidential reports and reviewer decisions.
-- Sources: Database Design V2.0 §14.9-§14.13, DOC-13 §11.2, DOC-18 §11.
-- Result envelopes bind agent identity + package digest + nonce + sequence, so
-- mTLS-authenticated but fabricated or replayed results are detectable.

create schema if not exists assurance;

create table assurance.result_envelopes (
    id uuid primary key default gen_random_uuid(),
    assessment_run_id uuid not null references assurance.assessment_runs (id) on delete cascade,
    agent_id uuid not null references assurance.assessment_agents (id) on delete restrict,
    package_digest text not null check (package_digest ~ '^(sha256:)?[0-9a-f]{64}$'),
    result_digest text not null check (result_digest ~ '^(sha256:)?[0-9a-f]{64}$'),
    signature_reference text,
    protocol_version text not null default '1.0',
    sequence_number integer not null check (sequence_number >= 1),
    validation_status text not null default 'pending'
        check (validation_status in ('pending', 'valid', 'invalid', 'rejected')),
    rejection_reason text,
    received_at timestamptz not null default now(),
    unique (assessment_run_id, agent_id, sequence_number)
);

create table assurance.assessment_metrics (
    id uuid primary key default gen_random_uuid(),
    assessment_run_id uuid not null references assurance.assessment_runs (id) on delete cascade,
    criterion_id uuid references assurance.assessment_criteria (id) on delete set null,
    metric_name text not null check (metric_name ~ '^[a-z0-9_.]{2,80}$'),
    metric_value numeric not null,
    metric_unit text not null default 'count',
    evidence_reference text,
    created_at timestamptz not null default now(),
    unique (assessment_run_id, metric_name)
);

create table assurance.score_snapshots (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    methodology_version_id uuid not null references assurance.methodology_versions (id) on delete restrict,
    calculation_version text not null,
    score numeric(4,1) not null check (score between 0 and 10),
    score_band text check (score_band in (
        'excellent', 'strong', 'good', 'improvement_required', 'significant_weaknesses')),
    score_payload jsonb not null default '{}'::jsonb,
    calculated_at timestamptz not null default now(),
    approved_for_reporting_at timestamptz
);

create table assurance.assessment_reports (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    score_snapshot_id uuid references assurance.score_snapshots (id) on delete set null,
    report_version text not null,
    storage_bucket text not null default 'private-assessment-artifacts',
    storage_object_path text not null unique
        check (storage_object_path ~ '^organizations/[0-9a-fA-F-]{36}/assessments/[0-9a-fA-F-]{36}/[A-Za-z0-9_-]+$'),
    report_hash text check (report_hash is null or report_hash ~ '^[0-9a-f]{64}$'),
    status text not null default 'draft'
        check (status in ('draft', 'generated', 'delivered', 'acknowledged')),
    generated_at timestamptz,
    created_at timestamptz not null default now()
);

create table assurance.assessment_reviews (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    reviewer_id uuid references identity.profiles (id) on delete set null,
    review_type text not null check (review_type in ('technical', 'methodology', 'independent')),
    decision text not null check (decision in ('approve', 'request_remediation', 'reject', 'defer')),
    notes text check (char_length(notes) <= 8000),
    conflicts_declared boolean not null default false,
    created_at timestamptz not null default now()
);

grant select on assurance.result_envelopes, assurance.assessment_metrics,
    assurance.score_snapshots, assurance.assessment_reports, assurance.assessment_reviews
    to authenticated;
grant all on all tables in schema assurance to service_role;
