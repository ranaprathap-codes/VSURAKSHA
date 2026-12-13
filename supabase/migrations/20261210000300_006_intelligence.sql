-- V-SURAKSHA migration 006 — Intelligence: sources, AI jobs/results, indicators,
-- indicator observations and typed threat relationships.
-- Sources: Database Design V2.0 §8, DOC-15 §8-§11, DOC-16 §11/§13/§17.
-- AI outputs are versioned, attributable, and never overwrite human decisions.

create schema if not exists intelligence;
grant usage on schema intelligence to anon, authenticated, service_role;

create table intelligence.intelligence_sources (
    id uuid primary key default gen_random_uuid(),
    source_name text not null check (char_length(source_name) between 2 and 200),
    source_type text not null check (source_type in (
        'official_advisory', 'partner_feed', 'community_report',
        'authorized_enterprise', 'synthetic')),
    source_url text check (source_url ~* '^https?://'),
    publisher text,
    trust_level text not null default 'unknown'
        check (trust_level in ('official', 'partner', 'community', 'synthetic', 'unknown')),
    license_notes text,
    content_digest text check (content_digest is null or content_digest ~ '^[0-9a-f]{64}$'),
    is_active boolean not null default true,
    last_checked_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table intelligence.analysis_jobs (
    id uuid primary key default gen_random_uuid(),
    subject_report_id uuid references network.reports (id) on delete set null,
    job_type text not null check (job_type in (
        'classification', 'summarization', 'duplicate_detection',
        'indicator_extraction', 'correlation')),
    status text not null default 'queued'
        check (status in ('queued', 'running', 'succeeded', 'failed', 'cancelled')),
    requested_by uuid references identity.profiles (id) on delete set null,
    idempotency_key text unique,
    model_name text,
    model_version text,
    prompt_version text,
    attempt_count integer not null default 0 check (attempt_count >= 0),
    error_code text,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    check (completed_at is null or started_at is not null)
);

create table intelligence.analysis_results (
    id uuid primary key default gen_random_uuid(),
    job_id uuid not null references intelligence.analysis_jobs (id) on delete cascade,
    result_version integer not null default 1,
    classification text,
    severity text check (severity in ('informational', 'low', 'medium', 'high', 'critical')),
    confidence numeric(5,2) check (confidence between 0 and 100),
    summary text,
    extracted_entities jsonb,
    reason_codes jsonb,
    created_at timestamptz not null default now(),
    unique (job_id, result_version)
);

create table intelligence.indicators (
    id uuid primary key default gen_random_uuid(),
    indicator_type text not null check (indicator_type in (
        'domain', 'url', 'ip', 'email', 'phone', 'payment_handle',
        'file_hash', 'wallet', 'vuln_id', 'other')),
    normalized_value text not null check (char_length(normalized_value) between 1 and 512),
    display_value text check (char_length(display_value) <= 512),
    normalization_version text not null default '1',
    confidence numeric(5,2) check (confidence between 0 and 100),
    status text not null default 'observed'
        check (status in ('observed', 'candidate', 'corroborated', 'disputed', 'expired', 'rejected', 'withdrawn')),
    sensitivity text not null default 'restricted'
        check (sensitivity in ('public', 'restricted')),
    first_seen_at timestamptz,
    last_seen_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (indicator_type, normalized_value)
);

create table intelligence.indicator_observations (
    id uuid primary key default gen_random_uuid(),
    indicator_id uuid not null references intelligence.indicators (id) on delete cascade,
    report_id uuid references network.reports (id) on delete set null,
    source_id uuid references intelligence.intelligence_sources (id) on delete set null,
    observed_at timestamptz,
    extraction_method text,
    created_at timestamptz not null default now()
);

create table intelligence.threat_relationships (
    id uuid primary key default gen_random_uuid(),
    source_threat_id uuid not null references network.threats (id) on delete cascade,
    target_threat_id uuid not null references network.threats (id) on delete cascade,
    relationship_type text not null,
    confidence numeric(5,2) check (confidence between 0 and 100),
    source_analysis_id uuid references intelligence.analysis_results (id) on delete set null,
    status text not null default 'suggested'
        check (status in ('suggested', 'under_review', 'accepted', 'rejected', 'disputed', 'withdrawn', 'superseded')),
    created_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    check (source_threat_id <> target_threat_id),
    unique (source_threat_id, target_threat_id, relationship_type)
);

create trigger touch_updated_at before update on intelligence.intelligence_sources
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on intelligence.indicators
    for each row execute function shared.touch_updated_at();

-- Intelligence is internal: readable by analysts via RLS (migration 017); no anon grants.
grant select on all tables in schema intelligence to authenticated;
grant all on all tables in schema intelligence to service_role;
