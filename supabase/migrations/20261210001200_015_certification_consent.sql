-- V-SURAKSHA migration 015 — Assurance: certification decisions, publication
-- consents, certifications and certification events.
-- Sources: Database Design V2.0 §14.14-§14.16, DOC-13 §11.2, WF-006 §18/§19.
-- Assessment completion alone never grants certification; scores are private by
-- default and publication requires explicit, scoped, revocable consent.

create schema if not exists assurance;

create table assurance.certification_decisions (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    decision text not null check (decision in ('approve', 'reject', 'defer', 'request_more_evidence')),
    decision_reason text not null check (char_length(decision_reason) between 10 and 4000),
    decision_reference text,
    created_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now()
);

create table assurance.publication_consents (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null references assurance.assessments (id) on delete cascade,
    organization_id uuid not null references enterprise.organizations (id) on delete restrict,
    consented_by uuid references identity.profiles (id) on delete set null,
    publication_scope jsonb not null default '{}'::jsonb,
    consent_version text not null default '1',
    status text not null default 'not_requested'
        check (status in ('not_requested', 'requested', 'granted', 'declined', 'published', 'withdrawal_requested', 'withdrawn')),
    consented_at timestamptz,
    withdrawn_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check ((consented_at is null) = (status in ('not_requested', 'requested', 'declined', 'withdrawal_requested', 'withdrawn')) or status = 'granted' or status = 'published'),
    check (withdrawn_at is null or status = 'withdrawn')
);

create table assurance.certifications (
    id uuid primary key default gen_random_uuid(),
    assessment_id uuid not null unique references assurance.assessments (id) on delete restrict,
    organization_id uuid not null references enterprise.organizations (id) on delete restrict,
    certification_reference text not null unique
        check (certification_reference ~ '^VSC-[0-9]{6,}$'),
    product_name text not null,
    scope_summary text not null check (char_length(scope_summary) between 10 and 2000),
    issued_at timestamptz not null default now(),
    expires_at timestamptz not null,
    status text not null default 'active'
        check (status in ('active', 'suspended', 'revoked', 'expired')),
    revoked_at timestamptz,
    created_at timestamptz not null default now(),
    check (expires_at > issued_at),
    check (revoked_at is null or status = 'revoked')
);

create table assurance.certification_events (
    id uuid primary key default gen_random_uuid(),
    certification_id uuid not null references assurance.certifications (id) on delete cascade,
    event_type text not null check (event_type in (
        'issued', 'suspended', 'reinstated', 'revoked', 'expired', 'renewed')),
    actor uuid references identity.profiles (id) on delete set null,
    reason text,
    created_at timestamptz not null default now()
);

create trigger touch_updated_at before update on assurance.publication_consents
    for each row execute function shared.touch_updated_at();

grant select on assurance.certification_decisions, assurance.publication_consents,
    assurance.certifications, assurance.certification_events to authenticated;
grant all on all tables in schema assurance to service_role;
