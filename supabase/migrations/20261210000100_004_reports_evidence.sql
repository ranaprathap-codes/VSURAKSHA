-- V-SURAKSHA migration 004 — Network: reports, evidence metadata, comments.
-- Sources: canonical-register §1 (two-axis lifecycle) and §6 (canonical columns),
-- DOC-13 §6.1/§6.2, Database Design V2.0 §7.1/§7.2/§7.8.

create schema if not exists network;
grant usage on schema network to anon, authenticated, service_role;

-- A report is a submission — never automatically a verified incident (PRD §6).
-- category is enforced by CHECK against taxonomy v1; shared.categories (migration 001)
-- remains the versioned reference data that future taxonomy versions will extend.
create table network.reports (
    id uuid primary key default gen_random_uuid(),
    reporter_user_id uuid references identity.profiles (id) on delete set null,
    category text not null,
    title text not null check (char_length(trim(title)) between 5 and 180),
    description text not null check (char_length(trim(description)) between 20 and 20000),
    channel text check (channel in (
        'messaging_application', 'phone_call', 'email', 'website',
        'social_media', 'in_person', 'other')),
    region_code text check (char_length(region_code) between 2 and 8),
    is_ongoing text check (is_ongoing in ('yes', 'no', 'unsure')),
    consent_flags jsonb not null default '{}'::jsonb,
    submission_status text not null default 'submitted'
        check (submission_status in (
            'submitted', 'ai_analyzed', 'under_review', 'more_information_required',
            'verified', 'rejected', 'duplicate', 'restricted', 'resolved', 'archived')),
    visibility text not null default 'private'
        check (visibility in ('private', 'reviewer_only', 'public_sanitized')),
    occurred_at timestamptz,
    submitted_at timestamptz not null default now(),
    published_at timestamptz,
    updated_at timestamptz not null default now(),
    check (published_at is null or visibility = 'public_sanitized'),
    check (category in (
        'upi_payment_fraud', 'phishing', 'impersonation', 'fake_support',
        'investment_fraud', 'identity_abuse', 'account_takeover', 'malware',
        'data_exposure', 'social_engineering', 'vulnerability_disclosure', 'other'))
);

-- Evidence metadata lives in PostgreSQL; file bytes live in the private
-- 'private-evidence' Storage bucket (canonical-register §5).
create table network.report_evidence (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references network.reports (id) on delete cascade,
    uploaded_by uuid references identity.profiles (id) on delete set null,
    bucket_name text not null default 'private-evidence',
    object_path text not null unique
        check (object_path ~ '^reports/[0-9a-fA-F-]{36}/[0-9a-fA-F-]{36}/[A-Za-z0-9_-]+$'),
    original_filename text check (char_length(original_filename) <= 255),
    media_type text not null,
    byte_size bigint not null check (byte_size > 0),
    sha256_hex text check (sha256_hex is null or sha256_hex ~ '^[0-9a-f]{64}$'),
    scan_status text not null default 'pending'
        check (scan_status in ('pending', 'clean', 'quarantined', 'failed')),
    evidence_status text not null default 'active'
        check (evidence_status in ('active', 'restricted', 'deleted')),
    created_at timestamptz not null default now()
);

create table network.comments (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references network.reports (id) on delete cascade,
    author_id uuid references identity.profiles (id) on delete set null,
    parent_comment_id uuid references network.comments (id) on delete cascade,
    body text not null check (char_length(trim(body)) between 1 and 4000),
    visibility text not null default 'public' check (visibility in ('public', 'internal')),
    moderation_status text not null default 'pending'
        check (moderation_status in ('pending', 'approved', 'rejected')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create trigger touch_updated_at before update on network.reports
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.comments
    for each row execute function shared.touch_updated_at();

-- Reports and evidence are private by default: no grants to anon. Authenticated
-- users act on their own rows through RLS policies (migration 017).
grant select, insert, update on network.reports to authenticated;
grant select, insert, delete on network.report_evidence to authenticated;
grant select, insert on network.comments to authenticated;
grant all on all tables in schema network to service_role;
