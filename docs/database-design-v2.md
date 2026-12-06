# V**SURAKSHA** — Database Design Specification V2.0

**Document ID:** VS-DB-001  
**Version:** 2.0  
**Status:** Detailed logical design baseline  
**Database:** PostgreSQL through Supabase  
**Evidence storage:** Supabase Storage  
**Authentication:** Supabase Auth  
**Backend:** FastAPI  
**Related documents:** VS-PRD-001, VS-ARCH-001, VS-API-001

---

# 1. Purpose

This document defines the logical database architecture for V**SURAKSHA**.

It establishes:

- Database schemas.
- Domain entities.
- Relationships.
- Data ownership.
- Identity and authorization.
- Threat intelligence records.
- Reports and evidence.
- AI analysis.
- Human verification.
- Vulnerability disclosure.
- Awareness and rewards.
- Simulations.
- Enterprise workspaces.
- Security assessments.
- Certification.
- Audit records.
- Storage integration.
- Row Level Security requirements.
- Migration and testing strategy.

This is a detailed logical design, not an executable production migration.

# 2. Database Design Principles

1. PostgreSQL is the source of truth for structured application data.
2. Supabase Auth manages authentication identities.
3. Evidence file bytes are stored in Supabase Storage.
4. Evidence metadata is stored in PostgreSQL.
5. Enterprise data must be tenant-isolated.
6. Important operations must be auditable.
7. Every major domain has a defined ownership boundary.
8. Avoid unnecessary duplication.
9. Use foreign keys and database constraints wherever practical.
10. AI results must retain provenance and version information.
11. Certification decisions must remain independently reviewable.
12. Database migrations must be version-controlled.
13. Sensitive information must be protected by appropriate access controls.
14. Application-level authorization and database RLS must work together.

# 3. PostgreSQL Schema Architecture

Use the following logical schemas:

| Schema | Responsibility |
|---|---|
| `identity` | Profiles, roles and permissions |
| `network` | Public reports, threats, incidents and campaigns |
| `intelligence` | AI analysis, indicators and relationships |
| `verification` | Review cases, decisions and appeals |
| `disclosure` | Private vulnerability disclosures |
| `awareness` | Articles, quizzes, tokens and badges |
| `lab` | Educational and enterprise simulation records |
| `enterprise` | Organizations, members and private incidents |
| `assurance` | Assessments, agents, scores and certifications |
| `audit` | Security-relevant activity |
| `shared` | Common reference data and shared utilities |

These are PostgreSQL schemas, not separate databases.

# 4. Database Conventions

## 4.1 Primary keys

Use UUID primary keys for internal entities.

Example:

`id UUID PRIMARY KEY`

Use `gen_random_uuid()` as the default where appropriate.

## 4.2 Timestamps

Common timestamp fields:

- `created_at`
- `updated_at`
- `deleted_at`, where soft deletion is justified

Use timezone-aware timestamps (`TIMESTAMPTZ`).

Store timestamps in UTC.

## 4.3 Status fields

Use controlled values for lifecycle statuses.

The implementation phase must choose a consistent approach using PostgreSQL enums or text columns with CHECK constraints.

Avoid unrestricted arbitrary status strings.

## 4.4 Naming conventions

- Tables: plural snake_case.
- Columns: snake_case.
- Foreign keys: `<referenced_entity>_id`.
- Indexes: `idx_<table>_<columns>`.
- Constraints: descriptive names.
- Schema names: lowercase.

## 4.5 Deletion

Do not automatically cascade-delete important security history.

Use explicit retention, archival and deletion policies.

Evidence removal must account for legal holds, audit requirements and related records.

# 5. Identity and Access Management

Schema: `identity`

## 5.1 profiles

Purpose: Application profile associated with a Supabase Auth user.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key and reference to `auth.users.id` |
| `display_name` | TEXT | Public display name |
| `username` | TEXT | Unique public username |
| `avatar_path` | TEXT | Optional Storage reference |
| `bio` | TEXT | Optional profile description |
| `account_status` | TEXT | Account lifecycle status |
| `created_at` | TIMESTAMPTZ | Creation time |
| `updated_at` | TIMESTAMPTZ | Last update |

Rules:

- `id` references `auth.users(id)`.
- Email and password authentication data remain under Supabase Auth.
- Public profile fields must be separated from private account information.
- Profile creation must be reliable during registration.
- Username uniqueness must be enforced.

## 5.2 roles

Purpose: Available application roles.

Fields:

- `id`
- `name`
- `description`
- `is_system_role`
- `created_at`

Examples:

- registered_user
- contributor
- security_researcher
- moderator
- security_analyst
- fintech_analyst
- fintech_admin
- platform_admin
- assessment_reviewer
- independent_expert

## 5.3 permissions

Purpose: Granular permission definitions.

Fields:

- `id`
- `permission_key`
- `description`
- `created_at`

Examples:

- `report.create`
- `report.review`
- `report.publish`
- `organization.manage_members`
- `assessment.view`
- `assessment.review`
- `certification.approve`
- `audit.read`

## 5.4 role_permissions

Maps roles to permissions.

Fields:

- `role_id`
- `permission_id`
- `created_at`

Unique constraint:

`(role_id, permission_id)`

## 5.5 user_roles

Maps application users to roles.

Fields:

- `id`
- `user_id`
- `role_id`
- `granted_by`
- `granted_at`
- `expires_at`
- `revoked_at`

Role assignments must be auditable.

Organization-specific roles should be represented through organization membership rather than assuming every role is global.

# 6. Organization and Tenant Model

Schema: `enterprise`

## 6.1 organizations

Fields:

- `id`
- `legal_name`
- `display_name`
- `organization_type`
- `registration_identifier`
- `verification_status`
- `country_code`
- `website`
- `created_by`
- `created_at`
- `updated_at`

Registration identifiers must receive appropriate privacy and access protection.

## 6.2 organization_members

Fields:

- `id`
- `organization_id`
- `user_id`
- `membership_role`
- `membership_status`
- `invited_by`
- `joined_at`
- `created_at`
- `updated_at`

Unique membership rule:

`(organization_id, user_id)`

Possible membership roles:

- organization_owner
- organization_admin
- security_analyst
- assessment_viewer
- assessment_coordinator

## 6.3 organization_invites

Fields:

- `id`
- `organization_id`
- `invited_email`
- `invited_by`
- `invitation_token_hash`
- `role`
- `status`
- `expires_at`
- `accepted_at`
- `created_at`

Store a secure token hash rather than a reusable raw invitation secret.

## 6.4 enterprise_settings

Fields:

- `id`
- `organization_id`
- `setting_key`
- `setting_value`
- `updated_by`
- `updated_at`

Restrict which settings can be changed and validate values.

# 7. Suraksha Network Data Model

Schema: `network`

## 7.1 reports

Purpose: User-submitted threat reports.

Fields:

- `id`
- `report_number`
- `submitted_by`
- `title`
- `description`
- `category`
- `channel`
- `incident_date`
- `status`
- `visibility`
- `review_status`
- `created_at`
- `updated_at`

Important rules:

- A report is a submission, not a verified incident.
- Public visibility requires an approved publication decision.
- Private reports must remain private.
- Sensitive personal information must be minimized.
- Report numbers must be unique and generated safely.

## 7.2 report_evidence

Purpose: Evidence metadata for uploaded files.

Fields:

- `id`
- `report_id`
- `uploaded_by`
- `storage_bucket`
- `storage_object_path`
- `original_filename`
- `safe_filename`
- `mime_type`
- `file_size_bytes`
- `sha256_hash`
- `scan_status`
- `review_status`
- `upload_status`
- `created_at`

The file bytes remain in Supabase Storage.

Do not store raw evidence files as ordinary PostgreSQL rows unless there is a specific justified requirement.

## 7.3 threats

Purpose: Canonical threat intelligence patterns.

Fields:

- `id`
- `threat_number`
- `title`
- `description`
- `category`
- `severity`
- `confidence`
- `publication_status`
- `created_at`
- `updated_at`

Example threat identifier:

`VS-000001`

The number must be generated safely and uniquely.

## 7.4 incidents

Purpose: Specific occurrences of a threat.

Fields:

- `id`
- `threat_id`
- `incident_reference`
- `occurred_at`
- `first_observed_at`
- `last_observed_at`
- `status`
- `region_code`
- `summary`
- `created_at`
- `updated_at`

A threat can have many incidents.

## 7.5 report_threat_links

Purpose: Many-to-many mapping between reports and canonical threats.

Fields:

- `report_id`
- `threat_id`
- `relationship_type`
- `confidence`
- `created_at`

A report may be linked to multiple threats. A threat may have multiple supporting reports.

## 7.6 campaigns

Purpose: Coordinated threat activity grouping.

Fields:

- `id`
- `campaign_number`
- `name`
- `description`
- `status`
- `confidence`
- `first_observed_at`
- `last_observed_at`
- `created_at`
- `updated_at`

## 7.7 threat_campaign_links

Fields:

- `threat_id`
- `campaign_id`
- `relationship_type`
- `confidence`
- `created_at`

## 7.8 comments

Purpose: Discussion and corroboration.

Fields:

- `id`
- `report_id`
- `author_id`
- `parent_comment_id`
- `body`
- `visibility`
- `moderation_status`
- `created_at`
- `updated_at`

Comments must not reveal private evidence or personal information.

Use explicit relationships rather than an unrestricted polymorphic resource ID wherever possible.

# 8. Intelligence Data Model

Schema: `intelligence`

## 8.1 intelligence_sources

Fields:

- `id`
- `source_name`
- `source_type`
- `source_url`
- `trust_level`
- `authorization_status`
- `last_checked_at`
- `created_at`

Track provenance and source authorization.

## 8.2 analysis_jobs

Fields:

- `id`
- `resource_type`
- `resource_id`
- `job_type`
- `status`
- `requested_by`
- `model_identifier`
- `prompt_version`
- `attempt_count`
- `created_at`
- `started_at`
- `completed_at`

Because `resource_type` and `resource_id` are polymorphic, this table cannot use an ordinary foreign key to every possible resource table. Use explicit resource link tables or domain-specific job tables when strong referential integrity is required.

## 8.3 analysis_results

Fields:

- `id`
- `analysis_job_id`
- `classification`
- `severity`
- `confidence`
- `summary`
- `structured_result`
- `model_version`
- `created_at`

AI outputs must retain version and provenance information.

## 8.4 indicators

Purpose: Extracted threat indicators.

Fields:

- `id`
- `indicator_type`
- `indicator_value_protected`
- `indicator_fingerprint`
- `display_value_sanitized`
- `confidence`
- `first_seen_at`
- `last_seen_at`
- `created_at`

Examples:

- Domain.
- URL.
- IP address.
- File hash.
- Email address.
- Phone number.

Sensitive indicator values require appropriate encryption, access restrictions and retention controls.

Avoid publicly exposing active malicious links as clickable content.

## 8.5 threat_relationships

Fields:

- `id`
- `source_threat_id`
- `target_threat_id`
- `relationship_type`
- `confidence`
- `source_analysis_id`
- `created_at`

Prevent invalid self-references and duplicate relationships.

# 9. Verification Data Model

Schema: `verification`

## 9.1 review_cases

Fields:

- `id`
- `report_id`
- `assigned_reviewer_id`
- `priority`
- `status`
- `created_at`
- `updated_at`
- `closed_at`

Use separate case tables or explicit foreign keys for other resource types rather than relying on unconstrained polymorphic references.

## 9.2 review_decisions

Fields:

- `id`
- `review_case_id`
- `reviewer_id`
- `decision`
- `reason_code`
- `review_notes`
- `created_at`

Decisions must not be silently overwritten.

## 9.3 appeals

Fields:

- `id`
- `review_case_id`
- `submitted_by`
- `reason`
- `status`
- `assigned_reviewer_id`
- `created_at`
- `resolved_at`

## 9.4 trusted_sources

Fields:

- `id`
- `source_name`
- `source_type`
- `source_url`
- `verification_status`
- `approved_by`
- `approved_at`
- `created_at`

## 9.5 authority_referrals

Fields:

- `id`
- `report_id`
- `referral_type`
- `destination_reference`
- `approved_by`
- `referral_status`
- `submitted_at`
- `created_at`

Do not store unnecessary sensitive authority correspondence in publicly accessible records.

# 10. Private Vulnerability Disclosure

Schema: `disclosure`

This is separate from public reporting.

## 10.1 disclosure_reports

Fields:

- `id`
- `researcher_id`
- `affected_organization_id`
- `title`
- `description`
- `severity`
- `status`
- `submitted_at`
- `created_at`
- `updated_at`

## 10.2 disclosure_evidence

Fields:

- `id`
- `disclosure_report_id`
- `uploaded_by`
- `storage_bucket`
- `storage_object_path`
- `file_hash`
- `scan_status`
- `created_at`

## 10.3 disclosure_assets

Fields:

- `id`
- `disclosure_report_id`
- `asset_identifier`
- `asset_type`
- `authorization_scope`
- `created_at`

## 10.4 disclosure_triage

Fields:

- `id`
- `disclosure_report_id`
- `reviewer_id`
- `decision`
- `severity_assessment`
- `notes`
- `created_at`

## 10.5 disclosure_assignments

Fields:

- `id`
- `disclosure_report_id`
- `assigned_to`
- `assigned_by`
- `status`
- `created_at`

## 10.6 disclosure_communications

Fields:

- `id`
- `disclosure_report_id`
- `sender_id`
- `recipient_type`
- `message_reference`
- `communication_status`
- `created_at`

## 10.7 disclosure_remediation

Fields:

- `id`
- `disclosure_report_id`
- `organization_id`
- `status`
- `remediation_summary`
- `completed_at`
- `created_at`

## 10.8 disclosure_retests

Fields:

- `id`
- `disclosure_report_id`
- `reviewer_id`
- `result`
- `notes`
- `tested_at`

## 10.9 disclosure_publication_approvals

Fields:

- `id`
- `disclosure_report_id`
- `approved_by`
- `publication_scope`
- `approval_status`
- `approved_at`

All disclosure tables require strict access control.

# 11. Awareness Data Model

Schema: `awareness`

## 11.1 articles

Fields:

- `id`
- `title`
- `slug`
- `summary`
- `content`
- `category`
- `status`
- `author_id`
- `published_at`
- `created_at`
- `updated_at`

## 11.2 quizzes

Fields:

- `id`
- `article_id`
- `title`
- `question_count`
- `pass_percentage`
- `status`
- `created_at`

Initial standard quiz configuration:

- Five questions.
- Four correct answers required.
- 80% passing threshold.

## 11.3 questions

Fields:

- `id`
- `quiz_id`
- `question_text`
- `explanation`
- `difficulty`
- `status`
- `created_at`

## 11.4 question_options

Fields:

- `id`
- `question_id`
- `option_text`
- `is_correct`
- `created_at`

Correct answers must never be exposed to clients before quiz submission.

## 11.5 quiz_attempts

Fields:

- `id`
- `quiz_id`
- `user_id`
- `attempt_number`
- `started_at`
- `submitted_at`
- `correct_count`
- `total_count`
- `percentage`
- `passed`
- `status`

## 11.6 quiz_attempt_answers

Fields:

- `id`
- `attempt_id`
- `question_id`
- `selected_option_id`
- `is_correct`
- `answered_at`

Ensure the selected option belongs to the referenced question.

## 11.7 token_ledger

Purpose: Authoritative token transaction history.

Fields:

- `id`
- `user_id`
- `transaction_type`
- `amount`
- `source_type`
- `source_id`
- `idempotency_key`
- `created_at`

Rules:

- Do not rely on a client-provided token balance.
- Use an immutable transaction ledger design.
- Protect against duplicate awards.
- Validate all reward eligibility server-side.
- Do not allow arbitrary negative or positive token changes.

A cached balance may be added later, but the ledger remains authoritative.

## 11.8 badges

Fields:

- `id`
- `name`
- `description`
- `badge_type`
- `criteria`
- `status`
- `created_at`

## 11.9 user_badges

Fields:

- `id`
- `user_id`
- `badge_id`
- `earned_at`
- `source_reference`

Unique rule:

`(user_id, badge_id)`

## 11.10 leaderboard_periods

Fields:

- `id`
- `period_type`
- `starts_at`
- `ends_at`
- `status`
- `created_at`

## 11.11 leaderboard_entries

Fields:

- `id`
- `period_id`
- `user_id`
- `score`
- `rank`
- `calculated_at`

The leaderboard must be based on server-authoritative activity and anti-abuse rules.

## 11.12 reward_catalog

Fields:

- `id`
- `name`
- `description`
- `token_cost`
- `stock_quantity`
- `status`
- `created_at`

## 11.13 reward_claims

Fields:

- `id`
- `user_id`
- `reward_id`
- `token_cost_snapshot`
- `status`
- `idempotency_key`
- `claimed_at`

## 11.14 reward_fulfillment

Fields:

- `id`
- `reward_claim_id`
- `fulfillment_status`
- `fulfillment_reference_protected`
- `fulfilled_at`
- `created_at`

Reward claims and token deductions must be handled transactionally.

# 12. Suraksha Lab Data Model

Schema: `lab`

## 12.1 scenarios

Fields:

- `id`
- `scenario_code`
- `title`
- `description`
- `scenario_type`
- `visibility`
- `difficulty`
- `version`
- `status`
- `created_at`

Scenario types:

- public_education
- enterprise_defensive

Keep public educational scenarios separate from enterprise assessment scenarios through authorization and ownership rules.

## 12.2 simulation_runs

Fields:

- `id`
- `scenario_id`
- `user_id`
- `organization_id`
- `assessment_id`
- `status`
- `started_at`
- `completed_at`

The applicable ownership fields must be validated according to scenario type.

## 12.3 simulation_results

Fields:

- `id`
- `simulation_run_id`
- `metric_type`
- `metric_value`
- `result_payload`
- `created_at`

Do not expose enterprise results through public simulation APIs.

# 13. Enterprise Data Model

Schema: `enterprise`

## 13.1 internal_incidents

Fields:

- `id`
- `organization_id`
- `submitted_by`
- `title`
- `description`
- `incident_category`
- `severity`
- `status`
- `occurred_at`
- `created_at`
- `updated_at`

## 13.2 enterprise_settings

Defined earlier in this document.

All organization-owned rows must include a tenant identifier where appropriate.

Nested child records must retain tenant ownership through a validated parent relationship.

# 14. Assurance Data Model

Schema: `assurance`

## 14.1 assessment_profiles

Purpose: Industry-specific assessment configurations.

Fields:

- `id`
- `profile_name`
- `industry_type`
- `description`
- `status`
- `created_at`

## 14.2 methodology_versions

Fields:

- `id`
- `version`
- `methodology_name`
- `effective_from`
- `effective_until`
- `status`
- `created_at`

Methodologies must be versioned so previous scores remain reproducible.

## 14.3 assessment_criteria

Fields:

- `id`
- `methodology_version_id`
- `profile_id`
- `criterion_code`
- `criterion_name`
- `weight`
- `minimum_threshold`
- `is_mandatory`
- `created_at`

## 14.4 assessments

Fields:

- `id`
- `organization_id`
- `assessment_profile_id`
- `methodology_version_id`
- `product_name`
- `product_version`
- `status`
- `requested_by`
- `started_at`
- `completed_at`
- `created_at`

## 14.5 assessment_scopes

Fields:

- `id`
- `assessment_id`
- `scope_description`
- `authorized_assets`
- `excluded_assets`
- `authorization_reference`
- `approved_by`
- `approved_at`
- `created_at`

Testing must not exceed the approved scope.

## 14.6 assessment_agents

Fields:

- `id`
- `assessment_id`
- `organization_id`
- `agent_identifier`
- `agent_version`
- `certificate_reference`
- `status`
- `last_seen_at`
- `revoked_at`
- `created_at`

Do not store raw private keys in ordinary database fields.

## 14.7 assessment_scenario_packages

Fields:

- `id`
- `assessment_id`
- `package_version`
- `package_digest`
- `signature_reference`
- `valid_from`
- `expires_at`
- `status`
- `created_at`

## 14.8 assessment_runs

Fields:

- `id`
- `assessment_id`
- `agent_id`
- `scenario_package_id`
- `run_number`
- `status`
- `nonce_reference`
- `started_at`
- `completed_at`

## 14.9 assessment_result_envelopes

Fields:

- `id`
- `assessment_run_id`
- `agent_id`
- `package_digest`
- `result_digest`
- `signature_reference`
- `protocol_version`
- `received_at`
- `validation_status`

Result records must be protected against tampering and replay.

## 14.10 assessment_metrics

Fields:

- `id`
- `assessment_run_id`
- `criterion_id`
- `metric_name`
- `metric_value`
- `metric_unit`
- `evidence_reference`
- `created_at`

## 14.11 assessment_score_snapshots

Fields:

- `id`
- `assessment_id`
- `methodology_version_id`
- `calculation_version`
- `score`
- `score_band`
- `score_payload`
- `calculated_at`
- `approved_for_reporting_at`

Store snapshots rather than recalculating old scores using a changed methodology.

## 14.12 assessment_reports

Fields:

- `id`
- `assessment_id`
- `score_snapshot_id`
- `report_version`
- `storage_bucket`
- `storage_object_path`
- `report_hash`
- `status`
- `generated_at`

Assessment reports are private by default.

## 14.13 assessment_reviews

Fields:

- `id`
- `assessment_id`
- `reviewer_id`
- `review_type`
- `decision`
- `notes`
- `created_at`

## 14.14 certification_decisions

Fields:

- `id`
- `assessment_id`
- `decision`
- `decision_reason`
- `decision_reference`
- `created_at`

Certification decisions require governance controls, reviewer separation and an approved decision process.

## 14.15 publication_consents

Fields:

- `id`
- `assessment_id`
- `organization_id`
- `consented_by`
- `publication_scope`
- `consent_version`
- `status`
- `consented_at`
- `withdrawn_at`

A consent record must identify exactly what information may be published.

## 14.16 certifications

Fields:

- `id`
- `assessment_id`
- `organization_id`
- `certification_number`
- `product_name`
- `scope_summary`
- `issued_at`
- `expires_at`
- `status`
- `revoked_at`
- `created_at`

A certification must be tied to the assessed organization, product, version and scope.

A public verification endpoint must expose only approved fields.

# 15. Audit Data Model

Schema: `audit`

## 15.1 audit_events

Fields:

- `id`
- `actor_user_id`
- `actor_type`
- `organization_id`
- `action`
- `resource_type`
- `resource_id`
- `request_id`
- `ip_address_protected`
- `user_agent_summary`
- `outcome`
- `event_metadata`
- `created_at`

Rules:

- Audit important security and administrative operations.
- Restrict update and delete permissions.
- Avoid recording credentials and raw tokens.
- Avoid unnecessary sensitive evidence.
- Use independent backup and tamper-evidence controls where justified.

## 15.2 transactional_outbox

Purpose: Reliable publication of events to background workers.

Fields:

- `id`
- `event_type`
- `aggregate_type`
- `aggregate_id`
- `payload`
- `status`
- `attempt_count`
- `created_at`
- `published_at`

Outbox processing must be idempotent.

# 16. Entity Relationship Overview

```mermaid id="g5yr3q"
erDiagram
    PROFILES ||--o{ REPORTS : submits
    REPORTS ||--o{ REPORT_EVIDENCE : contains
    REPORTS ||--o{ REVIEW_CASES : reviewed_in
    REVIEW_CASES ||--o{ REVIEW_DECISIONS : has
    REPORTS }o--o{ THREATS : linked_to
    THREATS ||--o{ INCIDENTS : has
    THREATS }o--o{ CAMPAIGNS : associated_with
    REPORTS ||--o{ COMMENTS : contains

    PROFILES ||--o{ USER_ROLES : receives
    ROLES ||--o{ USER_ROLES : assigned
    ROLES }o--o{ PERMISSIONS : grants

    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERS : contains
    ORGANIZATIONS ||--o{ INTERNAL_INCIDENTS : owns

    ARTICLES ||--o{ QUIZZES : teaches
    QUIZZES ||--o{ QUESTIONS : contains
    QUESTIONS ||--o{ QUESTION_OPTIONS : offers
    PROFILES ||--o{ QUIZ_ATTEMPTS : attempts
    QUIZ_ATTEMPTS ||--o{ QUIZ_ATTEMPT_ANSWERS : contains

    ORGANIZATIONS ||--o{ ASSESSMENTS : requests
    ASSESSMENTS ||--o{ ASSESSMENT_RUNS : has
    ASSESSMENT_RUNS ||--o{ ASSESSMENT_METRICS : produces
    ASSESSMENTS ||--o{ ASSESSMENT_SCORE_SNAPSHOTS : produces
    ASSESSMENTS ||--o{ CERTIFICATIONS : may_receive
```

This is a domain-level relationship diagram. The physical schema may require additional linking tables and composite foreign keys.

# 17. Supabase Storage Design

Supabase Storage is the selected file-storage platform.

Suggested private buckets:

| Bucket | Purpose |
|---|---|
| `report-evidence` | Report evidence |
| `disclosure-evidence` | Private vulnerability disclosure evidence |
| `assessment-reports` | Confidential assessment reports |
| `profile-media` | Approved profile media |

Storage requirements:

- Private buckets by default.
- No public access to evidence.
- Access controlled by authenticated identity and resource authorization.
- Short-lived signed download URLs where appropriate.
- File size limits.
- Content-type verification.
- Malware scanning.
- Safe object naming.
- Upload lifecycle tracking.
- Retention and deletion policies.

Example object paths:

```text
report-evidence/{user_id}/{report_id}/{evidence_id}
disclosure-evidence/{organization_id}/{disclosure_id}/{evidence_id}
assessment-reports/{organization_id}/{assessment_id}/{report_id}
profile-media/{user_id}/{media_id}
```

The path is a storage organization convention, not an authorization mechanism.

Storage policies must validate ownership and parent-resource access. Never trust an arbitrary organization or user ID supplied in the object path.

# 18. Row Level Security Strategy

Enable RLS on tables containing protected user, organization or security data.

RLS must be combined with backend authorization.

## 18.1 Public data

Only approved public fields should be accessible through public queries.

Do not expose private evidence or internal reviewer notes.

## 18.2 User-owned data

A user can access permitted records belonging to them.

## 18.3 Organization-owned data

An organization member can access only records for which they have the required organization permissions.

## 18.4 Reviewer data

Moderation and assessment tables must be accessible only to authorized reviewers.

## 18.5 Service-role access

Privileged service-role connections can bypass RLS.

The backend must still enforce:
- Authentication.
- Role permissions.
- Resource ownership.
- Tenant membership.
- Workflow permissions.
- Audit requirements.

## 18.6 Policy implementation requirements

Before production:

- Write explicit policies for each protected table.
- Test SELECT, INSERT, UPDATE and DELETE separately.
- Test nested child records.
- Test cross-tenant access.
- Test anonymous access.
- Test service-role operations.
- Test Storage object policies.
- Verify helper functions cannot be abused.

Any `SECURITY DEFINER` helper function must use a pinned safe `search_path`, narrowly scoped ownership and execution grants.

# 19. Data Integrity Constraints

The physical implementation must enforce:

- Primary keys.
- Foreign keys.
- Unique identifiers.
- Non-null required fields.
- Valid status values.
- Valid date ranges.
- Valid score ranges.
- Non-negative file sizes.
- Unique token idempotency keys.
- Unique user-role assignments where applicable.
- Unique organization membership pairs.
- Valid assessment ownership.
- Valid scenario and assessment relationships.
- Valid quiz answer relationships.
- Valid certification identifiers.

Use composite foreign keys where necessary to ensure a child record cannot reference a parent belonging to a different organization.

# 20. Indexing Strategy

Initial index candidates:

## Identity

- `profiles.username`
- `user_roles.user_id`
- `user_roles.role_id`

## Network

- `reports.status`
- `reports.category`
- `reports.created_at`
- `reports.submitted_by`
- `threats.threat_number`
- `incidents.threat_id`
- `campaigns.campaign_number`

## Verification

- `review_cases.status`
- `review_cases.assigned_reviewer_id`
- `review_decisions.review_case_id`

## Awareness

- `articles.slug`
- `quiz_attempts.user_id`
- `token_ledger.user_id`
- `leaderboard_entries.period_id`

## Enterprise

- `organization_members.organization_id`
- `organization_members.user_id`
- `internal_incidents.organization_id`

## Assurance

- `assessments.organization_id`
- `assessment_runs.assessment_id`
- `assessment_agents.agent_identifier`
- `certifications.certification_number`

Indexes must be validated against actual query patterns. Avoid indiscriminately indexing every column.

# 21. Data Classification and Retention

Classify data as:

1. Public.
2. Internal.
3. Confidential.
4. Highly sensitive.

Examples:

| Data | Classification |
|---|---|
| Published awareness article | Public |
| Public verified threat summary | Public |
| Unpublished report | Confidential |
| Evidence files | Highly sensitive |
| Enterprise incident | Confidential |
| Assessment score | Confidential |
| Agent private keys | Highly sensitive |
| Private vulnerability disclosure | Highly sensitive |
| Audit events | Internal or confidential depending on content |

Retention periods must be established through legal and operational review.

Do not assume every record should be stored forever.

# 22. Migration Strategy

Database migrations must be version-controlled.

Proposed migration groups:

```text
database/
└── migrations/
    ├── 001_extensions_shared_identity.sql
    ├── 002_rbac.sql
    ├── 003_organizations.sql
    ├── 004_reports_evidence.sql
    ├── 005_threats_incidents_campaigns.sql
    ├── 006_intelligence.sql
    ├── 007_verification.sql
    ├── 008_disclosure.sql
    ├── 009_awareness_content_quizzes.sql
    ├── 010_awareness_rewards.sql
    ├── 011_lab.sql
    ├── 012_assessment_methodology.sql
    ├── 013_assessments_agents.sql
    ├── 014_results_scoring.sql
    ├── 015_certification_consent.sql
    ├── 016_audit_outbox.sql
    ├── 017_rls_storage_policies.sql
    └── 018_indexes_performance.sql
```

These are planned migration filenames, not files that have already been created.

# 23. Database Testing Requirements

## 23.1 Structural tests

- Required schemas exist.
- Required tables exist.
- Primary keys are valid.
- Foreign keys are valid.
- Unique constraints work.
- CHECK constraints reject invalid values.
- Indexes exist.

## 23.2 Authorization tests

- Anonymous users cannot access private records.
- Users cannot access another user's private evidence.
- Organization A cannot access Organization B.
- Reviewers cannot access unauthorized cases.
- Public endpoints expose only approved fields.
- Service-role operations still apply application authorization.

## 23.3 Integrity tests

- Duplicate threat identifiers are rejected.
- Duplicate memberships are rejected.
- Invalid quiz options are rejected.
- Duplicate reward allocation is prevented.
- Invalid assessment ownership is rejected.
- Certification cannot exist without an eligible approved assessment.
- Replayed assessment results are rejected.

## 23.4 Storage tests

- Unauthorized upload rejected.
- Unauthorized download rejected.
- Cross-user access rejected.
- Cross-tenant access rejected.
- Invalid object paths rejected.
- Incomplete upload cleanup works.

# 24. Important Design Risks and Decisions Still Required

1. Exact PostgreSQL data types and physical constraints must be written.
2. RLS policies must be implemented and tested.
3. Supabase Storage policies must be implemented and tested.
4. Composite tenant foreign keys must be designed.
5. Threat number generation must be concurrency-safe.
6. Audit immutability needs stronger tamper-evidence design.
7. Evidence encryption and key management need final design.
8. Assessment-agent certificate authority and key lifecycle need final design.
9. Assessment result signatures and replay prevention need protocol-level design.
10. Score methodology requires independent calibration.
11. Certification approval quorum needs governance approval.
12. Retention periods require legal and operational approval.
13. Reward anti-abuse rules require pilot calibration.
14. Polymorphic resource references need explicit referential-integrity solutions.
15. Database and Storage upload operations need reconciliation logic.

# 25. Source-of-Truth Rules

- Supabase Auth is authoritative for authentication identities.
- `identity.profiles` is authoritative for application profile data.
- `identity` role and membership records are authoritative for application authorization.
- PostgreSQL is authoritative for structured domain records.
- Supabase Storage is authoritative for stored evidence file bytes.
- `awareness.token_ledger` is authoritative for token transactions.
- Versioned assessment score snapshots are authoritative for historical scores.
- Formal certification decisions are authoritative for certification status.
- Audit events are the authoritative application record of recorded actions, subject to the integrity limitations documented in the security design.

Redis, browser state and frontend caches must never become authoritative sources for these records.

# 26. What You Must Do

## Actions

1. Open the project in VS Code.
2. Open `docs`.
3. Create `04-database-design-v2.md`.
4. Paste this entire document.
5. Save using `Ctrl + S`.
6. Confirm the file appears in Explorer.

## Expected structure

```text
V-SURAKSHA/
└── docs/
    ├── 01-product-requirements.md
    ├── 02-system-architecture.md
    ├── 03-api-contract.md
    └── 04-database-design-v2.md
```

## Completion checklist

- [ ] Database design document created.
- [ ] All schema definitions retained.
- [ ] Entity relationships retained.
- [ ] Storage design retained.
- [ ] RLS requirements retained.
- [ ] Migration strategy retained.
- [ ] File saved.

# 27. Document Control

**Document:** Database Design Specification  
**ID:** VS-DB-001  
**Version:** 2.0  
**Status:** Detailed logical design baseline  
**Next document:** Security and Authorization Specification

This document has not been converted into executable SQL, deployed or tested. The next database implementation phase must produce concrete migrations, constraints, RLS policies and Storage policies before this design can be considered implementation-ready.