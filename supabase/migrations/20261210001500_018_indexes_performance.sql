-- V-SURAKSHA migration 018 — Indexes for documented access paths.
-- Sources: DOC-13 §13, Database Design V2.0 §20.
-- RLS predicate columns are covered first; unindexed FK columns follow.

-- Identity
create index if not exists idx_profiles_username on identity.profiles (username);
create index if not exists idx_user_roles_user on identity.user_roles (user_id);
create index if not exists idx_user_roles_role on identity.user_roles (role_id);

-- Enterprise
create index if not exists idx_org_members_user on enterprise.organization_members (user_id, membership_status);
create index if not exists idx_org_members_org on enterprise.organization_members (organization_id, membership_status);
create index if not exists idx_internal_incidents_org on enterprise.internal_incidents (organization_id, status, created_at desc);
create index if not exists idx_org_invites_org on enterprise.organization_invites (organization_id, status);

-- Network
create index if not exists idx_reports_status_submitted on network.reports (submission_status, submitted_at desc);
create index if not exists idx_reports_category on network.reports (category, submitted_at desc);
create index if not exists idx_reports_reporter on network.reports (reporter_user_id, submitted_at desc);
create index if not exists idx_report_evidence_report on network.report_evidence (report_id);
create index if not exists idx_comments_report on network.comments (report_id, created_at);
create index if not exists idx_threats_public on network.threats (publication_status, verification_status, updated_at desc);
create index if not exists idx_incident_threat_links_threat on network.incident_threat_links (threat_id);
create index if not exists idx_incident_report_links_report on network.incident_report_links (report_id);
create index if not exists idx_threat_campaign_links_campaign on network.threat_campaign_links (campaign_id);

-- Intelligence
create index if not exists idx_analysis_jobs_status on intelligence.analysis_jobs (status, created_at);
create index if not exists idx_analysis_jobs_subject on intelligence.analysis_jobs (subject_report_id);
create index if not exists idx_indicator_observations_indicator on intelligence.indicator_observations (indicator_id);
create index if not exists idx_threat_relationships_source on intelligence.threat_relationships (source_threat_id);
create index if not exists idx_threat_relationships_target on intelligence.threat_relationships (target_threat_id);

-- Verification
create index if not exists idx_review_cases_status on verification.review_cases (status, priority, created_at);
create index if not exists idx_review_cases_reviewer on verification.review_cases (assigned_reviewer_id);
create index if not exists idx_review_decisions_case on verification.review_decisions (review_case_id);
create index if not exists idx_appeals_submitter on verification.appeals (submitted_by);

-- Disclosure
create index if not exists idx_disclosure_evidence_report on disclosure.disclosure_evidence (disclosure_report_id);
create index if not exists idx_disclosure_status on disclosure.disclosure_reports (status, submitted_at desc);

-- Awareness
create index if not exists idx_articles_public on awareness.articles (status, published_at desc);
create index if not exists idx_quiz_attempts_user on awareness.quiz_attempts (user_id, quiz_id, submitted_at desc);
create index if not exists idx_token_ledger_user on awareness.token_ledger (user_id, created_at desc);
create index if not exists idx_leaderboard_entries_period on awareness.leaderboard_entries (period_id, rank);

-- Lab
create index if not exists idx_simulation_runs_org on lab.simulation_runs (organization_id, run_status);
create index if not exists idx_simulation_runs_scenario on lab.simulation_runs (scenario_id);
create index if not exists idx_simulation_nodes_run on lab.simulation_nodes (run_id);
create index if not exists idx_simulation_events_run_time on lab.simulation_events (run_id, occurred_at);

-- Assurance
create index if not exists idx_assessments_org on assurance.assessments (organization_id, status, created_at desc);
create index if not exists idx_assessment_runs_assessment on assurance.assessment_runs (assessment_id, status);
create index if not exists idx_assessment_agents_identifier on assurance.assessment_agents (agent_identifier);
create index if not exists idx_score_snapshots_assessment on assurance.score_snapshots (assessment_id, calculated_at desc);
create index if not exists idx_certifications_org on assurance.certifications (organization_id, status, expires_at);

-- Audit
create index if not exists idx_audit_events_created on audit.audit_events (created_at desc);
create index if not exists idx_audit_events_resource on audit.audit_events (resource_type, resource_id);
create index if not exists idx_outbox_status on audit.transactional_outbox (status, created_at);
