-- V-SURAKSHA migration 017 — RLS for domain tables + Supabase Storage policies.
-- Sources: DOC-13 §14/§15, VS-SEC-005 §7/§9, canonical-register §1/§5.
--
-- Policy classes used throughout:
--   owner       : row belongs to the caller (auth.uid()).
--   reviewer    : caller holds a review-side global role.
--   tenant      : caller is an active member of the owning organization.
--   public      : explicitly published records only.
--   service-only: no anon/authenticated policies at all (deny by default).

-- ============================== NETWORK =====================================

alter table network.reports              enable row level security;
alter table network.report_evidence      enable row level security;
alter table network.comments             enable row level security;
alter table network.threats              enable row level security;
alter table network.incidents            enable row level security;
alter table network.campaigns            enable row level security;
alter table network.report_threat_links  enable row level security;
alter table network.incident_threat_links enable row level security;
alter table network.incident_report_links enable row level security;
alter table network.threat_campaign_links enable row level security;

create policy reports_owner_read on network.reports
    for select to authenticated
    using (
        reporter_user_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy reports_owner_insert on network.reports
    for insert to authenticated
    with check (reporter_user_id = auth.uid());
-- Owners may edit their own submission while it stays private: visibility can
-- never be raised to public_sanitized by a client (publication is a separate,
-- reviewer-only workflow decision — WF-006 §8.3, canonical-register §1.2).
create policy reports_owner_update on network.reports
    for update to authenticated
    using (reporter_user_id = auth.uid())
    with check (
        reporter_user_id = auth.uid()
        and visibility = 'private'
        and published_at is null
    );

create policy report_evidence_access on network.report_evidence
    for select to authenticated
    using (
        exists (
            select 1 from network.reports r
            where r.id = report_id
              and (r.reporter_user_id = auth.uid()
                   or identity.has_global_role('moderator')
                   or identity.has_global_role('security_analyst'))
        )
    );
create policy report_evidence_owner_insert on network.report_evidence
    for insert to authenticated
    with check (
        exists (
            select 1 from network.reports r
            where r.id = report_id and r.reporter_user_id = auth.uid()
        )
    );
create policy report_evidence_owner_delete on network.report_evidence
    for delete to authenticated
    using (
        exists (
            select 1 from network.reports r
            where r.id = report_id and r.reporter_user_id = auth.uid()
        )
    );

create policy comments_read on network.comments
    for select to authenticated
    using (
        visibility = 'public'
        and moderation_status = 'approved'
        and exists (
            select 1 from network.reports r
            where r.id = report_id
              and (r.visibility = 'public_sanitized'
                   or r.reporter_user_id = auth.uid()
                   or identity.has_global_role('moderator'))
        )
    );
create policy comments_insert on network.comments
    for insert to authenticated
    with check (
        author_id = auth.uid()
        and exists (
            select 1 from network.reports r
            where r.id = report_id
              and (r.visibility = 'public_sanitized' or r.reporter_user_id = auth.uid())
        )
    );

-- Public threat projections: only verified/resolved + published records (DOC-13 §15.3).
create policy threats_public_read on network.threats
    for select to anon, authenticated
    using (
        publication_status = 'public'
        and verification_status in ('verified', 'resolved')
    );
create policy threats_analyst_read on network.threats
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

-- Incidents/campaigns: internal until publication rules are decided (open issue I-16);
-- public access will be delivered via backend projections over approved records only.
create policy incidents_analyst_read on network.incidents
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy campaigns_analyst_read on network.campaigns
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

create policy report_threat_links_read on network.report_threat_links
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy incident_threat_links_read on network.incident_threat_links
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy incident_report_links_read on network.incident_report_links
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy threat_campaign_links_read on network.threat_campaign_links
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

-- ============================== INTELLIGENCE ================================

alter table intelligence.intelligence_sources    enable row level security;
alter table intelligence.analysis_jobs           enable row level security;
alter table intelligence.analysis_results        enable row level security;
alter table intelligence.indicators              enable row level security;
alter table intelligence.indicator_observations  enable row level security;
alter table intelligence.threat_relationships    enable row level security;

create policy intelligence_analyst_read on intelligence.intelligence_sources
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy analysis_jobs_read on intelligence.analysis_jobs
    for select to authenticated
    using (
        requested_by = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
    );
create policy analysis_results_read on intelligence.analysis_results
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy indicators_read on intelligence.indicators
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy indicator_observations_read on intelligence.indicator_observations
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy threat_relationships_read on intelligence.threat_relationships
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

-- ============================== VERIFICATION ================================

alter table verification.review_cases         enable row level security;
alter table verification.review_decisions     enable row level security;
alter table verification.appeals              enable row level security;
alter table verification.trusted_sources      enable row level security;
alter table verification.authority_referrals  enable row level security;

create policy review_cases_reviewer_read on verification.review_cases
    for select to authenticated
    using (
        assigned_reviewer_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy review_cases_reviewer_update on verification.review_cases
    for update to authenticated
    using (assigned_reviewer_id = auth.uid())
    with check (assigned_reviewer_id = auth.uid());

create policy review_decisions_reviewer_read on verification.review_decisions
    for select to authenticated
    using (
        reviewer_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy review_decisions_reviewer_insert on verification.review_decisions
    for insert to authenticated
    with check (reviewer_id = auth.uid());

create policy appeals_participant_read on verification.appeals
    for select to authenticated
    using (
        submitted_by = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy appeals_submit on verification.appeals
    for insert to authenticated
    with check (submitted_by = auth.uid());

create policy trusted_sources_read on verification.trusted_sources
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy authority_referrals_read on verification.authority_referrals
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

-- ============================== DISCLOSURE ==================================

alter table disclosure.disclosure_reports              enable row level security;
alter table disclosure.disclosure_evidence             enable row level security;
alter table disclosure.disclosure_assets               enable row level security;
alter table disclosure.disclosure_triage_events        enable row level security;
alter table disclosure.disclosure_assignments          enable row level security;
alter table disclosure.disclosure_communications       enable row level security;
alter table disclosure.disclosure_remediation_events   enable row level security;
alter table disclosure.disclosure_retests              enable row level security;
alter table disclosure.disclosure_publication_approvals enable row level security;

create policy disclosure_participant_read on disclosure.disclosure_reports
    for select to authenticated
    using (
        researcher_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy disclosure_researcher_insert on disclosure.disclosure_reports
    for insert to authenticated
    with check (researcher_id = auth.uid());
create policy disclosure_researcher_update on disclosure.disclosure_reports
    for update to authenticated
    using (researcher_id = auth.uid())
    with check (researcher_id = auth.uid());

create policy disclosure_evidence_read on disclosure.disclosure_evidence
    for select to authenticated
    using (
        exists (
            select 1 from disclosure.disclosure_reports d
            where d.id = disclosure_report_id
              and (d.researcher_id = auth.uid()
                   or identity.has_global_role('moderator')
                   or identity.has_global_role('security_analyst'))
        )
    );
create policy disclosure_evidence_insert on disclosure.disclosure_evidence
    for insert to authenticated
    with check (
        exists (
            select 1 from disclosure.disclosure_reports d
            where d.id = disclosure_report_id and d.researcher_id = auth.uid()
        )
    );

create policy disclosure_assets_read on disclosure.disclosure_assets
    for select to authenticated
    using (
        exists (
            select 1 from disclosure.disclosure_reports d
            where d.id = disclosure_report_id
              and (d.researcher_id = auth.uid()
                   or identity.has_global_role('security_analyst'))
        )
    );
create policy disclosure_triage_read on disclosure.disclosure_triage_events
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
    );
create policy disclosure_triage_insert on disclosure.disclosure_triage_events
    for insert to authenticated
    with check (
        reviewer_id = auth.uid()
        and identity.has_global_role('security_analyst')
    );
create policy disclosure_assignments_read on disclosure.disclosure_assignments
    for select to authenticated
    using (
        assigned_to = auth.uid()
        or identity.has_global_role('security_analyst')
    );
create policy disclosure_communications_read on disclosure.disclosure_communications
    for select to authenticated
    using (
        sender_id = auth.uid()
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
    );
create policy disclosure_communications_insert on disclosure.disclosure_communications
    for insert to authenticated
    with check (sender_id = auth.uid());
create policy disclosure_remediation_read on disclosure.disclosure_remediation_events
    for select to authenticated
    using (
        (organization_id is not null and identity.is_active_org_member(organization_id))
        or identity.has_global_role('security_analyst')
    );
create policy disclosure_retests_read on disclosure.disclosure_retests
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
    );
create policy disclosure_publication_read on disclosure.disclosure_publication_approvals
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
    );

-- ============================== AWARENESS ===================================

alter table awareness.articles               enable row level security;
alter table awareness.quizzes                enable row level security;
alter table awareness.questions              enable row level security;
alter table awareness.question_options       enable row level security;
alter table awareness.quiz_attempts          enable row level security;
alter table awareness.quiz_attempt_answers   enable row level security;
alter table awareness.token_ledger           enable row level security;
alter table awareness.badges                 enable row level security;
alter table awareness.user_badges            enable row level security;
alter table awareness.leaderboard_periods    enable row level security;
alter table awareness.leaderboard_entries    enable row level security;
alter table awareness.reward_catalog         enable row level security;
alter table awareness.reward_claims          enable row level security;
alter table awareness.reward_fulfillment     enable row level security;

create policy articles_public_read on awareness.articles
    for select to anon, authenticated
    using (status in ('published', 'updated'));
create policy articles_editor_read on awareness.articles
    for select to authenticated
    using (identity.has_global_role('platform_admin'));

create policy quizzes_public_read on awareness.quizzes
    for select to anon, authenticated
    using (
        status = 'published'
        and exists (
            select 1 from awareness.articles a
            where a.id = article_id and a.status in ('published', 'updated')
        )
    );
create policy questions_public_read on awareness.questions
    for select to anon, authenticated
    using (
        status = 'active'
        and exists (
            select 1
            from awareness.quizzes q
            join awareness.articles a on a.id = q.article_id
            where q.id = quiz_id
              and q.status = 'published'
              and a.status in ('published', 'updated')
        )
    );
-- question_options: NO public/authenticated policies — the answer key stays
-- server-side (api-contract §9.7); grading runs under the service role.

create policy quiz_attempts_owner_read on awareness.quiz_attempts
    for select to authenticated
    using (
        user_id = auth.uid()
        or identity.has_global_role('platform_admin')
    );
create policy quiz_attempts_owner_insert on awareness.quiz_attempts
    for insert to authenticated
    with check (user_id = auth.uid());
create policy quiz_attempts_owner_update on awareness.quiz_attempts
    for update to authenticated
    using (user_id = auth.uid())
    with check (user_id = auth.uid());

create policy attempt_answers_owner_read on awareness.quiz_attempt_answers
    for select to authenticated
    using (exists (select 1 from awareness.quiz_attempts t where t.id = attempt_id and t.user_id = auth.uid()));
create policy attempt_answers_owner_insert on awareness.quiz_attempt_answers
    for insert to authenticated
    with check (exists (select 1 from awareness.quiz_attempts t where t.id = attempt_id and t.user_id = auth.uid()));

-- Token ledger: owners read; awards/redeems happen only through the backend
-- (service role) so balances can never be minted client-side (WF-006 §10.5).
create policy token_ledger_owner_read on awareness.token_ledger
    for select to authenticated
    using (user_id = auth.uid());

create policy badges_public_read on awareness.badges
    for select to anon, authenticated using (status = 'active');
create policy user_badges_owner_read on awareness.user_badges
    for select to authenticated
    using (user_id = auth.uid());
create policy leaderboard_periods_public_read on awareness.leaderboard_periods
    for select to anon, authenticated using (status in ('reviewed', 'closed'));
create policy leaderboard_entries_public_read on awareness.leaderboard_entries
    for select to anon, authenticated using (true);
create policy reward_catalog_public_read on awareness.reward_catalog
    for select to anon, authenticated using (status = 'active');
create policy reward_claims_owner_read on awareness.reward_claims
    for select to authenticated
    using (user_id = auth.uid());
create policy reward_fulfillment_owner_read on awareness.reward_fulfillment
    for select to authenticated
    using (exists (select 1 from awareness.reward_claims c where c.id = reward_claim_id and c.user_id = auth.uid()));

-- ================================ LAB =======================================

alter table lab.scenarios             enable row level security;
alter table lab.simulation_runs       enable row level security;
alter table lab.simulation_nodes      enable row level security;
alter table lab.simulation_edges      enable row level security;
alter table lab.simulation_events     enable row level security;
alter table lab.simulation_commands   enable row level security;
alter table lab.simulation_snapshots  enable row level security;
alter table lab.simulation_results    enable row level security;
alter table lab.simulation_metrics    enable row level security;

create policy scenarios_public_read on lab.scenarios
    for select to anon, authenticated
    using (is_published and data_classification = 'public');
create policy scenarios_staff_read on lab.scenarios
    for select to authenticated
    using (
        identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );

create policy simulation_runs_access on lab.simulation_runs
    for select to authenticated
    using (
        started_by = auth.uid()
        or (organization_id is not null and identity.is_active_org_member(organization_id))
        or identity.has_global_role('moderator')
        or identity.has_global_role('security_analyst')
        or identity.has_global_role('platform_admin')
    );
create policy simulation_runs_insert on lab.simulation_runs
    for insert to authenticated
    with check (
        started_by = auth.uid()
        and (organization_id is null or identity.has_org_role(organization_id, array['owner', 'admin', 'analyst']))
    );
create policy simulation_runs_update on lab.simulation_runs
    for update to authenticated
    using (
        started_by = auth.uid()
        or (organization_id is not null and identity.has_org_role(organization_id, array['owner', 'admin', 'analyst']))
    )
    with check (
        started_by = auth.uid()
        or (organization_id is not null and identity.has_org_role(organization_id, array['owner', 'admin', 'analyst']))
    );

-- Run children inherit run access via the parent run.
create policy simulation_nodes_access on lab.simulation_nodes
    for select to authenticated
    using (exists (
        select 1 from lab.simulation_runs r
        where r.id = run_id
          and (r.started_by = auth.uid()
               or (r.organization_id is not null and identity.is_active_org_member(r.organization_id))
               or identity.has_global_role('security_analyst'))
    ));
create policy simulation_edges_access on lab.simulation_edges
    for select to authenticated
    using (exists (
        select 1 from lab.simulation_runs r
        where r.id = run_id
          and (r.started_by = auth.uid()
               or (r.organization_id is not null and identity.is_active_org_member(r.organization_id))
               or identity.has_global_role('security_analyst'))
    ));
create policy simulation_events_access on lab.simulation_events
    for select to authenticated
    using (exists (
        select 1 from lab.simulation_runs r
        where r.id = run_id
          and (r.started_by = auth.uid()
               or (r.organization_id is not null and identity.is_active_org_member(r.organization_id))
               or identity.has_global_role('security_analyst'))
    ));
create policy simulation_snapshots_access on lab.simulation_snapshots
    for select to authenticated
    using (exists (
        select 1 from lab.simulation_runs r
        where r.id = run_id
          and (r.started_by = auth.uid()
               or (r.organization_id is not null and identity.is_active_org_member(r.organization_id))
               or identity.has_global_role('security_analyst'))
    ));
create policy simulation_results_access on lab.simulation_results
    for select to authenticated
    using (exists (
        select 1 from lab.simulation_runs r
        where r.id = run_id
          and (r.started_by = auth.uid()
               or (r.organization_id is not null and identity.is_active_org_member(r.organization_id))
               or identity.has_global_role('security_analyst'))
    ));
create policy simulation_metrics_access on lab.simulation_metrics
    for select to authenticated
    using (exists (
        select 1 from lab.simulation_runs r
        where r.id = run_id
          and (r.started_by = auth.uid()
               or (r.organization_id is not null and identity.is_active_org_member(r.organization_id))
               or identity.has_global_role('security_analyst'))
    ));
create policy simulation_commands_access on lab.simulation_commands
    for select to authenticated
    using (
        issued_by = auth.uid()
        or exists (
            select 1 from lab.simulation_runs r
            where r.id = run_id
              and (r.started_by = auth.uid()
                   or (r.organization_id is not null and identity.is_active_org_member(r.organization_id)))
        )
    );
create policy simulation_commands_insert on lab.simulation_commands
    for insert to authenticated
    with check (
        issued_by = auth.uid()
        and exists (
            select 1 from lab.simulation_runs r
            where r.id = run_id
              and (r.started_by = auth.uid()
                   or (r.organization_id is not null and identity.has_org_role(r.organization_id, array['owner', 'admin', 'analyst'])))
        )
    );

-- ============================== ASSURANCE ===================================

alter table assurance.assessment_profiles       enable row level security;
alter table assurance.methodology_versions      enable row level security;
alter table assurance.assessment_criteria       enable row level security;
alter table assurance.assessments               enable row level security;
alter table assurance.assessment_scopes         enable row level security;
alter table assurance.assessment_agents         enable row level security;
alter table assurance.scenario_packages         enable row level security;
alter table assurance.assessment_runs           enable row level security;
alter table assurance.result_envelopes          enable row level security;
alter table assurance.assessment_metrics        enable row level security;
alter table assurance.score_snapshots           enable row level security;
alter table assurance.assessment_reports        enable row level security;
alter table assurance.assessment_reviews        enable row level security;
alter table assurance.certification_decisions   enable row level security;
alter table assurance.publication_consents      enable row level security;
alter table assurance.certifications            enable row level security;
alter table assurance.certification_events      enable row level security;

create policy profiles_public_read on assurance.assessment_profiles
    for select to authenticated using (status = 'active');
create policy methodology_read on assurance.methodology_versions
    for select to authenticated using (status in ('active', 'superseded', 'retired'));
create policy criteria_read on assurance.assessment_criteria
    for select to authenticated
    using (exists (
        select 1 from assurance.methodology_versions m
        where m.id = methodology_version_id and m.status in ('active', 'superseded', 'retired')
    ));

-- Assessment participants: owning organization members + assigned reviewers/experts.
create policy assessments_access on assurance.assessments
    for select to authenticated
    using (
        identity.is_active_org_member(organization_id)
        or identity.has_global_role('assessment_reviewer')
        or identity.has_global_role('independent_expert')
        or identity.has_global_role('platform_admin')
    );
create policy assessments_insert on assurance.assessments
    for insert to authenticated
    with check (identity.has_org_role(organization_id, array['owner', 'admin', 'assessment_contact']));

create policy assessment_scopes_access on assurance.assessment_scopes
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        where a.id = assessment_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

create policy assessment_agents_access on assurance.assessment_agents
    for select to authenticated
    using (
        identity.is_active_org_member(organization_id)
        or identity.has_global_role('assessment_reviewer')
        or identity.has_global_role('platform_admin')
    );

create policy scenario_packages_access on assurance.scenario_packages
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        where a.id = assessment_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

create policy assessment_runs_access on assurance.assessment_runs
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        where a.id = assessment_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

create policy result_envelopes_access on assurance.result_envelopes
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        join assurance.assessment_runs r on r.assessment_id = a.id
        where r.id = assessment_run_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

create policy assessment_metrics_access on assurance.assessment_metrics
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        join assurance.assessment_runs r on r.assessment_id = a.id
        where r.id = assessment_run_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

create policy score_snapshots_access on assurance.score_snapshots
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        where a.id = assessment_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer')
               or identity.has_global_role('platform_admin'))
    ));

create policy assessment_reports_access on assurance.assessment_reports
    for select to authenticated
    using (exists (
        select 1 from assurance.assessments a
        where a.id = assessment_id
          and (identity.is_active_org_member(a.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

create policy assessment_reviews_read on assurance.assessment_reviews
    for select to authenticated
    using (
        reviewer_id = auth.uid()
        or identity.has_global_role('assessment_reviewer')
        or identity.has_global_role('independent_expert')
        or identity.has_global_role('platform_admin')
    );
create policy assessment_reviews_insert on assurance.assessment_reviews
    for insert to authenticated
    with check (
        reviewer_id = auth.uid()
        and (identity.has_global_role('assessment_reviewer') or identity.has_global_role('independent_expert'))
    );

create policy certification_decisions_read on assurance.certification_decisions
    for select to authenticated
    using (
        identity.has_global_role('assessment_reviewer')
        or identity.has_global_role('independent_expert')
        or identity.has_global_role('platform_admin')
    );

create policy publication_consents_access on assurance.publication_consents
    for select to authenticated
    using (
        identity.is_active_org_member(organization_id)
        or identity.has_global_role('assessment_reviewer')
        or identity.has_global_role('platform_admin')
    );

create policy certifications_access on assurance.certifications
    for select to authenticated
    using (
        identity.is_active_org_member(organization_id)
        or identity.has_global_role('assessment_reviewer')
        or identity.has_global_role('platform_admin')
    );

create policy certification_events_access on assurance.certification_events
    for select to authenticated
    using (exists (
        select 1 from assurance.certifications c
        where c.id = certification_id
          and (identity.is_active_org_member(c.organization_id)
               or identity.has_global_role('assessment_reviewer'))
    ));

-- Public certification verification is served by the backend (service role) and
-- exposes ONLY approved fields (api-contract §9.13); no direct anon table policy.

-- ============================== STORAGE =====================================

-- Bucket registration (idempotent; canonical-register §5).
insert into storage.buckets (id, name, public) values
    ('private-evidence', 'private-evidence', false),
    ('private-disclosure-evidence', 'private-disclosure-evidence', false),
    ('private-assessment-artifacts', 'private-assessment-artifacts', false),
    ('private-report-exports', 'private-report-exports', false)
on conflict (id) do nothing;

-- RLS is already enabled on storage.objects in hosted Supabase (owned by the
-- storage admin role); enable it only when missing (local emulation).
do $$
begin
    if not exists (
        select 1
        from pg_class c
        join pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'storage' and c.relname = 'objects' and c.relrowsecurity
    ) then
        alter table storage.objects enable row level security;
    end if;
end
$$;

-- Evidence buckets: uploader access via storage ownership; reviewers gain read
-- access through their global role. Report/disclosure linkage is authorized at
-- upload-intent time by the backend (authoritative check).
create policy evidence_owner_select on storage.objects
    for select to authenticated
    using (
        bucket_id in ('private-evidence', 'private-disclosure-evidence')
        and (
            owner = auth.uid()
            or owner_id = auth.uid()::text
            or identity.has_global_role('moderator')
            or identity.has_global_role('security_analyst')
        )
    );
create policy evidence_owner_insert on storage.objects
    for insert to authenticated
    with check (
        bucket_id in ('private-evidence', 'private-disclosure-evidence')
        and (owner = auth.uid() or owner_id = auth.uid()::text)
    );
create policy evidence_owner_delete on storage.objects
    for delete to authenticated
    using (
        bucket_id in ('private-evidence', 'private-disclosure-evidence')
        and (owner = auth.uid() or owner_id = auth.uid()::text)
    );

-- Assessment artifacts and report exports have NO anon/authenticated policies:
-- backend (service role) writes and reads them and issues short-lived signed URLs.

-- Anon deny: no policies grant anon access to any private bucket.
