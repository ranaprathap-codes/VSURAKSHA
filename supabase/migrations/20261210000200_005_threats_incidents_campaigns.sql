-- V-SURAKSHA migration 005 — Network: threats, incidents, campaigns and typed links.
-- Sources: DOC-13 §6.3-§6.5, DOC-16 §5/§9-§13, Database Design V2.0 §7.3-§7.7.
-- Reports, incidents, threats and campaigns remain distinct entities joined by
-- explicit link tables (no polymorphic references).

create sequence network.threat_display_number_seq start 1;

create table network.threats (
    id uuid primary key default gen_random_uuid(),
    threat_number bigint not null default nextval('network.threat_display_number_seq'),
    threat_id text generated always as ('VS-' || lpad(threat_number::text, 6, '0')) stored,
    title text not null check (char_length(trim(title)) between 5 and 200),
    summary text not null check (char_length(summary) between 10 and 4000),
    threat_type text not null,
    severity text not null default 'medium'
        check (severity in ('informational', 'low', 'medium', 'high', 'critical')),
    confidence numeric(5,2) not null default 0 check (confidence between 0 and 100),
    verification_status text not null default 'under_investigation'
        check (verification_status in (
            'community_report', 'under_investigation', 'verified', 'rejected', 'resolved')),
    publication_status text not null default 'private'
        check (publication_status in ('private', 'public')),
    first_observed_at timestamptz,
    last_observed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (threat_number),
    unique (threat_id),
    check (last_observed_at is null or first_observed_at is null or last_observed_at >= first_observed_at)
);

alter sequence network.threat_display_number_seq owned by network.threats.threat_number;

create table network.incidents (
    id uuid primary key default gen_random_uuid(),
    incident_reference text not null unique
        check (incident_reference ~ '^VI-[0-9]{6,}$'),
    title text not null check (char_length(trim(title)) between 5 and 200),
    description text check (char_length(description) <= 10000),
    incident_status text not null default 'open'
        check (incident_status in ('open', 'investigating', 'contained', 'resolved', 'closed')),
    confidence numeric(5,2) check (confidence between 0 and 100),
    region_code text check (char_length(region_code) between 2 and 8),
    first_seen_at timestamptz,
    last_seen_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table network.campaigns (
    id uuid primary key default gen_random_uuid(),
    campaign_reference text not null unique
        check (campaign_reference ~ '^VC-[0-9]{6,}$'),
    title text not null check (char_length(trim(title)) between 5 and 200),
    summary text not null check (char_length(summary) between 10 and 4000),
    campaign_status text not null default 'emerging'
        check (campaign_status in ('emerging', 'active', 'dormant', 'closed', 'disputed')),
    confidence numeric(5,2) not null default 0 check (confidence between 0 and 100),
    first_observed_at timestamptz,
    last_observed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Report ↔ threat: many-to-many (a report may relate to multiple patterns).
create table network.report_threat_links (
    report_id uuid not null references network.reports (id) on delete cascade,
    threat_id uuid not null references network.threats (id) on delete restrict,
    link_reason text not null,
    linked_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    primary key (report_id, threat_id)
);

-- Incident ↔ threat: an incident may exhibit multiple patterns.
create table network.incident_threat_links (
    incident_id uuid not null references network.incidents (id) on delete cascade,
    threat_id uuid not null references network.threats (id) on delete restrict,
    relationship_type text not null,
    confidence numeric(5,2) check (confidence between 0 and 100),
    created_at timestamptz not null default now(),
    primary key (incident_id, threat_id)
);

-- Incident ↔ report: which submissions describe a specific occurrence.
create table network.incident_report_links (
    incident_id uuid not null references network.incidents (id) on delete cascade,
    report_id uuid not null references network.reports (id) on delete cascade,
    relationship_type text not null,
    confidence numeric(5,2) check (confidence between 0 and 100),
    linked_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now(),
    primary key (incident_id, report_id)
);

-- Threat ↔ campaign: campaigns group related incidents/patterns; never attribution (DOC-16 §12.3).
create table network.threat_campaign_links (
    threat_id uuid not null references network.threats (id) on delete cascade,
    campaign_id uuid not null references network.campaigns (id) on delete restrict,
    relationship_reason text not null,
    confidence numeric(5,2) check (confidence between 0 and 100),
    created_at timestamptz not null default now(),
    primary key (threat_id, campaign_id)
);

create trigger touch_updated_at before update on network.threats
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.incidents
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.campaigns
    for each row execute function shared.touch_updated_at();

-- Threats/campaigns are analyst-owned records; public visibility is enforced by RLS
-- (migration 017: only public + verified/resolved reach anon). The public website
-- renders the threat feed for visitors, so anon receives SELECT on threats and the
-- policy filters rows; incidents/campaigns remain internal until I-16 is decided.
grant select on network.threats to anon, authenticated;
grant select on network.incidents, network.campaigns to authenticated;
grant all on all tables in schema network to service_role;
grant usage, select on sequence network.threat_display_number_seq to service_role;
