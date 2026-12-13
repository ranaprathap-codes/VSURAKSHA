-- V-SURAKSHA migration 011 — Lab: scenarios, simulation runs, nodes, edges, events.
-- Sources: DOC-17 §5-§9/§16, DOC-13 §10, tech.md §8.3/§8.4.
-- The server is authoritative: events persist before broadcast with unique
-- (run_id, sequence_number); the browser is only a projection.

create schema if not exists lab;
grant usage on schema lab to anon, authenticated, service_role;

create table lab.scenarios (
    id uuid primary key default gen_random_uuid(),
    scenario_key text not null check (scenario_key ~ '^[a-z0-9_-]{3,80}$'),
    scenario_version integer not null default 1,
    scenario_type text not null check (scenario_type in ('public_educational', 'internal_detection', 'enterprise_defensive')),
    title text not null check (char_length(trim(title)) between 5 and 200),
    description text check (char_length(description) <= 10000),
    objective text,
    difficulty text not null default 'easy' check (difficulty in ('easy', 'medium', 'hard')),
    is_published boolean not null default false,
    synthetic_data_only boolean not null default true,
    data_classification text not null default 'public' check (data_classification in ('public', 'internal', 'confidential')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (scenario_key, scenario_version)
);

create table lab.simulation_runs (
    id uuid primary key default gen_random_uuid(),
    scenario_id uuid not null references lab.scenarios (id) on delete restrict,
    scenario_version integer not null,
    run_type text not null check (run_type in ('public_educational', 'internal_detection', 'enterprise_defensive')),
    organization_id uuid references enterprise.organizations (id) on delete restrict,
    started_by uuid references identity.profiles (id) on delete set null,
    run_status text not null default 'draft'
        check (run_status in ('draft', 'queued', 'initializing', 'running', 'paused', 'completed', 'failed', 'cancelled', 'expired')),
    engine_version text,
    configuration_digest text check (configuration_digest is null or configuration_digest ~ '^[0-9a-f]{64}$'),
    started_at timestamptz,
    ended_at timestamptz,
    created_at timestamptz not null default now(),
    check (ended_at is null or started_at is not null),
    -- Enterprise runs must be tenant-owned (DOC-17 §11.4).
    check (run_type <> 'enterprise_defensive' or organization_id is not null)
);

create table lab.simulation_nodes (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references lab.simulation_runs (id) on delete cascade,
    node_key text not null check (node_key ~ '^[a-zA-Z0-9_-]{1,80}$'),
    node_type text not null check (node_type in (
        'user', 'device', 'application', 'gateway', 'database',
        'detector', 'firewall', 'monitor', 'other')),
    display_label text not null check (char_length(display_label) between 1 and 120),
    status text not null default 'idle'
        check (status in ('idle', 'active', 'observed', 'flagged', 'blocked', 'contained', 'resolved', 'failed', 'unknown')),
    risk_level text not null default 'informational'
        check (risk_level in ('informational', 'low', 'medium', 'high', 'critical')),
    position jsonb,
    created_seq bigint not null default 0,
    updated_seq bigint not null default 0,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (run_id, node_key)
);

create table lab.simulation_edges (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references lab.simulation_runs (id) on delete cascade,
    source_node_key text not null,
    target_node_key text not null,
    edge_type text not null check (edge_type in ('connection', 'data_flow', 'attack_path', 'detection_link', 'other')),
    status text not null default 'active' check (status in ('active', 'removed', 'blocked')),
    created_seq bigint not null default 0,
    removed_seq bigint,
    created_at timestamptz not null default now(),
    unique (run_id, source_node_key, target_node_key, edge_type),
    foreign key (run_id, source_node_key) references lab.simulation_nodes (run_id, node_key) on delete cascade,
    foreign key (run_id, target_node_key) references lab.simulation_nodes (run_id, node_key) on delete cascade
);

create table lab.simulation_events (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references lab.simulation_runs (id) on delete cascade,
    sequence_number bigint not null check (sequence_number >= 1),
    occurred_at timestamptz not null default now(),
    event_type text not null check (event_type in (
        'run.created', 'run.started', 'run.paused', 'run.resumed', 'run.step_completed',
        'run.completed', 'run.failed', 'node.created', 'node.state_changed', 'node.removed',
        'edge.created', 'edge.state_changed', 'edge.removed', 'signal.generated',
        'signal.observed', 'alert.raised', 'alert.acknowledged', 'control.action_recorded',
        'metric.updated', 'snapshot.created')),
    scenario_step_id text,
    correlation_id uuid,
    causation_id uuid,
    related_node_keys text[] not null default '{}',
    severity text check (severity in ('informational', 'low', 'medium', 'high', 'critical')),
    payload jsonb not null default '{}'::jsonb,
    schema_version text not null default '1.0',
    created_at timestamptz not null default now(),
    unique (run_id, sequence_number)
);

create table lab.simulation_commands (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references lab.simulation_runs (id) on delete cascade,
    issued_by uuid references identity.profiles (id) on delete set null,
    command_type text not null check (command_type in ('pause', 'resume', 'step', 'cancel')),
    status text not null default 'requested'
        check (status in ('requested', 'accepted', 'rejected', 'executed')),
    reason text,
    requested_at timestamptz not null default now(),
    resolved_at timestamptz
);

create table lab.simulation_snapshots (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references lab.simulation_runs (id) on delete cascade,
    sequence_number bigint not null,
    snapshot_payload jsonb not null,
    created_at timestamptz not null default now(),
    unique (run_id, sequence_number)
);

-- Results distinguish measured values from not_run/not_applicable/inconclusive/invalid;
-- missing evidence is never silently converted to zero (DOC-17 §12.2).
create table lab.simulation_results (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null unique references lab.simulation_runs (id) on delete cascade,
    status text not null default 'not_run'
        check (status in ('not_run', 'not_applicable', 'inconclusive', 'invalid', 'measured')),
    result_payload jsonb not null default '{}'::jsonb,
    completed_at timestamptz,
    created_at timestamptz not null default now()
);

create table lab.simulation_metrics (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references lab.simulation_runs (id) on delete cascade,
    metric_name text not null check (metric_name ~ '^[a-z0-9_.]{2,80}$'),
    metric_value numeric not null,
    metric_unit text not null default 'count',
    rubric_version text not null default '1',
    calculated_at timestamptz not null default now(),
    unique (run_id, metric_name, rubric_version)
);

create trigger touch_updated_at before update on lab.scenarios
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on lab.simulation_runs
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on lab.simulation_nodes
    for each row execute function shared.touch_updated_at();

-- Public learners read published public scenarios and their own runs; enterprise
-- tenants read their own runs via RLS (migration 017). Event/command writes are
-- service-only (the browser can never author authoritative events).
grant select on lab.scenarios to anon, authenticated;
grant select, insert, update on lab.simulation_runs to authenticated;
grant select on lab.simulation_nodes, lab.simulation_edges, lab.simulation_events,
    lab.simulation_snapshots, lab.simulation_results, lab.simulation_metrics to authenticated;
grant select, insert on lab.simulation_commands to authenticated;
grant all on all tables in schema lab to service_role;
