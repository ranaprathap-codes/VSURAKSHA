-- V-SURAKSHA migration 024 — Shared AI Pipeline, Compatibility Permissions & Researcher Collab
-- Additive migration; preserves all existing tables, constraints, and data.

-- ---------------------------------------------------------------------------
-- 1. Network report channel compatibility ('phone' + 'phone_call')
-- ---------------------------------------------------------------------------

do $$
declare
    v_constraint text;
begin
    select conname into v_constraint
    from pg_constraint
    where conrelid = 'network.reports'::regclass
      and contype = 'c'
      and pg_get_constraintdef(oid) like '%channel%';
    if v_constraint is not null then
        execute format('alter table network.reports drop constraint %I', v_constraint);
    end if;
end $$;

alter table network.reports
    add constraint reports_channel_check check (
        channel is null or channel in (
            'messaging_application', 'phone', 'phone_call',
            'email', 'website', 'social_media', 'in_person', 'other'
        )
    );

-- ---------------------------------------------------------------------------
-- 2. Compatibility permissions (supports both canonical and M1 frontend/backend keys)
-- ---------------------------------------------------------------------------

insert into identity.permissions (permission_key, description) values
    ('network.report.create',      'Submit a report (M1 compatibility key)'),
    ('network.report.read_own',    'Read own reports (M1 compatibility key)'),
    ('network.report.read_review', 'Read reports in moderation scope'),
    ('network.report.moderate',    'Record human moderation decisions'),
    ('admin.users.manage',         'Manage platform users and RBAC role grants'),
    ('admin.organizations.manage', 'Approve, verify, or suspend organizations'),
    ('intelligence.analyze',       'Run and review AI threat intelligence pipelines'),
    ('disclosure.manage',          'Triage and manage coordinated vulnerability disclosures')
on conflict (permission_key) do nothing;

insert into identity.role_permissions (role_id, permission_id)
select r.id, p.id
from identity.roles r
join identity.permissions p on true
where (r.role_key = 'registered_user'  and p.permission_key in ('network.report.create', 'network.report.read_own'))
   or (r.role_key = 'moderator'        and p.permission_key in ('network.report.create', 'network.report.read_own', 'network.report.read_review', 'network.report.moderate', 'intelligence.analyze'))
   or (r.role_key = 'security_analyst' and p.permission_key in ('network.report.create', 'network.report.read_own', 'network.report.read_review', 'network.report.moderate', 'intelligence.analyze', 'disclosure.manage'))
   or (r.role_key = 'platform_admin'   and p.permission_key in ('network.report.create', 'network.report.read_own', 'network.report.read_review', 'network.report.moderate', 'admin.users.manage', 'admin.organizations.manage', 'intelligence.analyze', 'disclosure.manage'))
on conflict do nothing;

-- ---------------------------------------------------------------------------
-- 3. Shared AI Intelligence Pipeline Extensions
-- ---------------------------------------------------------------------------

do $$
declare
    v_constraint text;
begin
    select conname into v_constraint
    from pg_constraint
    where conrelid = 'intelligence.analysis_jobs'::regclass
      and contype = 'c'
      and pg_get_constraintdef(oid) like '%job_type%';
    if v_constraint is not null then
        execute format('alter table intelligence.analysis_jobs drop constraint %I', v_constraint);
    end if;
end $$;

alter table intelligence.analysis_jobs
    add constraint analysis_jobs_job_type_check check (
        job_type in (
            'classification', 'summarization', 'duplicate_detection',
            'indicator_extraction', 'correlation', 'false_report_check', 'full_pipeline'
        )
    );

alter table intelligence.analysis_results
    add column if not exists report_id uuid references network.reports (id) on delete cascade,
    add column if not exists content_sha256 text,
    add column if not exists novelty_score numeric(5,2) check (novelty_score is null or novelty_score between 0 and 100),
    add column if not exists duplicate_score numeric(5,2) check (duplicate_score is null or duplicate_score between 0 and 100),
    add column if not exists suspicious_report_score numeric(5,2) check (suspicious_report_score is null or suspicious_report_score between 0 and 100),
    add column if not exists evidence_reuse_score numeric(5,2) check (evidence_reuse_score is null or evidence_reuse_score between 0 and 100),
    add column if not exists review_priority_score numeric(5,2) check (review_priority_score is null or review_priority_score between 0 and 100),
    add column if not exists duplicate_candidates jsonb not null default '[]'::jsonb,
    add column if not exists suspicious_signals jsonb not null default '[]'::jsonb,
    add column if not exists evidence_reuse_matches jsonb not null default '[]'::jsonb,
    add column if not exists provenance jsonb not null default '{}'::jsonb,
    add column if not exists explainability jsonb not null default '{}'::jsonb;

create index if not exists idx_analysis_results_report on intelligence.analysis_results (report_id, created_at desc)
    where report_id is not null;
create index if not exists idx_analysis_results_sha256 on intelligence.analysis_results (content_sha256)
    where content_sha256 is not null;
create index if not exists idx_report_evidence_sha256 on network.report_evidence (sha256_hex)
    where sha256_hex is not null;

-- ---------------------------------------------------------------------------
-- 4. Researcher Collaboration Notes (Network + Research)
-- ---------------------------------------------------------------------------

create table if not exists network.researcher_collaborations (
    id uuid primary key default gen_random_uuid(),
    threat_id uuid references network.threats (id) on delete cascade,
    report_id uuid references network.reports (id) on delete cascade,
    author_id uuid not null references identity.profiles (id) on delete cascade,
    contribution_type text not null check (contribution_type in (
        'indicator_context', 'campaign_link', 'mitigation_note', 'evidence_verification', 'peer_review'
    )),
    title text not null check (char_length(trim(title)) between 4 and 200),
    body text not null check (char_length(trim(body)) between 10 and 8000),
    visibility text not null default 'researchers' check (visibility in ('researchers', 'public_sanitized')),
    moderation_status text not null default 'pending' check (moderation_status in ('pending', 'approved', 'rejected')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (threat_id is not null or report_id is not null)
);

drop trigger if exists touch_updated_at on network.researcher_collaborations;
create trigger touch_updated_at before update on network.researcher_collaborations
    for each row execute function shared.touch_updated_at();

alter table network.researcher_collaborations enable row level security;

create policy researcher_collab_public_read on network.researcher_collaborations
    for select to anon, authenticated
    using (visibility = 'public_sanitized' and moderation_status = 'approved');

create policy researcher_collab_author_read on network.researcher_collaborations
    for select to authenticated
    using (
        author_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

create policy researcher_collab_insert on network.researcher_collaborations
    for insert to authenticated
    with check (author_id = auth.uid() and moderation_status = 'pending');

grant select on network.researcher_collaborations to anon;
grant select, insert on network.researcher_collaborations to authenticated;
grant all on network.researcher_collaborations to service_role;
