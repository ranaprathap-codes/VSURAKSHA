-- V-SURAKSHA migration 008 — Private vulnerability disclosure workflow.
-- Sources: Database Design V2.0 §10, WF-006 §9, DOC-13 §8.3, VS-SEC-005 §14.
-- Private by default; never exposed through public report endpoints. Unpatched
-- details must not become public without an approved coordinated disclosure.

create schema if not exists disclosure;
grant usage on schema disclosure to anon, authenticated, service_role;

create table disclosure.disclosure_reports (
    id uuid primary key default gen_random_uuid(),
    researcher_id uuid references identity.profiles (id) on delete set null,
    affected_organization_id uuid references enterprise.organizations (id) on delete set null,
    title text not null check (char_length(trim(title)) between 5 and 200),
    description text not null check (char_length(description) between 20 and 40000),
    severity text not null default 'medium'
        check (severity in ('informational', 'low', 'medium', 'high', 'critical')),
    status text not null default 'submitted'
        check (status in (
            'submitted', 'received', 'triaging', 'needs_information', 'accepted', 'rejected',
            'assigned', 'organization_notified', 'remediation_in_progress', 'ready_for_retest',
            'retested', 'resolved', 'disclosure_review', 'approved_for_publication',
            'remain_private', 'closed')),
    submitted_at timestamptz not null default now(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table disclosure.disclosure_evidence (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    uploaded_by uuid references identity.profiles (id) on delete set null,
    bucket_name text not null default 'private-disclosure-evidence',
    object_path text not null unique
        check (object_path ~ '^disclosures/[0-9a-fA-F-]{36}/[0-9a-fA-F-]{36}/[A-Za-z0-9_-]+$'),
    original_filename text check (char_length(original_filename) <= 255),
    media_type text not null,
    byte_size bigint not null check (byte_size > 0),
    file_hash text check (file_hash is null or file_hash ~ '^[0-9a-f]{64}$'),
    scan_status text not null default 'pending'
        check (scan_status in ('pending', 'clean', 'quarantined', 'failed')),
    created_at timestamptz not null default now()
);

create table disclosure.disclosure_assets (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    asset_identifier text not null,
    asset_type text not null check (asset_type in (
        'web_application', 'api', 'mobile_app', 'infrastructure', 'other')),
    authorization_scope text not null,
    created_at timestamptz not null default now()
);

create table disclosure.disclosure_triage_events (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    reviewer_id uuid references identity.profiles (id) on delete set null,
    decision text not null check (decision in ('accepted', 'rejected', 'needs_information')),
    severity_assessment text check (severity_assessment in ('informational', 'low', 'medium', 'high', 'critical')),
    notes text check (char_length(notes) <= 4000),
    created_at timestamptz not null default now()
);

create table disclosure.disclosure_assignments (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    assigned_to uuid references identity.profiles (id) on delete set null,
    assigned_by uuid references identity.profiles (id) on delete set null,
    status text not null default 'active' check (status in ('active', 'completed')),
    created_at timestamptz not null default now()
);

create table disclosure.disclosure_communications (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    sender_id uuid references identity.profiles (id) on delete set null,
    recipient_type text not null check (recipient_type in ('researcher', 'organization', 'internal')),
    message_reference text,
    communication_status text not null default 'recorded'
        check (communication_status in ('drafted', 'recorded', 'sent', 'failed')),
    created_at timestamptz not null default now()
);

create table disclosure.disclosure_remediation_events (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    organization_id uuid references enterprise.organizations (id) on delete set null,
    status text not null check (status in ('notified', 'in_progress', 'fixed', 'wont_fix', 'deferred')),
    remediation_summary text check (char_length(remediation_summary) <= 4000),
    completed_at timestamptz,
    created_at timestamptz not null default now()
);

create table disclosure.disclosure_retests (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    reviewer_id uuid references identity.profiles (id) on delete set null,
    result text not null check (result in ('pass', 'fail', 'inconclusive')),
    notes text check (char_length(notes) <= 4000),
    tested_at timestamptz not null
);

create table disclosure.disclosure_publication_approvals (
    id uuid primary key default gen_random_uuid(),
    disclosure_report_id uuid not null references disclosure.disclosure_reports (id) on delete cascade,
    approved_by uuid references identity.profiles (id) on delete set null,
    publication_scope text not null,
    approval_status text not null check (approval_status in ('approved', 'rejected')),
    approved_at timestamptz not null
);

create trigger touch_updated_at before update on disclosure.disclosure_reports
    for each row execute function shared.touch_updated_at();

-- Disclosure data is restricted: no anon access; researchers/reviewers gain access
-- only through RLS policies (migration 017) bound to their submissions/assignments.
grant select, insert, update on disclosure.disclosure_reports to authenticated;
grant select, insert on disclosure.disclosure_evidence to authenticated;
grant select, insert on disclosure.disclosure_communications to authenticated;
grant all on all tables in schema disclosure to service_role;
