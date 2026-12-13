-- V-SURAKSHA migration 016 — Audit events and transactional outbox.
-- Sources: Database Design V2.0 §15, DOC-13 §12, WF-006 §21, VS-SEC-005 §13.
-- Both tables are append-only from the application's perspective: RLS is enabled
-- with NO policies for anon/authenticated (deny all), and grants are given only to
-- the service role. Audit immutability is not absolute against privileged
-- infrastructure compromise (VS-SEC-005 §13.2) — export/backup controls remain
-- an operational requirement.

create schema if not exists audit;
grant usage on schema audit to service_role;

create table audit.audit_events (
    id uuid primary key default gen_random_uuid(),
    actor_user_id uuid references identity.profiles (id) on delete set null,
    actor_type text not null default 'service'
        check (actor_type in ('user', 'service', 'agent', 'system')),
    organization_id uuid references enterprise.organizations (id) on delete set null,
    action text not null check (char_length(action) between 3 and 120),
    resource_type text,
    resource_id uuid,
    request_id text,
    ip_address_protected text,
    user_agent_summary text,
    outcome text not null default 'success'
        check (outcome in ('success', 'failure', 'denied')),
    reason_code text,
    event_metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create table audit.transactional_outbox (
    id uuid primary key default gen_random_uuid(),
    event_type text not null check (char_length(event_type) between 3 and 120),
    aggregate_type text not null,
    aggregate_id uuid,
    payload jsonb not null default '{}'::jsonb,
    status text not null default 'pending'
        check (status in ('pending', 'processing', 'delivered', 'retry_scheduled', 'dead_letter')),
    attempt_count integer not null default 0 check (attempt_count >= 0),
    last_error text,
    created_at timestamptz not null default now(),
    published_at timestamptz
);

-- Append-only discipline: RLS enabled with NO client policies (deny all to
-- anon/authenticated even if grants were ever widened) and no UPDATE/DELETE
-- grants to any application role.
alter table audit.audit_events enable row level security;
alter table audit.transactional_outbox enable row level security;

grant select, insert on audit.audit_events to service_role;
grant select, insert, update on audit.transactional_outbox to service_role;
