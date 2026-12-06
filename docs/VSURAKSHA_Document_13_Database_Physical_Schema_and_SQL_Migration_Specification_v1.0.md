# V**SURAKSHA** — Document 13
## Database Physical Schema and SQL Migration Specification

**Document ID:** VS-DOC-13  
**Version:** 1.0  
**Status:** Draft engineering specification  
**Prepared:** 7 December 2026  
**Owner:** V**SURAKSHA**  
**Depends on:** Database Design V2.0, System Architecture, Functional Requirements, Workflow and State-Machine Specification, Security and Authorization Specification  
**Next document:** Document 14 — API Implementation Specification

---

## 1. Purpose

This document translates the logical database design in Database Design V2.0 into a physical PostgreSQL implementation plan for V**SURAKSHA**. It defines:

- PostgreSQL schemas, naming and type conventions.
- Concrete relational patterns, constraints and referential integrity.
- Tenant-safe relationships for enterprise data.
- Threat identifier generation.
- Evidence metadata and Supabase Storage authorization.
- Intelligence, verification, awareness, simulation and assurance persistence.
- Row-Level Security (RLS) design.
- Migration ordering, rollback discipline and test strategy.
- Operational safeguards for backups, retention, audit and performance.

This is an implementation specification, not a claim that the complete database has been created. SQL examples are representative migration-ready patterns. They must be reconciled with the final API and workflow contracts, assembled into migrations, parsed, executed and tested in a disposable Supabase project before use.

## 2. Decisions and design principles

### 2.1 Confirmed product decisions

| Decision | Selected direction |
|---|---|
| Evidence storage | Supabase Storage |
| Initial audience | Public users and enterprise/fintech organizations |
| Launch | Controlled pilot |
| Team | Solo developer initially |
| Frontend | JavaScript only; no TypeScript |
| Backend | Python FastAPI |
| Database | PostgreSQL through Supabase |
| Authentication | Supabase Auth as identity/JWT issuer |
| Architecture | Modular monolith initially |
| Enterprise agent transport | Authenticated outbound connection using mTLS; offline signed package fallback |

### 2.2 Non-negotiable database principles

1. A UUID is the primary identity of a record. Human-readable identifiers are secondary display identifiers.
2. Tenant-owned rows must be tied to an organization and protected against cross-tenant reads and writes.
3. Public visibility is explicit. A record is not public merely because it exists.
4. A report, an incident, a threat pattern and a campaign are different entities.
5. Evidence metadata and evidence bytes have separate lifecycles.
6. AI outputs are versioned, attributable and distinguishable from human decisions.
7. Certification decisions are made by authorized humans under a published methodology; AI does not independently certify.
8. Scores are private by default. Publication requires explicit, scoped consent.
9. No score or badge is created for non-participation.
10. Audit history must be difficult to alter and must not be treated as absolutely immutable against privileged infrastructure compromise.
11. Every reward or financial-like entitlement must be ledgered and idempotent.
12. Database constraints are a second line of defense, not a substitute for backend authorization.

## 3. PostgreSQL schemas

Use separate PostgreSQL schemas to establish ownership boundaries and keep the modular monolith organized.

| Schema | Responsibility |
|---|---|
| `shared` | Common enums, utility functions and shared reference values |
| `identity` | Profiles, roles, permissions and user-role assignments |
| `enterprise` | Organizations, memberships, invitations and tenant settings |
| `network` | Public/community reports, evidence metadata, threats, incidents and campaigns |
| `intelligence` | Sources, analysis jobs/results, indicators and relationships |
| `verification` | Review cases, decisions, appeals, trusted sources and authority referrals |
| `disclosure` | Private vulnerability disclosure workflow |
| `awareness` | Articles, quizzes, attempts, tokens, badges, leaderboards and rewards |
| `lab` | Scenarios, simulation runs and simulation events/results |
| `assurance` | Methodologies, criteria, assessments, agents, scores, reviews and certifications |
| `audit` | Audit events and transactional outbox |

Do not create schemas solely for visual organization if the migration and access model cannot maintain them. PostgreSQL grants and RLS policies must be explicit for each schema/table.

## 4. Naming and data-type conventions

### 4.1 Naming

- Use `snake_case` for schemas, tables, columns, indexes and constraints.
- Use plural table names consistently.
- Primary keys: `id`.
- Foreign keys: `<referenced_entity>_id`.
- Timestamps: `created_at`, `updated_at`, and lifecycle-specific timestamps.
- Boolean names should read naturally, e.g. `is_active`, `is_public`.
- Index names: `idx_<table>_<columns>`.
- Unique constraints: `uq_<table>_<columns>`.
- Check constraints: `ck_<table>_<rule>`.
- Foreign keys: `fk_<table>_<referenced_table>`.

### 4.2 Types

| Data | PostgreSQL type |
|---|---|
| Primary/foreign identifiers | `uuid` |
| Human-readable IDs | `text` with a check/unique constraint |
| Dates and event timestamps | `timestamptz` |
| Calendar-only dates | `date` |
| Counters | `integer` or `bigint` |
| Scores and precise rates | `numeric(p,s)` |
| Currency-like values | `numeric(12,2)` plus ISO currency code |
| Short state/category | `text` with `CHECK`, or a PostgreSQL enum where stable |
| Flexible metadata | `jsonb`, only where schema flexibility is justified |
| Digests | `bytea` or lowercase hexadecimal `text` with fixed-length validation |
| Long text | `text` |
| Small flags | `boolean` |

Use `timestamptz` for instants. Store and compare instants in UTC; render them in the user's locale in the application. Avoid `timestamp without time zone` for operational events.

### 4.3 UUID generation

Use `gen_random_uuid()` where available in the chosen PostgreSQL version. Confirm extension/function availability in the target Supabase environment. Do not assume a locally installed extension is automatically enabled in production.

### 4.4 Common timestamp pattern

Most mutable domain tables should use:

```sql
created_at timestamptz NOT NULL DEFAULT now(),
updated_at timestamptz NOT NULL DEFAULT now()
```

A shared trigger may update `updated_at`, but it must be installed consistently and tested. Append-only tables such as audit events and token ledger entries should not expose normal update/delete paths.

Do not add soft deletion to every table. Use it only where recovery, moderation or legal retention requires it. For immutable/audit records, preserve history rather than overwriting.

## 5. Core identity and authorization model

### 5.1 Identity

Supabase Auth owns credential authentication. `identity.profiles.id` should equal `auth.users.id`; do not duplicate password hashes or authentication secrets in the application schema.

Representative DDL:

```sql
CREATE TABLE identity.profiles (
    id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    display_name text NOT NULL,
    avatar_object_path text,
    account_status text NOT NULL DEFAULT 'active'
        CHECK (account_status IN ('active', 'restricted', 'suspended', 'closed')),
    preferred_locale text NOT NULL DEFAULT 'en',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE identity.roles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    role_key text NOT NULL UNIQUE,
    display_name text NOT NULL,
    description text,
    is_system_role boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE identity.permissions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    permission_key text NOT NULL UNIQUE,
    description text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE identity.role_permissions (
    role_id uuid NOT NULL REFERENCES identity.roles(id) ON DELETE CASCADE,
    permission_id uuid NOT NULL REFERENCES identity.permissions(id) ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE identity.user_roles (
    user_id uuid NOT NULL REFERENCES identity.profiles(id) ON DELETE CASCADE,
    role_id uuid NOT NULL REFERENCES identity.roles(id) ON DELETE RESTRICT,
    granted_by uuid REFERENCES identity.profiles(id) ON DELETE SET NULL,
    granted_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz,
    PRIMARY KEY (user_id, role_id),
    CHECK (expires_at IS NULL OR expires_at > granted_at)
);
```

The global role table is suitable for platform-wide roles. Organization-scoped roles belong in membership/assignment records and must include an organization identifier. Do not use one global `fintech_admin` role to imply access to every tenant.

### 5.2 Organizations and membership

An organization is a tenant boundary. Use composite keys to make tenant ownership part of relational integrity.

```sql
CREATE TABLE enterprise.organizations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    legal_name text NOT NULL,
    display_name text NOT NULL,
    organization_status text NOT NULL DEFAULT 'pending'
        CHECK (organization_status IN ('pending', 'verified', 'suspended', 'closed')),
    verification_status text NOT NULL DEFAULT 'not_started'
        CHECK (verification_status IN ('not_started', 'in_review', 'verified', 'rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, organization_status)
);

CREATE TABLE enterprise.organization_members (
    organization_id uuid NOT NULL REFERENCES enterprise.organizations(id) ON DELETE RESTRICT,
    user_id uuid NOT NULL REFERENCES identity.profiles(id) ON DELETE RESTRICT,
    membership_role text NOT NULL
        CHECK (membership_role IN ('owner', 'admin', 'analyst', 'viewer', 'assessment_contact')),
    membership_status text NOT NULL DEFAULT 'invited'
        CHECK (membership_status IN ('invited', 'active', 'suspended', 'removed')),
    invited_by uuid REFERENCES identity.profiles(id) ON DELETE SET NULL,
    joined_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (organization_id, user_id),
    CHECK ((membership_status = 'active' AND joined_at IS NOT NULL)
        OR membership_status <> 'active')
);
```

For tenant-owned child records, prefer a composite foreign key `(organization_id, parent_id)` referencing a parent `UNIQUE (organization_id, id)`. This prevents accidentally attaching a child row to a parent in another organization.

Example:

```sql
ALTER TABLE enterprise.organizations
    ADD CONSTRAINT uq_organizations_id_id UNIQUE (id, id);
```

In practice, parent tables should declare `UNIQUE (organization_id, id)` where they have an `organization_id`. Do not use the illustrative redundant constraint above for a global organization row; it only demonstrates the concept.

### 5.3 Authorization source of truth

- Supabase Auth validates the user identity.
- FastAPI validates JWT signature, issuer, audience, expiry and subject.
- Backend loads current roles and organization memberships from trusted database records.
- Client-supplied role names, organization IDs and permission claims are not authoritative.
- RLS provides database-level enforcement for user-context requests.
- Backend service-role connections bypass RLS and therefore require explicit authorization checks in every service operation.

## 6. Network domain: reports, evidence, threats, incidents and campaigns

### 6.1 Reports

A report is a user/community submission. It is not automatically a verified incident.

```sql
CREATE TABLE network.reports (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reporter_user_id uuid REFERENCES identity.profiles(id) ON DELETE SET NULL,
    category text NOT NULL CHECK (category IN (
        'upi_fraud', 'phishing', 'impersonation', 'account_takeover',
        'malware', 'data_exposure', 'social_engineering', 'other'
    )),
    title text NOT NULL CHECK (length(trim(title)) BETWEEN 5 AND 180),
    description text NOT NULL CHECK (length(trim(description)) BETWEEN 20 AND 20000),
    submission_status text NOT NULL DEFAULT 'submitted'
        CHECK (submission_status IN (
            'submitted', 'ai_analyzed', 'under_review', 'more_information_required',
            'verified', 'rejected', 'resolved', 'archived'
        )),
    visibility text NOT NULL DEFAULT 'private'
        CHECK (visibility IN ('private', 'reviewer_only', 'public_sanitized')),
    occurred_at timestamptz,
    submitted_at timestamptz NOT NULL DEFAULT now(),
    published_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (published_at IS NULL OR visibility = 'public_sanitized')
);
```

Do not put raw payment credentials, OTPs, passwords, full card numbers or unnecessary personal data in report fields. The API must sanitize, reject or redact prohibited content before persistence where feasible.

### 6.2 Evidence metadata

Store file bytes in a private Supabase Storage bucket. Store metadata and authorization relationships in PostgreSQL.

```sql
CREATE TABLE network.report_evidence (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id uuid NOT NULL REFERENCES network.reports(id) ON DELETE RESTRICT,
    uploaded_by uuid REFERENCES identity.profiles(id) ON DELETE SET NULL,
    bucket_name text NOT NULL DEFAULT 'private-evidence',
    object_path text NOT NULL UNIQUE,
    original_filename text,
    media_type text NOT NULL,
    byte_size bigint NOT NULL CHECK (byte_size > 0),
    sha256_hex text,
    scan_status text NOT NULL DEFAULT 'pending'
        CHECK (scan_status IN ('pending', 'clean', 'quarantined', 'failed')),
    evidence_status text NOT NULL DEFAULT 'active'
        CHECK (evidence_status IN ('active', 'restricted', 'deleted')),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (sha256_hex IS NULL OR sha256_hex ~ '^[0-9a-f]{64}$')
);
```

Production refinement:
- Add a unique object path generated by the backend, not by trusting a client filename.
- Enforce size and allowed media types at upload and server-side verification.
- Scan uploads before reviewer access or downstream processing.
- Treat file extension and client-provided MIME type as untrusted.
- Use short-lived signed URLs only after authorization.
- Never make the evidence bucket public.
- Keep evidence download events in the audit trail.
- Establish deletion/retention and legal-hold policy before pilot.

### 6.3 Threats and race-safe human-readable identifiers

Use UUID as the primary key and a sequence-backed human-readable ID for display. Sequence gaps are acceptable; uniqueness and concurrency safety matter more than gaplessness.

```sql
CREATE SEQUENCE network.threat_display_number_seq START 1;

CREATE TABLE network.threats (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    threat_number bigint NOT NULL DEFAULT nextval('network.threat_display_number_seq'),
    threat_id text GENERATED ALWAYS AS
        ('VS-' || lpad(threat_number::text, 6, '0')) STORED,
    title text NOT NULL,
    summary text NOT NULL,
    threat_type text NOT NULL,
    severity text NOT NULL CHECK (severity IN ('informational', 'low', 'medium', 'high', 'critical')),
    confidence numeric(5,2) NOT NULL CHECK (confidence BETWEEN 0 AND 100),
    verification_status text NOT NULL DEFAULT 'under_investigation'
        CHECK (verification_status IN ('community_report', 'under_investigation', 'verified', 'rejected', 'resolved')),
    publication_status text NOT NULL DEFAULT 'private'
        CHECK (publication_status IN ('private', 'public')),
    first_observed_at timestamptz,
    last_observed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (threat_number),
    UNIQUE (threat_id),
    CHECK (last_observed_at IS NULL OR first_observed_at IS NULL
        OR last_observed_at >= first_observed_at)
);
```

The sequence must be owned by the table column in the migration. Restrict direct sequence access if application roles do not need it. Never generate the display ID by `SELECT MAX(...) + 1`; that is race-prone.

### 6.4 Incidents and report-to-threat links

An incident represents a particular event or case. A threat is a pattern or technique. One threat may be associated with many incidents, and an incident may involve multiple threat patterns.

```sql
CREATE TABLE network.incidents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_reference text NOT NULL UNIQUE,
    title text NOT NULL,
    description text,
    incident_status text NOT NULL DEFAULT 'open'
        CHECK (incident_status IN ('open', 'investigating', 'contained', 'resolved', 'closed')),
    confidence numeric(5,2) CHECK (confidence BETWEEN 0 AND 100),
    first_seen_at timestamptz,
    last_seen_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE network.report_threat_links (
    report_id uuid NOT NULL REFERENCES network.reports(id) ON DELETE RESTRICT,
    threat_id uuid NOT NULL REFERENCES network.threats(id) ON DELETE RESTRICT,
    link_reason text NOT NULL,
    linked_by uuid REFERENCES identity.profiles(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (report_id, threat_id)
);

CREATE TABLE network.incident_threat_links (
    incident_id uuid NOT NULL REFERENCES network.incidents(id) ON DELETE RESTRICT,
    threat_id uuid NOT NULL REFERENCES network.threats(id) ON DELETE RESTRICT,
    relationship_type text NOT NULL,
    confidence numeric(5,2) CHECK (confidence BETWEEN 0 AND 100),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (incident_id, threat_id)
);
```

Add `incident_report_links` as a separate junction table rather than a polymorphic `(resource_type, resource_id)` reference.

### 6.5 Campaigns

A campaign groups related incidents/threat activity. It must not imply attribution to a real person or organization without substantiated evidence and human review.

```sql
CREATE TABLE network.campaigns (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_reference text NOT NULL UNIQUE,
    title text NOT NULL,
    summary text NOT NULL,
    campaign_status text NOT NULL DEFAULT 'emerging'
        CHECK (campaign_status IN ('emerging', 'active', 'dormant', 'closed', 'disputed')),
    confidence numeric(5,2) NOT NULL CHECK (confidence BETWEEN 0 AND 100),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE network.threat_campaign_links (
    threat_id uuid NOT NULL REFERENCES network.threats(id) ON DELETE RESTRICT,
    campaign_id uuid NOT NULL REFERENCES network.campaigns(id) ON DELETE RESTRICT,
    relationship_reason text NOT NULL,
    confidence numeric(5,2) CHECK (confidence BETWEEN 0 AND 100),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (threat_id, campaign_id)
);
```

## 7. Intelligence persistence

### 7.1 Sources and provenance

Every imported or externally sourced intelligence item must retain provenance.

Recommended fields:
- `id uuid`
- `source_type`
- `source_name`
- `source_url` where safe and appropriate
- `publisher`
- `retrieved_at`
- `published_at`
- `content_digest`
- `trust_level`
- `license_or_usage_notes`
- `is_active`
- `created_at`

Do not store scraped content in violation of source terms. Store a digest and minimal provenance when full content retention is not permitted.

### 7.2 Analysis jobs and results

Use separate job and result tables. Jobs are operational state; results are versioned model output.

Required job fields:
- `id`, `subject_report_id` (nullable if other supported subjects are added through explicit link tables), `job_type`, `status`, `requested_by`, `attempt_count`, `idempotency_key`, `model_name`, `model_version`, `prompt_version`, `started_at`, `completed_at`, `error_code`, `created_at`.
- Unique idempotency key within a clearly defined scope.
- Status check: `queued`, `running`, `succeeded`, `failed`, `cancelled`.

Result fields:
- `id`, `job_id`, `result_version`, `classification`, `severity`, `confidence`, `summary`, `extracted_entities jsonb`, `reason_codes jsonb`, `created_at`.
- Unique `(job_id, result_version)`.
- Store only data that has a defined consumer and retention purpose.
- Mark model output as AI-generated; do not silently overwrite human review decisions.

### 7.3 Indicators and relationships

Indicators may include domains, URLs, IP addresses, hashes or other approved indicator types. Treat them as untrusted input and do not automatically visit, execute or resolve them.

Recommended indicator fields:
- `id`, `indicator_type`, `normalized_value`, `display_value`, `first_seen_at`, `last_seen_at`, `confidence`, `source_id`, `created_at`.
- Unique normalized identity should be based on type and normalized value, subject to privacy and retention policy.
- Use a separate link table to associate indicators with threats/incidents.
- Encrypt or restrict highly sensitive indicator values where disclosure could expose a victim or investigation.

## 8. Verification and private disclosure

### 8.1 Verification

Use domain-specific foreign keys and link tables for reviewable resources. Avoid a generic `resource_type/resource_id` pair where referential integrity is required.

Tables:
- `verification.review_cases`
- `verification.review_case_reports`
- `verification.review_case_threats`
- `verification.review_decisions`
- `verification.appeals`
- `verification.trusted_sources`
- `verification.authority_referrals`

Decisions should be append-only records with reviewer, decision, rationale code, safe rationale, timestamp and methodology/policy version where applicable. Corrections should create a new decision or correction event rather than silently rewrite history.

### 8.2 Authority referrals

Store referral status and minimal routing metadata. Do not treat AI output as an instruction to automatically submit a report to an authority. Require an authorized human approval step and a clear legal basis/consent policy.

### 8.3 Vulnerability disclosure

Keep private vulnerability disclosure separate from public reports. Do not expose unpatched details through public feed, search, AI training exports or community comments.

Suggested tables:
- `disclosure.disclosure_reports`
- `disclosure.disclosure_assets`
- `disclosure.disclosure_evidence`
- `disclosure.triage_events`
- `disclosure.assignments`
- `disclosure.communications`
- `disclosure.remediation_events`
- `disclosure.retests`
- `disclosure.publication_approvals`

Each disclosure row should carry a restrictive status and access policy. Consider a separate encrypted storage bucket/prefix and dedicated reviewer roles. Public disclosure requires explicit approval and coordinated disclosure rules.

## 9. Awareness, tokens, badges and rewards

### 9.1 Content and quizzes

Tables:
- `awareness.articles`
- `awareness.quizzes`
- `awareness.questions`
- `awareness.question_options`
- `awareness.quiz_attempts`
- `awareness.quiz_attempt_answers`

Enforce:
- Article publication state and publication timestamps.
- Quiz linked to an article/version.
- Attempt records snapshot the article/quiz version presented.
- Question order and option order may be randomized at runtime.
- Five questions is the default standard quiz configuration.
- Passing threshold is 4/5 (80%) for the standard five-question quiz.
- Store answer correctness and explanation snapshot for reproducibility.
- Prevent duplicate reward issuance for the same qualifying attempt.

Do not rely on the browser to calculate the authoritative score.

### 9.2 Token ledger

Use an append-only ledger. A mutable `users.tokens_balance` field alone is not an adequate financial-like audit trail.

Recommended columns:
- `id`
- `user_id`
- `entry_type` (`earn`, `redeem`, `adjustment`, `reversal`, `expiry`)
- `amount` as signed integer
- `source_type` and source-specific FK/link where possible
- `idempotency_key`
- `reason_code`
- `created_by`
- `created_at`

Unique idempotency key must be scoped to the issuing operation. Balance is derived from ledger entries or maintained as a transactionally updated projection with reconciliation.

### 9.3 Badges, leaderboards and rewards

- Badge awards require unique `(user_id, badge_id)` unless the product explicitly supports repeatable awards.
- Leaderboard periods should have explicit start/end times and a ranking metric definition.
- Store a frozen leaderboard snapshot for a closed period if reward decisions depend on it.
- Reward claims must have a unique claim reference and state transitions.
- Reward fulfillment must be idempotent and auditable.
- Implement anti-abuse controls: duplicate-account signals, rate limits, suspicious attempt patterns and manual review for high-value rewards.
- Awareness tokens must never grant certification or favorable assessment outcomes.

## 10. Lab and live simulation persistence

### 10.1 Separate simulation types

At minimum distinguish:
- `public_educational`
- `internal_detection`
- `enterprise_defensive`

A public educational simulation must not expose enterprise run data. Enterprise simulation records must include `organization_id` and enforce tenant ownership.

### 10.2 Scenarios and runs

Scenario fields:
- `id`, `scenario_key`, `scenario_version`, `scenario_type`, `title`, `description`, `difficulty`, `is_published`, `synthetic_data_only`, `created_at`.
- Unique `(scenario_key, scenario_version)`.

Run fields:
- `id`, `scenario_id`, `scenario_version`, `run_type`, `organization_id` nullable for public runs, `started_by`, `run_status`, `started_at`, `ended_at`, `configuration_digest`, `created_at`.
- For enterprise rows, enforce organization membership and same-tenant relationships.
- Store authoritative results server-side.

### 10.3 Simulation event contract

For live node tracking, persist or stream event envelopes with:
- `event_id` UUID.
- `simulation_run_id`.
- `sequence_number` monotonically increasing within a run.
- `occurred_at` timestamptz.
- `event_type`.
- `scenario_step_id`.
- `correlation_id`.
- `related_node_ids`.
- Safe structured payload.
- Schema version.

Unique `(simulation_run_id, sequence_number)` and unique `event_id` prevent duplicates. The backend is authoritative; browser visualization is a projection. Use authenticated WebSocket subscriptions, tenant authorization, replay from a sequence number and explicit gap detection. Do not let the client manufacture authoritative events or metrics.

For high-volume events, begin with PostgreSQL partitioning only after measured need. A simpler bounded event table or object-store export may be adequate for the controlled pilot.

## 11. Enterprise and assurance schema

### 11.1 Enterprise incidents and settings

Tenant-owned tables must include `organization_id NOT NULL` and composite uniqueness for parent references. Add composite foreign keys to enforce tenant consistency.

Example pattern:

```sql
CREATE TABLE enterprise.internal_incidents (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    organization_id uuid NOT NULL REFERENCES enterprise.organizations(id) ON DELETE RESTRICT,
    title text NOT NULL,
    description text,
    status text NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'investigating', 'contained', 'resolved', 'closed')),
    created_by uuid REFERENCES identity.profiles(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id),
    UNIQUE (organization_id, id)
);
```

A child row referencing this incident should carry both `organization_id` and `internal_incident_id`, then use:

```sql
FOREIGN KEY (organization_id, internal_incident_id)
REFERENCES enterprise.internal_incidents (organization_id, id)
ON DELETE RESTRICT
```

This prevents a child record from one tenant referencing a parent incident belonging to another tenant.

### 11.2 Assurance tables

Use separate tables for:
- `assurance.methodology_versions`
- `assurance.assessment_criteria`
- `assurance.assessments`
- `assurance.assessment_scopes`
- `assurance.assessment_agents`
- `assurance.scenario_packages`
- `assurance.assessment_runs`
- `assurance.result_envelopes`
- `assurance.assessment_metrics`
- `assurance.score_snapshots`
- `assurance.assessment_reports`
- `assurance.assessment_reviews`
- `assurance.certification_decisions`
- `assurance.publication_consents`
- `assurance.certifications`
- `assurance.certification_events`

Important constraints:
- Every assessment references a fixed methodology version.
- Every score snapshot references the assessment, methodology version and scoring algorithm version.
- Score dimensions and weights are stored as reproducible snapshot data.
- A certification decision records reviewers, decision, rationale, quorum/approval evidence and timestamp.
- A certification references the assessed organization/product/scope/version and has validity dates.
- A public badge is only verifiable when status is valid and consent/publication policy permits.
- `publication_consents` record the exact fields authorized for publication, consent actor, timestamp, expiry/revocation and policy version.
- A completed assessment without consent remains private.
- A non-participating organization has no score and no badge.

### 11.3 Agent package and result integrity

Persist:
- Agent identity and certificate/key reference (never private key material in ordinary application tables).
- Agent version and capability set.
- Approved package ID, version, digest and signature metadata.
- Assessment run nonce/challenge.
- Package digest and protocol version.
- Result envelope digest/signature metadata.
- Sequence/replay protection fields.
- Revocation/deactivation events.

mTLS authenticates a connection; it does not by itself prove the correctness of a result. Result validation, package signature verification, nonce/challenge, replay protection, agent isolation and independent review remain required.

## 12. Audit and transactional outbox

### 12.1 Audit events

Audit events should capture:
- Actor (user, service, agent or system).
- Action and outcome.
- Resource type and resource ID.
- Organization/tenant context where applicable.
- Request/correlation ID.
- Timestamp.
- Minimal before/after metadata where justified.
- Source IP/user-agent only under approved privacy policy.
- Reason code for sensitive actions.

Restrict update/delete privileges on audit tables. Export or replicate high-value audit records to a separately controlled destination. Database append-only permissions do not guarantee immutability if a privileged attacker controls the database or infrastructure.

### 12.2 Transactional outbox

When a database transaction must trigger an external job/event, write an outbox row in the same transaction as the domain change. A worker publishes it and marks delivery state. Use unique event IDs, retry counters, backoff and idempotent consumers. Do not rely on a direct database write followed by an untracked network call.

## 13. Indexing and query design

Create indexes based on actual query patterns and RLS predicates. Initial candidates:

- Reports: `(submission_status, submitted_at DESC)`, `(category, submitted_at DESC)`, `(reporter_user_id, submitted_at DESC)`.
- Public threats: `(publication_status, verification_status, updated_at DESC)`.
- Threat links: indexes on both sides of every junction table.
- Organization members: `(user_id, membership_status)` and `(organization_id, membership_status)`.
- Tenant tables: `(organization_id, created_at DESC)` and foreign-key indexes.
- Review queue: `(status, priority, created_at)`.
- Awareness articles: `(publication_status, published_at DESC)`.
- Quiz attempts: `(user_id, quiz_id, submitted_at DESC)`.
- Token ledger: `(user_id, created_at DESC)` and unique idempotency key.
- Simulation events: unique `(simulation_run_id, sequence_number)`.
- Assessments: `(organization_id, status, created_at DESC)`.
- Certifications: unique `certification_reference`, plus `(organization_id, status, expires_at)`.

PostgreSQL does not automatically create indexes for every foreign key. Add them where joins/deletes/authorization checks need them.

Use GIN indexes on `jsonb` only for demonstrated query needs. Do not index every JSON field. Use full-text search initially if adequate; evaluate a dedicated search engine only when measured requirements justify it.

For every slow query:
1. Capture a representative query and realistic data volume.
2. Run `EXPLAIN (ANALYZE, BUFFERS)` in a safe environment.
3. Confirm RLS predicates do not cause unexpected scans.
4. Add/adjust indexes based on evidence.
5. Re-test write overhead and storage impact.

## 14. Supabase Storage design

### 14.1 Buckets

Initial private buckets:
- `private-evidence`
- `private-disclosure-evidence`
- `private-assessment-artifacts`
- `private-report-exports`

Use public assets (published article images, approved public illustrations) in a separate public bucket only when publication is intended.

### 14.2 Object paths

Use opaque, server-generated paths, for example:

`reports/<report_uuid>/<evidence_uuid>/<random_object_name>`

`disclosures/<disclosure_uuid>/<evidence_uuid>/<random_object_name>`

`organizations/<organization_uuid>/assessments/<assessment_uuid>/<artifact_uuid>`

Do not include names, email addresses, phone numbers, account numbers or sensitive details in object paths.

### 14.3 Authorization

- Storage object policies must validate the authenticated user and corresponding database relationship.
- A report owner may upload/view only according to report policy.
- Reviewers may access evidence only for assigned/authorized cases.
- Enterprise members may access only their organization's permitted objects.
- Disclosure evidence must be more restrictive than ordinary report evidence.
- Use signed URLs with short expiry after authorization; never treat a signed URL as a substitute for authorization at issuance.
- Validate file size, extension, MIME sniffing, malware scan status and content handling server-side.
- Test Storage RLS separately from table RLS.

The Storage API and PostgreSQL metadata are not one atomic transaction. Implement an upload lifecycle:
1. Create authorized pending metadata.
2. Upload to a unique private path.
3. Verify object existence, size and digest.
4. Scan/quarantine.
5. Mark metadata active.
6. Reconcile abandoned pending rows and orphaned objects.
7. Apply retention/deletion policy with audit.

## 15. Row-Level Security strategy

### 15.1 General rules

Enable RLS on every table exposed through Supabase's API. For sensitive tables, enable RLS even if access is intended only through FastAPI. Revoke broad grants where appropriate and explicitly grant only required operations.

RLS policy design must answer:
- Who is the actor?
- What resource is being accessed?
- Is the resource public, owner-only, reviewer-only or tenant-private?
- Is the actor currently an active member of the relevant organization?
- Is the actor assigned to the review/assessment?
- Is the operation allowed for this specific state transition?

### 15.2 Helper functions

A narrowly scoped helper such as `identity.is_active_org_member(org_id)` may simplify policies. If implemented as `SECURITY DEFINER`:
- Set a fixed, trusted `search_path`.
- Schema-qualify referenced objects.
- Revoke execute from `PUBLIC`.
- Grant execute only to intended roles.
- Avoid dynamic SQL unless rigorously constrained.
- Prevent callers from supplying arbitrary identity values.
- Test against privilege escalation and recursive RLS behavior.

Use `auth.uid()` to identify the authenticated user in Supabase user-context policies. Do not trust a user ID passed by the browser as the actor.

### 15.3 Policy patterns

Public read access should be limited to records explicitly marked public and approved for publication. Example pattern (adapt names and role grants to actual deployment):

```sql
ALTER TABLE network.threats ENABLE ROW LEVEL SECURITY;

CREATE POLICY threats_public_read
ON network.threats
FOR SELECT
TO anon, authenticated
USING (
    publication_status = 'public'
    AND verification_status IN ('verified', 'resolved')
);

CREATE POLICY reports_owner_read
ON network.reports
FOR SELECT
TO authenticated
USING (reporter_user_id = auth.uid());

CREATE POLICY reports_owner_insert
ON network.reports
FOR INSERT
TO authenticated
WITH CHECK (reporter_user_id = auth.uid());
```

These are illustrative policies, not a complete policy set. A real deployment must include moderator/reviewer access, public sanitized projections, update-state restrictions, organization membership checks, disclosure isolation, evidence access and all child tables.

For enterprise tables, a policy must validate active membership for the row's `organization_id`; a tenant ID supplied in a request is not proof of membership.

### 15.4 Child-table policy inheritance

RLS does not automatically inherit from a parent table. Every child table must independently enforce access, or access must be exposed only through carefully secured views/functions. Test nested resources such as evidence, comments, simulation events, reports, metrics and assessment artifacts.

### 15.5 Service-role caution

Supabase service-role credentials can bypass RLS. They must:
- Stay server-side in secret storage.
- Never be embedded in browser bundles or public environment variables.
- Be used only in narrowly scoped backend modules.
- Be accompanied by explicit user/tenant authorization checks.
- Be rotated and access-logged.
- Not be used as a blanket shortcut for ordinary user requests.

## 16. Migration engineering

### 16.1 Directory layout

```text
supabase/
  config.toml
  migrations/
    20261207000100_shared_foundation.sql
    20261207000200_identity_and_rbac.sql
    20261207000300_enterprise_foundation.sql
    20261207000400_network_reports_and_evidence.sql
    20261207000500_threats_incidents_campaigns.sql
    20261207000600_intelligence.sql
    20261207000700_verification.sql
    20261207000800_disclosure.sql
    20261207000900_awareness_content_and_quizzes.sql
    20261207001000_awareness_ledger_and_rewards.sql
    20261207001100_lab_scenarios_and_runs.sql
    20261207001200_assurance_methodology.sql
    20261207001300_assessments_agents_and_packages.sql
    20261207001400_assessment_results_and_scores.sql
    20261207001500_certification_and_consent.sql
    20261207001600_audit_and_outbox.sql
    20261207001700_rls_and_storage_policies.sql
    20261207001800_indexes_and_performance.sql
  seed/
    development.sql
    test.sql
```

Use unique, monotonically ordered timestamps/names. Confirm the exact Supabase CLI migration workflow and commands against current official documentation when setting up the project.

### 16.2 Migration rules

- One migration should represent one coherent schema change.
- Never edit a migration already applied to a shared environment; create a forward migration.
- Review SQL before applying it.
- Test migrations from an empty local database.
- Test upgrade from the previous migration state.
- Use transactions where supported and appropriate.
- For large tables, plan online/concurrent index creation carefully; some operations cannot run inside a transaction.
- Keep seed data separate from schema migrations.
- Never place production secrets or real personal data in seed files.
- Record migration version and deployment evidence.
- Back up before production migrations.
- Prepare a rollback or forward-fix plan for every release.

### 16.3 Rollback strategy

Not every database change is safely reversible. Prefer forward fixes for destructive or data-transforming changes. Before a migration:
1. Identify affected tables and rows.
2. Estimate lock duration and table rewrite risk.
3. Back up and verify restore capability.
4. Test on a production-like copy.
5. Define rollback criteria.
6. If rollback would lose data, define a forward-repair migration and communication plan.

## 17. Seed data and environments

Maintain distinct local, test, staging and production environments.

Development/test seeds may include:
- Fictional users and organizations.
- Clearly marked synthetic threats and reports.
- Fictional articles and quiz questions.
- Synthetic scenarios and simulation events.
- Dummy assessment results and certificates marked `DEMO`.
- Test roles and permissions.

Never seed:
- Real victim data.
- Production credentials.
- Real company confidential data.
- Live malicious URLs or executable malware.
- Real assessment secrets or agent private keys.

Demo data must be visibly labelled in the UI and must never be confused with verified real-world intelligence.

## 18. Database testing and validation

### 18.1 Required test layers

1. **Migration tests:** clean install and upgrade path.
2. **Constraint tests:** invalid status, malformed digest, invalid score, duplicate IDs and FK violations rejected.
3. **RLS positive tests:** authorized user can access permitted records.
4. **RLS negative tests:** anonymous users, unrelated users and other-tenant members cannot access private records.
5. **Nested-resource tests:** evidence, comments, simulation events, reports and metrics inherit correct authorization.
6. **Storage tests:** private bucket access, upload constraints, signed URL expiry and cross-tenant denial.
7. **Concurrency tests:** threat number uniqueness, idempotent reward issuance, concurrent quiz submission and outbox delivery.
8. **Lifecycle tests:** report state transitions, appeal history, disclosure workflow, consent withdrawal and certification expiry/revocation.
9. **Audit tests:** sensitive actions produce expected audit records; ordinary app roles cannot update/delete audit rows.
10. **Recovery tests:** backup restore and migration recovery rehearsal.

### 18.2 Suggested tools

- Supabase local development stack for integration.
- PostgreSQL client/CLI for schema inspection.
- pgTAP or SQL-based test harness for database assertions.
- Pytest for FastAPI/database integration tests.
- Playwright for end-to-end user and tenant-isolation journeys.
- CI pipeline to run migrations and tests against disposable databases.

Tool selection is proposed. Confirm compatibility and current CLI behavior before scripting.

### 18.3 Minimum negative tests

- User A cannot read User B's private report.
- User A cannot fetch another user's evidence object.
- Organization A member cannot read Organization B incidents, simulation runs, assessment metrics or reports.
- Removed/suspended organization member loses access promptly.
- Public endpoint cannot read unapproved report or disclosure data.
- A company cannot edit its own verification decision or independently issue its certification.
- A non-consenting organization has no public score.
- An assessment without passing criteria cannot produce a valid certification.
- A browser cannot write authoritative simulation events.
- Duplicate quiz submissions cannot mint duplicate tokens.
- Replayed agent result envelopes are rejected.

## 19. Data protection, retention and recovery

### 19.1 Classification

Classify data before pilot:
- Public: approved threat summaries, published articles, public certification details with consent.
- Internal: operational metadata and moderation workflow.
- Confidential: enterprise incidents, assessment reports, private scores.
- Restricted: vulnerability details, evidence, personal/financial information, agent credentials and security-sensitive audit details.

### 19.2 Encryption and secrets

- Use platform-managed encryption at rest and TLS in transit.
- Consider application-level encryption for especially sensitive fields where justified.
- Keep encryption keys and signing keys in a managed secrets/key-management service, not in database rows or source control.
- Rotate credentials and certificates.
- Define key backup and revocation procedures.
- Avoid logging raw evidence, tokens, passwords, OTPs or sensitive payloads.

### 19.3 Retention

Set explicit retention schedules for reports, evidence, disclosures, assessment artifacts, simulation events, audit records and account data. Exact durations require legal, privacy and operational review; do not invent a universal duration.

Deletion should account for:
- Legal holds.
- Open investigations.
- Appeals.
- Certification disputes.
- Backups and replicas.
- Storage object cleanup.
- Audit obligations.

### 19.4 Backup and restore

- Enable an appropriate backup/PITR plan for the selected Supabase plan and environment.
- Confirm recovery point and recovery time objectives before pilot.
- Test restore into an isolated project.
- Verify database and Storage object recovery consistency.
- Document incident owner, runbook and evidence of restore test.
- Do not assume a database backup alone restores Storage objects.

## 20. Performance and scaling strategy

Start with a well-indexed PostgreSQL modular database. Do not introduce sharding, microservices, graph databases or table partitioning before evidence of need.

Potential later upgrades:
- Partition high-volume simulation events by time or run.
- Move analytical workloads to a read replica/warehouse.
- Add OpenSearch for advanced search if PostgreSQL search is insufficient.
- Add graph infrastructure only if threat relationship queries justify it.
- Archive cold evidence and events under approved retention rules.

Measure:
- Query latency by endpoint.
- RLS query plans.
- Index hit/write overhead.
- Connection pool saturation.
- Storage growth.
- Outbox lag.
- Background job retry rate.
- Event replay lag.

## 21. Reconciliation with existing V**SURAKSHA** documents

Before writing final migrations, reconcile this document against:
- Database Design V2.0.
- API Contract Document.
- OpenAPI 3.1 baseline.
- Security & Authorization Specification.
- Workflow and State-Machine Specification.
- System Architecture Document.
- Functional Requirements and MVP Scope.
- Screen and frontend specifications.

Resolve:
- Every API resource's physical table and owner.
- Every workflow state and legal transition.
- Every role/permission and RLS policy.
- Every tenant-owned resource and composite FK.
- Every polymorphic relationship.
- Every public/private data boundary.
- Every event and audit requirement.
- Every data retention and deletion rule.

Create a traceability matrix: requirement → API operation → table/constraint → RLS policy → test case.

## 22. Implementation sequence

1. Create a separate Supabase development project or local environment.
2. Initialize the Supabase project and migration directory.
3. Apply shared foundation and identity migrations.
4. Implement organization membership and permission model.
5. Implement Network reports and private evidence metadata.
6. Add threats, incidents, campaigns and relationship tables.
7. Add intelligence and verification workflows.
8. Add private disclosure.
9. Add awareness, quiz and token ledger.
10. Add Lab scenarios, runs and event persistence.
11. Add enterprise and assurance tables.
12. Add audit and outbox.
13. Implement RLS and Storage policies.
14. Add indexes and seed data.
15. Run migration, constraint, RLS, Storage and concurrency tests.
16. Reconcile API contracts and generate updated OpenAPI schemas.
17. Review with an independent security reviewer before pilot data is accepted.

Do not build the entire database in one enormous SQL file. Keep migrations small, reviewable and reproducible.

## 23. Definition of done

Document 13 is ready to move from specification to implementation only when:
- [ ] All tables and columns are reconciled with the domain/API/workflow models.
- [ ] Every FK and deletion behavior is explicit.
- [ ] Tenant-owned rows have tenant-safe relational constraints.
- [ ] No unsafe polymorphic FK remains.
- [ ] Threat display IDs are concurrency-safe.
- [ ] All sensitive tables have a documented access matrix.
- [ ] RLS is enabled and policies are tested.
- [ ] Supabase Storage policies are tested independently.
- [ ] Migration clean install and upgrade both pass.
- [ ] Negative cross-user and cross-tenant tests pass.
- [ ] Token and outbox idempotency tests pass.
- [ ] Backup/restore procedure is rehearsed.
- [ ] Security review findings are triaged and resolved or formally accepted.
- [ ] Migration evidence and schema version are recorded.

## 24. What You Must Do

### Phase A — Prepare the database workspace

1. Create a dedicated V**SURAKSHA** development Supabase project or local Supabase environment.
2. Install and verify Git, Supabase CLI and PostgreSQL client tools.
3. Create a private GitHub repository.
4. Add the `supabase/migrations/` and `supabase/seed/` structure shown above.
5. Keep `.env` files and service-role credentials out of Git. Commit only `.env.example` with placeholder names.

**Expected output:** A clean database workspace with version control and no production secrets.

### Phase B — Build the schema register

Create a spreadsheet or Markdown register with one row per table:
- Schema and table name.
- Business purpose.
- Data classification.
- Primary key.
- Foreign keys.
- Tenant ownership.
- Public/private visibility.
- RLS policy owner.
- Retention rule.
- API endpoints using the table.
- Test cases.

**Expected output:** A complete table inventory that can be reviewed before DDL is written.

### Phase C — Reconcile the design

1. Compare Database Design V2.0 against this document.
2. Compare API endpoints and workflow states against proposed columns and constraints.
3. Identify missing fields and tables.
4. Replace generic polymorphic references with explicit relationship tables.
5. Confirm all enterprise resources carry tenant context.
6. Confirm private disclosure and assessment data cannot appear in public queries.
7. Record unresolved decisions rather than silently guessing.

**Expected output:** A reviewed physical schema checklist and a list of accepted open questions.

### Phase D — Implement migrations incrementally

1. Write migrations 001–003 first: shared foundation, identity/RBAC and organizations.
2. Run them against an empty disposable database.
3. Inspect the resulting schema.
4. Add SQL tests for roles, membership and tenant constraints.
5. Continue with Network tables only after the foundation passes.
6. Keep each migration small and reviewable.
7. Never mark a migration validated until it has actually executed successfully.

**Expected output:** A reproducible migration history with evidence of successful execution.

### Phase E — Prove the security boundaries

Create at least two test users and two organizations. Verify that:
- Each user sees only their permitted data.
- An organization cannot read another organization's records.
- Removed members lose access.
- Private evidence cannot be downloaded by an unrelated user.
- Disclosure details remain restricted.
- Public pages show only approved sanitized content.
- Service-role backend operations enforce tenant authorization explicitly.

**Expected output:** Automated positive and negative RLS/Storage tests.

### Phase F — Establish operational readiness

1. Configure backup/PITR appropriate to the selected environment.
2. Rehearse a restore.
3. Define retention and deletion rules with appropriate review.
4. Add migration checks to CI.
5. Add audit and outbox monitoring.
6. Document a database incident and recovery runbook.

**Expected output:** A controlled database foundation suitable for a limited pilot after security review.

### Your immediate first task

Do not start by creating every table. Start with the schema register and the first three migrations: shared foundation, identity/RBAC and organization membership. Validate those with cross-user and cross-tenant tests before proceeding.

## 25. Open decisions to resolve before production

- Exact organization verification evidence and retention.
- Final permission catalogue and organization role model.
- Final public report sanitization rules.
- Evidence file size/type limits and malware scanning provider.
- Data retention schedules and legal holds.
- Encryption approach for restricted evidence/indicators.
- Assessment agent certificate authority, issuance, rotation and revocation.
- Certification reviewer quorum and conflict-of-interest rules.
- Score methodology versioning and calibration.
- Whether simulation event volume warrants partitioning or external event storage.
- Supabase plan-specific backup/PITR and Storage recovery capabilities.
- Production migration approval and rollback ownership.

## 26. Status and limitations

**Status: Draft physical database specification v1.0.**

This document has not been executed against PostgreSQL or Supabase. No complete DDL migration set has been generated or parser-validated. No RLS policies, Storage policies, migrations, backup restores, performance tests or security tests have been run. The SQL snippets are representative patterns and require integration into a complete, reviewed migration set.

Do not use this draft as evidence that the V**SURAKSHA** database is implemented, secure or production-ready.

---

**Next:** Document 14 — API Implementation Specification, translating the API baseline into complete FastAPI request/response contracts, authorization rules, validation, error handling, idempotency and testable endpoint behavior.
