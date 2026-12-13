-- V-SURAKSHA migration 001 — shared foundation + identity/RBAC
-- Fills the pre-created stub (supabase migration new, 2026-12-07).
-- Sources: Database Design V2.0 §5, DOC-13 §4/§5, canonical-register §3/§4, decision-register D-003/D-005.
-- No extensions required: gen_random_uuid() is built in (PostgreSQL 13+).

create schema if not exists shared;
create schema if not exists identity;

grant usage on schema shared, identity to anon, authenticated, service_role;

-- ---------------------------------------------------------------- shared ----

-- Keeps updated_at current on mutable tables. Append-only tables (token_ledger,
-- audit_events, outbox, decision history) intentionally do NOT get this trigger.
create or replace function shared.touch_updated_at()
returns trigger
language plpgsql
as $$
begin
    -- clock_timestamp() (not now()): now() is fixed for the whole transaction,
    -- which would make same-transaction updates indistinguishable.
    new.updated_at := clock_timestamp();
    return new;
end;
$$;

revoke all on function shared.touch_updated_at() from public;

-- Canonical report/threat taxonomy (canonical-register §3). Versioned reference
-- data; the CHECK on network.reports.category enforces the active version's keys.
create table shared.categories (
    id uuid primary key default gen_random_uuid(),
    taxonomy_version integer not null default 1,
    category_key text not null,
    label text not null,
    prd_group text not null,
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    unique (taxonomy_version, category_key),
    check (char_length(category_key) between 3 and 64)
);

insert into shared.categories (taxonomy_version, category_key, label, prd_group) values
    (1, 'upi_payment_fraud',        'UPI / payment fraud',               'financial_fraud'),
    (1, 'phishing',                 'Phishing',                          'financial_fraud'),
    (1, 'impersonation',            'Impersonation',                     'financial_fraud'),
    (1, 'fake_support',             'Fake customer support / helpdesk',  'financial_fraud'),
    (1, 'investment_fraud',         'Investment / financial deception',  'financial_fraud'),
    (1, 'identity_abuse',           'Identity abuse',                    'financial_fraud'),
    (1, 'account_takeover',         'Account takeover',                  'cyber_incidents'),
    (1, 'malware',                  'Malware-related incidents',         'cyber_incidents'),
    (1, 'data_exposure',            'Data exposure',                     'cyber_incidents'),
    (1, 'social_engineering',       'Social engineering',                'cyber_incidents'),
    (1, 'vulnerability_disclosure', 'Vulnerability disclosure',          'security_intelligence'),
    (1, 'other',                    'Other / unknown',                   'other');

-- ------------------------------------------------------------- identity ----

create table identity.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    display_name text not null check (char_length(trim(display_name)) between 1 and 80),
    username text unique check (char_length(username) between 3 and 40),
    avatar_object_path text,
    bio text check (char_length(bio) <= 500),
    account_status text not null default 'active'
        check (account_status in ('active', 'restricted', 'suspended', 'closed')),
    preferred_locale text not null default 'en' check (char_length(preferred_locale) = 2),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table identity.roles (
    id uuid primary key default gen_random_uuid(),
    role_key text not null unique check (role_key ~ '^[a-z_]{2,60}$'),
    display_name text not null,
    description text,
    is_system_role boolean not null default false,
    created_at timestamptz not null default now()
);

create table identity.permissions (
    id uuid primary key default gen_random_uuid(),
    permission_key text not null unique check (permission_key ~ '^[a-z_.]{3,80}$'),
    description text not null,
    created_at timestamptz not null default now()
);

create table identity.role_permissions (
    role_id uuid not null references identity.roles (id) on delete cascade,
    permission_id uuid not null references identity.permissions (id) on delete cascade,
    created_at timestamptz not null default now(),
    primary key (role_id, permission_id)
);

create table identity.user_roles (
    user_id uuid not null references identity.profiles (id) on delete cascade,
    role_id uuid not null references identity.roles (id) on delete restrict,
    granted_by uuid references identity.profiles (id) on delete set null,
    granted_at timestamptz not null default now(),
    expires_at timestamptz,
    revoked_at timestamptz,
    primary key (user_id, role_id),
    check (expires_at is null or expires_at > granted_at),
    check (revoked_at is null or revoked_at >= granted_at)
);

create trigger touch_updated_at before update on identity.profiles
    for each row execute function shared.touch_updated_at();

-- Seed: global roles (canonical-register §4.1; D-003 removes contributor/researcher
-- as global roles — they become earned reputation tiers in a later release).
insert into identity.roles (role_key, display_name, description, is_system_role) values
    ('registered_user',      'Registered User',        'Authenticated user who may submit reports (D-003).', true),
    ('moderator',            'Moderator',              'Reviews community reports and records verification decisions.', true),
    ('security_analyst',     'Security Analyst',       'Analyzes threat intelligence and correlates relationships.', true),
    ('platform_admin',       'Platform Administrator', 'Manages platform operations; break-glass access is audited.', true),
    ('assessment_reviewer',  'Assessment Reviewer',    'Reviews assessment evidence and results.', true),
    ('independent_expert',   'Independent Expert',     'Independently reviews certification evidence.', true);

-- Seed: starter permission catalogue (VS-SEC-005 §6.3 naming style).
insert into identity.permissions (permission_key, description) values
    ('report.create',                      'Submit a threat report'),
    ('report.moderate',                    'Review and decide community reports'),
    ('report.publish',                     'Approve publication of verified intelligence'),
    ('threats.read.public',                'Read public threat projections'),
    ('threats.read.internal',              'Read internal intelligence records'),
    ('threats.publish',                    'Publish threat records'),
    ('disclosure.read.assigned',           'Read assigned vulnerability disclosures'),
    ('awareness.content.manage',           'Manage awareness articles and quizzes'),
    ('enterprise.members.manage',          'Manage organization membership'),
    ('lab.scenario.manage',                'Manage simulation scenarios'),
    ('assurance.assessment.read',          'Read authorized assessments'),
    ('assurance.assessment.review',        'Review assessment evidence'),
    ('assurance.certification.approve',    'Approve certification decisions'),
    ('audit.read',                         'Read audit events'),
    ('audit.export',                       'Export audit events');

-- Seed: role → permission mapping (starting matrix; reconciled with VS-SEC-005 §6.2
-- as corrected by D-003: registered_user may submit reports).
insert into identity.role_permissions (role_id, permission_id)
select r.id, p.id
from identity.roles r
join identity.permissions p on true
where (r.role_key = 'registered_user'     and p.permission_key in ('report.create', 'threats.read.public'))
   or (r.role_key = 'moderator'           and p.permission_key in ('report.moderate', 'report.publish', 'threats.read.public', 'threats.read.internal'))
   or (r.role_key = 'security_analyst'    and p.permission_key in ('report.moderate', 'threats.read.public', 'threats.read.internal', 'threats.publish'))
   or (r.role_key = 'platform_admin'      and p.permission_key in ('report.create', 'report.moderate', 'report.publish', 'threats.read.public', 'threats.read.internal', 'threats.publish', 'disclosure.read.assigned', 'awareness.content.manage', 'lab.scenario.manage', 'assurance.assessment.read', 'audit.read', 'audit.export'))
   or (r.role_key = 'assessment_reviewer' and p.permission_key in ('assurance.assessment.read', 'assurance.assessment.review'))
   or (r.role_key = 'independent_expert'  and p.permission_key in ('assurance.assessment.read', 'assurance.certification.approve'));

-- ------------------------------------------------------------- grants ------
-- Coarse schema-level grants; row access is filtered by RLS (migration 003).
grant select on identity.roles, identity.permissions, identity.role_permissions to authenticated;
grant select, insert, update on identity.profiles to authenticated;
grant select on identity.user_roles to authenticated;
grant all on all tables in schema shared, identity to service_role;
