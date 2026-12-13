-- V-SURAKSHA migration 007 — Verification: review cases, append-only decisions,
-- appeals, trusted sources and authority referrals.
-- Sources: Database Design V2.0 §9, WF-006 §5/§8/§22, DOC-13 §8.1/§8.2.

create schema if not exists verification;
grant usage on schema verification to anon, authenticated, service_role;

create table verification.review_cases (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references network.reports (id) on delete cascade,
    assigned_reviewer_id uuid references identity.profiles (id) on delete set null,
    priority text not null default 'medium'
        check (priority in ('low', 'medium', 'high', 'urgent')),
    status text not null default 'pending'
        check (status in (
            'pending', 'assigned', 'in_review', 'more_information_required',
            'approved', 'rejected', 'escalated', 'closed')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    closed_at timestamptz
);

-- Append-only decision history: corrections create NEW decisions, never edits (DOC-13 §8.1).
create table verification.review_decisions (
    id uuid primary key default gen_random_uuid(),
    review_case_id uuid not null references verification.review_cases (id) on delete cascade,
    reviewer_id uuid references identity.profiles (id) on delete set null,
    decision text not null check (decision in (
        'accept_for_publication', 'request_more_information', 'reject',
        'mark_duplicate', 'restrict', 'escalate')),
    reason_code text not null,
    review_notes text check (char_length(review_notes) <= 4000),
    created_at timestamptz not null default now()
);

create table verification.appeals (
    id uuid primary key default gen_random_uuid(),
    review_case_id uuid not null references verification.review_cases (id) on delete cascade,
    submitted_by uuid references identity.profiles (id) on delete set null,
    reason text not null check (char_length(reason) between 10 and 4000),
    status text not null default 'submitted'
        check (status in ('submitted', 'pending_review', 'upheld', 'overturned', 'more_information_required', 'closed')),
    assigned_reviewer_id uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    resolved_at timestamptz
);

create table verification.trusted_sources (
    id uuid primary key default gen_random_uuid(),
    source_name text not null check (char_length(source_name) between 2 and 200),
    source_type text not null check (source_type in (
        'official', 'partner', 'community', 'researcher')),
    source_url text check (source_url ~* '^https?://'),
    verification_status text not null default 'pending'
        check (verification_status in ('pending', 'approved', 'rejected', 'retired')),
    approved_by uuid references identity.profiles (id) on delete set null,
    approved_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Referrals are never transmitted automatically; external submission is a separate
-- audited operation (DOC-14 §8.4). Drafts live here with referral_status='proposed'.
create table verification.authority_referrals (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null references network.reports (id) on delete cascade,
    referral_type text not null check (referral_type in (
        'cybercrime_portal', 'bank_fraud_team', 'sector_cert', 'other')),
    destination_reference text,
    approved_by uuid references identity.profiles (id) on delete set null,
    referral_status text not null default 'proposed'
        check (referral_status in ('proposed', 'approved', 'submitted', 'acknowledged', 'closed')),
    submitted_at timestamptz,
    created_at timestamptz not null default now()
);

create trigger touch_updated_at before update on verification.review_cases
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on verification.appeals
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on verification.trusted_sources
    for each row execute function shared.touch_updated_at();

-- Review workflow data: reviewer roles access via RLS (migration 017). No anon grants.
grant select, update on verification.review_cases to authenticated;
grant select, insert on verification.review_decisions to authenticated;
grant select, insert, update on verification.appeals to authenticated;
grant select on verification.trusted_sources, verification.authority_referrals to authenticated;
grant all on all tables in schema verification to service_role;
