-- V-SURAKSHA migration 023 — Scam Solution Exchange
-- Collaborative scam reporting, organization investigation & attribution,
-- community/researcher solutions, human verification & separate publication,
-- evidence, updates/corrections/publication history, discussions, ratings & notifications.
--
-- Preserves all existing schemas, canonical report lifecycle, RLS isolation,
-- and append-only audit/outbox guarantees.

-- ---------------------------------------------------------------------------
-- 1. Display sequence for public solution references (SOL-000001)
-- ---------------------------------------------------------------------------

create sequence if not exists network.solution_display_number_seq start 1;

-- ---------------------------------------------------------------------------
-- 2. Exchange Cases & Traceable 7-Stage Workflow
--    Reported -> Investigating -> Organization Responded -> Solution Submitted
--    -> Verified -> Published -> Resolved
-- ---------------------------------------------------------------------------

create table network.exchange_cases (
    id uuid primary key default gen_random_uuid(),
    report_id uuid not null unique references network.reports (id) on delete cascade,
    workflow_stage text not null default 'reported'
        check (workflow_stage in (
            'reported',
            'investigating',
            'organization_responded',
            'solution_submitted',
            'verified',
            'published',
            'resolved'
        )),
    assigned_organization_id uuid references enterprise.organizations (id) on delete set null,
    -- Victim-safe redacted brief shared with investigating organizations (never raw PII)
    sanitized_case_brief text check (char_length(sanitized_case_brief) <= 4000),
    reported_at timestamptz not null default now(),
    investigating_at timestamptz,
    organization_responded_at timestamptz,
    solution_submitted_at timestamptz,
    verified_at timestamptz,
    published_at timestamptz,
    resolved_at timestamptz,
    resolved_by uuid references identity.profiles (id) on delete set null,
    resolution_summary text check (char_length(resolution_summary) <= 4000),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table network.exchange_case_assignments (
    id uuid primary key default gen_random_uuid(),
    exchange_case_id uuid not null references network.exchange_cases (id) on delete cascade,
    organization_id uuid not null references enterprise.organizations (id) on delete cascade,
    assignment_status text not null default 'assigned'
        check (assignment_status in ('assigned', 'investigating', 'responded', 'completed', 'declined')),
    assigned_by uuid references identity.profiles (id) on delete set null,
    claimed_by uuid references identity.profiles (id) on delete set null,
    investigation_notes text check (char_length(investigation_notes) <= 4000),
    assigned_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (exchange_case_id, organization_id)
);

-- Append-only traceability timeline for every report's investigation & resolution
create table network.exchange_timeline_events (
    id uuid primary key default gen_random_uuid(),
    exchange_case_id uuid not null references network.exchange_cases (id) on delete cascade,
    report_id uuid not null references network.reports (id) on delete cascade,
    from_stage text check (from_stage is null or from_stage in (
        'reported', 'investigating', 'organization_responded',
        'solution_submitted', 'verified', 'published', 'resolved'
    )),
    to_stage text not null check (to_stage in (
        'reported', 'investigating', 'organization_responded',
        'solution_submitted', 'verified', 'published', 'resolved'
    )),
    event_type text not null check (char_length(trim(event_type)) between 3 and 80),
    actor_user_id uuid references identity.profiles (id) on delete set null,
    organization_id uuid references enterprise.organizations (id) on delete set null,
    summary text not null check (char_length(trim(summary)) between 3 and 500),
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- 3. Authorized Organization Responses
-- ---------------------------------------------------------------------------

create table network.organization_responses (
    id uuid primary key default gen_random_uuid(),
    exchange_case_id uuid not null references network.exchange_cases (id) on delete cascade,
    report_id uuid not null references network.reports (id) on delete cascade,
    organization_id uuid not null references enterprise.organizations (id) on delete restrict,
    author_user_id uuid references identity.profiles (id) on delete set null,
    response_type text not null check (response_type in (
        'acknowledgment', 'investigation_update', 'corrective_action',
        'recovery_guidance', 'prevention_advisory'
    )),
    title text not null check (char_length(trim(title)) between 5 and 200),
    body text not null check (char_length(trim(body)) between 20 and 10000),
    corrective_actions jsonb not null default '[]'::jsonb,
    contains_sensitive_claims boolean not null default false,
    sensitive_claim_flags jsonb not null default '[]'::jsonb,
    review_status text not null default 'pending_review'
        check (review_status in ('pending_review', 'verified', 'changes_requested', 'rejected')),
    visibility text not null default 'case_participants'
        check (visibility in ('case_participants', 'public_sanitized')),
    reviewed_by uuid references identity.profiles (id) on delete set null,
    reviewed_at timestamptz,
    review_notes text check (char_length(review_notes) <= 4000),
    published_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (published_at is null or (visibility = 'public_sanitized' and review_status = 'verified'))
);

-- ---------------------------------------------------------------------------
-- 4. Scam Solutions (Organization-Verified vs Community Suggestions)
-- ---------------------------------------------------------------------------

create table network.scam_solutions (
    id uuid primary key default gen_random_uuid(),
    solution_number bigint not null default nextval('network.solution_display_number_seq'),
    solution_ref text generated always as ('SOL-' || lpad(solution_number::text, 6, '0')) stored,
    exchange_case_id uuid references network.exchange_cases (id) on delete set null,
    report_id uuid references network.reports (id) on delete set null,
    threat_id uuid references network.threats (id) on delete set null,
    category text not null check (category in (
        'upi_payment_fraud', 'phishing', 'impersonation', 'fake_support',
        'investment_fraud', 'identity_abuse', 'account_takeover', 'malware',
        'data_exposure', 'social_engineering', 'vulnerability_disclosure', 'other'
    )),
    source_type text not null check (source_type in ('organization_verified', 'community_suggestion')),
    solution_type text not null check (solution_type in (
        'recovery_guidance', 'prevention_guide', 'corrective_action',
        'mitigation_steps', 'community_workaround'
    )),
    submitted_by uuid references identity.profiles (id) on delete set null,
    submitter_role_label text not null default 'community_member'
        check (submitter_role_label in ('reporter', 'community_member', 'researcher', 'organization_member')),
    organization_id uuid references enterprise.organizations (id) on delete set null,
    title text not null check (char_length(trim(title)) between 5 and 200),
    summary text not null check (char_length(trim(summary)) between 20 and 4000),
    recovery_steps jsonb not null default '[]'::jsonb,
    prevention_steps jsonb not null default '[]'::jsonb,
    corrective_actions jsonb not null default '[]'::jsonb,
    sanitized_public_title text check (char_length(sanitized_public_title) <= 200),
    sanitized_public_summary text check (char_length(sanitized_public_summary) <= 4000),
    contains_sensitive_claims boolean not null default false,
    sensitive_claim_flags jsonb not null default '[]'::jsonb,
    requires_human_review boolean not null default true,
    verification_status text not null default 'pending_review'
        check (verification_status in ('pending_review', 'changes_requested', 'verified', 'rejected')),
    publication_status text not null default 'private'
        check (publication_status in ('private', 'published', 'retracted')),
    verified_by uuid references identity.profiles (id) on delete set null,
    verified_at timestamptz,
    verification_notes text check (char_length(verification_notes) <= 4000),
    published_by uuid references identity.profiles (id) on delete set null,
    published_at timestamptz,
    current_version integer not null default 1 check (current_version >= 1),
    rating_count integer not null default 0 check (rating_count >= 0),
    rating_sum integer not null default 0 check (rating_sum >= 0),
    average_rating numeric(3,2) not null default 0.00 check (average_rating between 0 and 5),
    helpful_count integer not null default 0 check (helpful_count >= 0),
    share_count integer not null default 0 check (share_count >= 0),
    is_demo boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (solution_number),
    unique (solution_ref),
    -- Invariant: unverified solutions can NEVER be published
    check (publication_status <> 'published' or verification_status = 'verified'),
    -- Invariant: organization-attributed solutions must link to a real organization
    check (source_type <> 'organization_verified' or organization_id is not null),
    check (published_at is null or publication_status in ('published', 'retracted'))
);

alter sequence network.solution_display_number_seq owned by network.scam_solutions.solution_number;

-- Append-only publication, update and correction history
create table network.solution_revisions (
    id uuid primary key default gen_random_uuid(),
    solution_id uuid not null references network.scam_solutions (id) on delete cascade,
    version_number integer not null check (version_number >= 1),
    revision_type text not null check (revision_type in ('initial', 'update', 'correction', 'retraction')),
    title text not null check (char_length(trim(title)) between 5 and 200),
    summary text not null check (char_length(trim(summary)) between 20 and 4000),
    recovery_steps jsonb not null default '[]'::jsonb,
    prevention_steps jsonb not null default '[]'::jsonb,
    corrective_actions jsonb not null default '[]'::jsonb,
    change_reason text not null check (char_length(trim(change_reason)) between 3 and 1000),
    contains_sensitive_claims boolean not null default false,
    review_status text not null default 'pending_review'
        check (review_status in ('pending_review', 'approved', 'rejected')),
    submitted_by uuid references identity.profiles (id) on delete set null,
    reviewed_by uuid references identity.profiles (id) on delete set null,
    review_notes text check (char_length(review_notes) <= 4000),
    reviewed_at timestamptz,
    published_at timestamptz,
    created_at timestamptz not null default now(),
    unique (solution_id, version_number)
);

-- Private evidence metadata for solutions (file bytes stay in private-evidence bucket)
create table network.solution_evidence (
    id uuid primary key default gen_random_uuid(),
    solution_id uuid not null references network.scam_solutions (id) on delete cascade,
    uploaded_by uuid references identity.profiles (id) on delete set null,
    bucket_name text not null default 'private-evidence',
    object_path text not null unique
        check (object_path ~ '^solutions/[0-9a-fA-F-]{36}/[0-9a-fA-F-]{36}/[A-Za-z0-9_-]+$'),
    original_filename text check (char_length(original_filename) <= 255),
    media_type text not null,
    byte_size bigint not null check (byte_size > 0),
    sha256_hex text check (sha256_hex is null or sha256_hex ~ '^[0-9a-f]{64}$'),
    scan_status text not null default 'pending'
        check (scan_status in ('pending', 'clean', 'quarantined', 'failed')),
    evidence_status text not null default 'active'
        check (evidence_status in ('active', 'restricted', 'deleted')),
    public_caption text check (char_length(public_caption) <= 300),
    created_at timestamptz not null default now()
);

-- Community discussion & ratings on published solutions
create table network.solution_comments (
    id uuid primary key default gen_random_uuid(),
    solution_id uuid not null references network.scam_solutions (id) on delete cascade,
    author_id uuid references identity.profiles (id) on delete set null,
    organization_id uuid references enterprise.organizations (id) on delete set null,
    parent_comment_id uuid references network.solution_comments (id) on delete cascade,
    body text not null check (char_length(trim(body)) between 2 and 4000),
    contains_sensitive_claims boolean not null default false,
    moderation_status text not null default 'pending'
        check (moderation_status in ('pending', 'approved', 'rejected', 'flagged')),
    moderated_by uuid references identity.profiles (id) on delete set null,
    moderated_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table network.solution_ratings (
    id uuid primary key default gen_random_uuid(),
    solution_id uuid not null references network.scam_solutions (id) on delete cascade,
    user_id uuid not null references identity.profiles (id) on delete cascade,
    rating integer not null check (rating between 1 and 5),
    is_helpful boolean not null default true,
    feedback_note text check (char_length(feedback_note) <= 500),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (solution_id, user_id)
);

-- ---------------------------------------------------------------------------
-- 5. Notifications
-- ---------------------------------------------------------------------------

create table network.notifications (
    id uuid primary key default gen_random_uuid(),
    recipient_user_id uuid not null references identity.profiles (id) on delete cascade,
    organization_id uuid references enterprise.organizations (id) on delete set null,
    notification_type text not null check (char_length(trim(notification_type)) between 3 and 80),
    title text not null check (char_length(trim(title)) between 3 and 200),
    body text not null check (char_length(trim(body)) between 3 and 1000),
    resource_type text,
    resource_id uuid,
    is_read boolean not null default false,
    read_at timestamptz,
    created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- 6. updated_at triggers on mutable tables
-- ---------------------------------------------------------------------------

create trigger touch_updated_at before update on network.exchange_cases
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.exchange_case_assignments
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.organization_responses
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.scam_solutions
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.solution_comments
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on network.solution_ratings
    for each row execute function shared.touch_updated_at();

-- ---------------------------------------------------------------------------
-- 7. Indexes
-- ---------------------------------------------------------------------------

create index idx_exchange_cases_stage on network.exchange_cases (workflow_stage, updated_at desc);
create index idx_exchange_cases_org on network.exchange_cases (assigned_organization_id)
    where assigned_organization_id is not null;
create index idx_exchange_assignments_org on network.exchange_case_assignments (organization_id, assignment_status);
create index idx_exchange_timeline_report on network.exchange_timeline_events (report_id, created_at asc);
create index idx_org_responses_case on network.organization_responses (exchange_case_id, created_at desc);
create index idx_scam_solutions_public on network.scam_solutions (publication_status, verification_status, category, average_rating desc, updated_at desc);
create index idx_scam_solutions_report on network.scam_solutions (report_id) where report_id is not null;
create index idx_scam_solutions_org on network.scam_solutions (organization_id, publication_status) where organization_id is not null;
create index idx_solution_revisions_sol on network.solution_revisions (solution_id, version_number desc);
create index idx_solution_comments_sol on network.solution_comments (solution_id, moderation_status, created_at desc);
create index idx_notifications_recipient on network.notifications (recipient_user_id, is_read, created_at desc);

-- ---------------------------------------------------------------------------
-- 8. Row-Level Security (RLS) & Grants
-- ---------------------------------------------------------------------------

alter table network.exchange_cases             enable row level security;
alter table network.exchange_case_assignments  enable row level security;
alter table network.exchange_timeline_events   enable row level security;
alter table network.organization_responses     enable row level security;
alter table network.scam_solutions             enable row level security;
alter table network.solution_revisions         enable row level security;
alter table network.solution_evidence          enable row level security;
alter table network.solution_comments          enable row level security;
alter table network.solution_ratings           enable row level security;
alter table network.notifications              enable row level security;

-- Helper: can the current authenticated user view this exchange case?
create or replace function network.can_access_exchange_case(p_case_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from network.exchange_cases ec
        join network.reports r on r.id = ec.report_id
        where ec.id = p_case_id
          and (
              r.reporter_user_id = auth.uid()
              or identity.has_global_role('moderator')
              or identity.has_global_role('security_analyst')
              or identity.has_global_role('platform_admin')
              or (ec.assigned_organization_id is not null and identity.is_active_org_member(ec.assigned_organization_id))
              or exists (
                  select 1 from network.exchange_case_assignments a
                  where a.exchange_case_id = ec.id
                    and identity.is_active_org_member(a.organization_id)
              )
          )
    );
$$;

revoke all on function network.can_access_exchange_case(uuid) from public;
grant execute on function network.can_access_exchange_case(uuid) to authenticated, service_role;

-- exchange_cases: reporter, assigned org members, and platform reviewers
create policy exchange_cases_access on network.exchange_cases
    for select to authenticated
    using (network.can_access_exchange_case(id));

-- exchange_case_assignments: org members of assigned org + reviewers
create policy exchange_assignments_access on network.exchange_case_assignments
    for select to authenticated
    using (
        identity.is_active_org_member(organization_id)
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

-- exchange_timeline_events: case participants + reviewers
create policy exchange_timeline_access on network.exchange_timeline_events
    for select to authenticated
    using (network.can_access_exchange_case(exchange_case_id));

-- organization_responses: public_sanitized is readable by authenticated; pending/case_participants by participants
create policy org_responses_public_read on network.organization_responses
    for select to anon, authenticated
    using (visibility = 'public_sanitized' and review_status = 'verified');

create policy org_responses_participant_read on network.organization_responses
    for select to authenticated
    using (
        network.can_access_exchange_case(exchange_case_id)
        or identity.is_active_org_member(organization_id)
    );

-- scam_solutions: published+verified solutions are public; drafts/pending visible to submitter, org members, and reviewers
create policy scam_solutions_public_read on network.scam_solutions
    for select to anon, authenticated
    using (publication_status = 'published' and verification_status = 'verified');

create policy scam_solutions_participant_read on network.scam_solutions
    for select to authenticated
    using (
        submitted_by = auth.uid()
        or (organization_id is not null and identity.is_active_org_member(organization_id))
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

create policy scam_solutions_authenticated_insert on network.scam_solutions
    for insert to authenticated
    with check (
        submitted_by = auth.uid()
        and verification_status = 'pending_review'
        and publication_status = 'private'
        and published_at is null
    );

-- solution_revisions: approved+published revisions for public solutions; pending for submitter/reviewers
create policy solution_revisions_public_read on network.solution_revisions
    for select to anon, authenticated
    using (
        review_status = 'approved'
        and published_at is not null
        and exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.publication_status = 'published'
              and s.verification_status = 'verified'
        )
    );

create policy solution_revisions_participant_read on network.solution_revisions
    for select to authenticated
    using (
        submitted_by = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
        or exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.organization_id is not null
              and identity.is_active_org_member(s.organization_id)
        )
    );

-- solution_evidence: strictly private to uploader, org members of solution org, and reviewers (never anon)
create policy solution_evidence_access on network.solution_evidence
    for select to authenticated
    using (
        uploaded_by = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
        or exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.organization_id is not null
              and identity.is_active_org_member(s.organization_id)
        )
    );

create policy solution_evidence_owner_insert on network.solution_evidence
    for insert to authenticated
    with check (
        uploaded_by = auth.uid()
        and exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and (
                  s.submitted_by = auth.uid()
                  or (s.organization_id is not null and identity.has_org_role(s.organization_id, array['owner', 'admin', 'analyst']))
              )
        )
    );

-- solution_comments: approved comments on published solutions are public; authors & reviewers see pending
create policy solution_comments_public_read on network.solution_comments
    for select to anon, authenticated
    using (
        moderation_status = 'approved'
        and exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.publication_status = 'published'
              and s.verification_status = 'verified'
        )
    );

create policy solution_comments_author_read on network.solution_comments
    for select to authenticated
    using (
        author_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

create policy solution_comments_insert on network.solution_comments
    for insert to authenticated
    with check (
        author_id = auth.uid()
        and exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.publication_status = 'published'
              and s.verification_status = 'verified'
        )
    );

-- solution_ratings: public read on published solutions; users insert/update own rating
create policy solution_ratings_public_read on network.solution_ratings
    for select to anon, authenticated
    using (
        exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.publication_status = 'published'
              and s.verification_status = 'verified'
        )
    );

create policy solution_ratings_owner_insert on network.solution_ratings
    for insert to authenticated
    with check (
        user_id = auth.uid()
        and exists (
            select 1 from network.scam_solutions s
            where s.id = solution_id
              and s.publication_status = 'published'
              and s.verification_status = 'verified'
        )
    );

create policy solution_ratings_owner_update on network.solution_ratings
    for update to authenticated
    using (user_id = auth.uid())
    with check (user_id = auth.uid());

-- notifications: strictly owner-only
create policy notifications_owner_read on network.notifications
    for select to authenticated
    using (recipient_user_id = auth.uid());

create policy notifications_owner_update on network.notifications
    for update to authenticated
    using (recipient_user_id = auth.uid())
    with check (recipient_user_id = auth.uid());

-- Coarse grants (RLS filters row access)
grant select on network.exchange_cases, network.exchange_case_assignments, network.exchange_timeline_events to authenticated;
grant select on network.organization_responses to anon, authenticated;
grant select, insert on network.scam_solutions to authenticated;
grant select on network.scam_solutions to anon;
grant select on network.solution_revisions to anon, authenticated;
grant select, insert on network.solution_evidence to authenticated;
grant select on network.solution_comments to anon;
grant select, insert on network.solution_comments to authenticated;
grant select on network.solution_ratings to anon;
grant select, insert, update on network.solution_ratings to authenticated;
grant select, update on network.notifications to authenticated;

grant all on all tables in schema network to service_role;
grant usage, select on sequence network.solution_display_number_seq to service_role;

-- ---------------------------------------------------------------------------
-- 9. Permissions & Audit Action Catalogue Extension
-- ---------------------------------------------------------------------------

insert into identity.permissions (permission_key, description) values
    ('solution.submit',     'Submit scam solutions and community guidance'),
    ('solution.moderate',   'Review and verify scam solutions and organization responses'),
    ('solution.publish',    'Publish sanitized solutions and approved corrections'),
    ('exchange.case.assign','Assign scam reports to authorized organizations for investigation')
on conflict (permission_key) do nothing;

insert into identity.role_permissions (role_id, permission_id)
select r.id, p.id
from identity.roles r
join identity.permissions p on true
where (r.role_key = 'registered_user'  and p.permission_key in ('solution.submit'))
   or (r.role_key = 'moderator'        and p.permission_key in ('solution.submit', 'solution.moderate', 'solution.publish', 'exchange.case.assign'))
   or (r.role_key = 'security_analyst' and p.permission_key in ('solution.submit', 'solution.moderate', 'solution.publish', 'exchange.case.assign'))
   or (r.role_key = 'platform_admin'   and p.permission_key in ('solution.submit', 'solution.moderate', 'solution.publish', 'exchange.case.assign'))
on conflict do nothing;

-- Extend audit.write_event allowlist for Scam Solution Exchange actions
create or replace function audit.write_event(
    p_actor_user_id uuid,
    p_actor_type text,
    p_action text,
    p_outcome text,
    p_organization_id uuid,
    p_resource_type text,
    p_resource_id uuid,
    p_request_id text,
    p_reason_code text,
    p_event_metadata jsonb
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_allowed text[] := array[
        'report.submitted', 'report.updated', 'evidence.requested', 'evidence.completed',
        'review.case_opened', 'review.decision_recorded', 'review.publication_approved',
        'appeal.submitted', 'awareness.attempt_evaluated', 'token.earned',
        'org.member_invited', 'org.member_role_changed', 'org.member_removed',
        'assessment.requested', 'assessment.scope_approved',
        'exchange.case_assigned', 'exchange.stage_changed', 'exchange.org_responded',
        'exchange.solution_submitted', 'exchange.solution_evidence_requested',
        'exchange.solution_evidence_completed', 'exchange.solution_reviewed',
        'exchange.solution_published', 'exchange.correction_submitted',
        'exchange.correction_reviewed', 'exchange.solution_rated',
        'exchange.comment_submitted', 'exchange.comment_moderated'
    ];
    v_allowed_types text[] := array['user', 'service', 'agent', 'system'];
    v_allowed_outcomes text[] := array['success', 'failure', 'denied'];
    v_id uuid;
begin
    if not (p_action = any (v_allowed)) then
        raise exception 'audit action not in catalogue: %', p_action
            using errcode = 'check_violation';
    end if;
    if not (p_actor_type = any (v_allowed_types)) then
        raise exception 'actor_type not allowed: %', p_actor_type
            using errcode = 'check_violation';
    end if;
    if not (p_outcome = any (v_allowed_outcomes)) then
        raise exception 'outcome not allowed: %', p_outcome
            using errcode = 'check_violation';
    end if;

    insert into audit.audit_events
        (actor_user_id, actor_type, organization_id, action, resource_type,
         resource_id, request_id, outcome, reason_code, event_metadata)
    values
        (p_actor_user_id, p_actor_type, p_organization_id, p_action, p_resource_type,
         p_resource_id, p_request_id, p_outcome, p_reason_code,
         coalesce(p_event_metadata, '{}'::jsonb))
    returning id into v_id;
    return v_id;
end;
$$;
