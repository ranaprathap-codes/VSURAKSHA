-- V-SURAKSHA migration 012 — Assurance: profiles, versioned methodologies, criteria.
-- Sources: Database Design V2.0 §14.1-§14.3, DOC-13 §11.2, WF-006 §15.3/§17.4.
-- Methodology versioning makes historical scores reproducible; old scores are never
-- silently recalculated under a changed methodology.

create schema if not exists assurance;
grant usage on schema assurance to anon, authenticated, service_role;

create table assurance.assessment_profiles (
    id uuid primary key default gen_random_uuid(),
    profile_name text not null unique check (char_length(profile_name) between 2 and 120),
    industry_type text not null check (industry_type in (
        'banking', 'fintech', 'payment_app', 'ecommerce', 'saas', 'other')),
    description text check (char_length(description) <= 4000),
    status text not null default 'draft' check (status in ('draft', 'active', 'retired')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table assurance.methodology_versions (
    id uuid primary key default gen_random_uuid(),
    version text not null unique check (version ~ '^[0-9]+\.[0-9]+(\.[0-9]+)?$'),
    methodology_name text not null check (char_length(methodology_name) between 2 and 160),
    effective_from timestamptz not null default now(),
    effective_until timestamptz,
    status text not null default 'draft'
        check (status in ('draft', 'active', 'superseded', 'retired')),
    created_at timestamptz not null default now(),
    check (effective_until is null or effective_until > effective_from)
);

create table assurance.assessment_criteria (
    id uuid primary key default gen_random_uuid(),
    methodology_version_id uuid not null references assurance.methodology_versions (id) on delete cascade,
    profile_id uuid references assurance.assessment_profiles (id) on delete cascade,
    criterion_code text not null check (criterion_code ~ '^[A-Z0-9_]{2,60}$'),
    criterion_name text not null check (char_length(criterion_name) between 2 and 160),
    weight numeric(5,2) not null check (weight between 0 and 100),
    minimum_threshold numeric check (minimum_threshold is null or minimum_threshold >= 0),
    is_mandatory boolean not null default false,
    created_at timestamptz not null default now(),
    unique (methodology_version_id, profile_id, criterion_code)
);

-- Seed the provisional V-SEC dimension structure (weights are provisional pending
-- expert calibration — PRD §7 / WF-006 §17; recorded here as starting data).
insert into assurance.assessment_profiles (profile_name, industry_type, description, status) values
    ('fintech_default_v1', 'fintech',
     'Provisional default profile for fintech organizations in the controlled pilot.', 'draft');

create trigger touch_updated_at before update on assurance.assessment_profiles
    for each row execute function shared.touch_updated_at();

grant select on all tables in schema assurance to authenticated;
grant all on all tables in schema assurance to service_role;
