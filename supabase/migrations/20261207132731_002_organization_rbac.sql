-- V-SURAKSHA migration 002 — organizations, membership and tenant model
-- Fills the pre-created stub. Sources: Database Design V2.0 §6/§13, DOC-13 §5.2/§11.1,
-- canonical-register §4.2 (membership roles) / §5 (buckets).

create schema if not exists enterprise;
grant usage on schema enterprise to anon, authenticated, service_role;

create table enterprise.organizations (
    id uuid primary key default gen_random_uuid(),
    legal_name text not null check (char_length(trim(legal_name)) between 2 and 200),
    display_name text not null check (char_length(trim(display_name)) between 2 and 120),
    registration_identifier text,
    country_code text check (char_length(country_code) = 2),
    website text check (website ~* '^https?://'),
    organization_status text not null default 'pending'
        check (organization_status in ('pending', 'verified', 'suspended', 'closed')),
    verification_status text not null default 'not_started'
        check (verification_status in ('not_started', 'in_review', 'verified', 'rejected')),
    created_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Tenant-owned operational incidents (Database Design V2.0 §13.1, DOC-13 §11.1).
-- Composite uniqueness enables tenant-safe composite FKs from child tables.
create table enterprise.internal_incidents (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references enterprise.organizations (id) on delete restrict,
    title text not null check (char_length(trim(title)) between 5 and 200),
    description text check (char_length(description) <= 20000),
    incident_category text not null check (incident_category in (
        'phishing', 'impersonation', 'account_takeover', 'payment_fraud',
        'data_exposure', 'malware', 'social_engineering', 'other')),
    severity text not null default 'medium'
        check (severity in ('informational', 'low', 'medium', 'high', 'critical')),
    status text not null default 'open'
        check (status in ('open', 'investigating', 'contained', 'resolved', 'closed')),
    occurred_at timestamptz,
    created_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (organization_id, id)
);

create table enterprise.organization_members (
    organization_id uuid not null references enterprise.organizations (id) on delete cascade,
    user_id uuid not null references identity.profiles (id) on delete cascade,
    membership_role text not null default 'viewer'
        check (membership_role in ('owner', 'admin', 'analyst', 'viewer', 'assessment_contact')),
    membership_status text not null default 'invited'
        check (membership_status in ('invited', 'active', 'suspended', 'removed')),
    invited_by uuid references identity.profiles (id) on delete set null,
    joined_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    primary key (organization_id, user_id),
    check ((membership_status = 'active' and joined_at is not null) or membership_status <> 'active')
);

create table enterprise.organization_invites (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references enterprise.organizations (id) on delete cascade,
    invited_email text not null check (invited_email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    invited_by uuid references identity.profiles (id) on delete set null,
    invitation_token_hash text not null check (invitation_token_hash ~ '^[0-9a-f]{64}$'),
    membership_role text not null default 'viewer'
        check (membership_role in ('admin', 'analyst', 'viewer', 'assessment_contact')),
    status text not null default 'pending'
        check (status in ('pending', 'accepted', 'expired', 'revoked')),
    expires_at timestamptz not null,
    accepted_at timestamptz,
    accepted_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    check (expires_at > created_at),
    check (accepted_at is null or status = 'accepted')
);

create table enterprise.enterprise_settings (
    id uuid primary key default gen_random_uuid(),
    organization_id uuid not null references enterprise.organizations (id) on delete cascade,
    setting_key text not null check (setting_key ~ '^[a-z_.]{2,80}$'),
    setting_value jsonb not null,
    updated_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (organization_id, setting_key)
);

create trigger touch_updated_at before update on enterprise.organizations
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on enterprise.internal_incidents
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on enterprise.organization_members
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on enterprise.enterprise_settings
    for each row execute function shared.touch_updated_at();

-- Organization registration/membership writes are performed by the backend with the
-- service role (transactional org+owner creation); authenticated users receive only
-- the access implied by RLS policies in migration 003.
grant all on all tables in schema enterprise to service_role;
