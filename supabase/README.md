# V**SURAKSHA** — Database Workspace

Supabase-managed PostgreSQL. Source of truth for all schema changes is the ordered
migration set in `supabase/migrations/` (DOC-13 §16). Never edit an applied migration;
always add a new one.

## Migration inventory (18 migrations)

| # | File | Contents |
|---|---|---|
| 001 | `20261207132718_001_identity_foundation.sql` | `shared` (taxonomy v1, `touch_updated_at`) + `identity` (profiles, roles, permissions, role_permissions, user_roles) + role/permission seeds |
| 002 | `20261207132731_002_organization_rbac.sql` | `enterprise` (organizations, internal_incidents, organization_members, organization_invites, enterprise_settings) |
| 003 | `20261207132740_003_tenant_security.sql` | SECURITY DEFINER helpers (`has_global_role`, `is_active_org_member`, `has_org_role`) + RLS for identity/enterprise |
| 004 | `…004_reports_evidence.sql` | `network.reports` (canonical two-axis lifecycle, taxonomy CHECK), report_evidence, comments |
| 005 | `…005_threats_incidents_campaigns.sql` | threats (VS-000001 via owned sequence), incidents, campaigns + 4 typed link tables |
| 006 | `…006_intelligence.sql` | sources, analysis_jobs/results, indicators, indicator_observations, threat_relationships |
| 007 | `…007_verification.sql` | review_cases, append-only review_decisions, appeals, trusted_sources, authority_referrals |
| 008 | `…008_disclosure.sql` | full private disclosure workflow (9 tables), most-restrictive access |
| 009 | `…009_awareness_content_quizzes.sql` | articles, quizzes, questions, options (answer key service-only), attempts, attempt_answers (composite FK) |
| 010 | `…010_awareness_rewards.sql` | append-only token_ledger (idempotency unique), badges, leaderboard periods (overlap exclusion), rewards |
| 011 | `…011_lab.sql` | scenarios, simulation_runs, nodes/edges/events (unique `(run_id, sequence_number)`), commands, snapshots, results, metrics |
| 012 | `…012_assurance_methodology.sql` | assessment_profiles, versioned methodology_versions, criteria + V-SEC profile seed |
| 013 | `…013_assessments_agents.sql` | assessments, scopes, agents (no raw keys), signed scenario_packages, assessment_runs (nonce unique) |
| 014 | `…014_results_scoring.sql` | result_envelopes (digest/sequence binding), metrics, score_snapshots (0–10), confidential reports, reviews |
| 015 | `…015_certification_consent.sql` | certification_decisions, publication_consents, certifications, certification_events |
| 016 | `…016_audit_outbox.sql` | audit_events + transactional_outbox (service-role only, append-only) |
| 017 | `…017_rls_domain_and_storage.sql` | RLS for all domain tables + Storage buckets/policies |
| 018 | `…018_indexes_performance.sql` | indexes for documented access paths and RLS predicates |

## Commands (Supabase CLI 3.6, installed via scoop)

```powershell
$supa = "$env:USERPROFILE\scoop\shims\supabase.exe"

# Apply pending migrations to the linked hosted dev project (vsuraksha-dev):
& $supa db push

# Inspect applied migrations on the hosted project:
& $supa migration list

# Create a new migration (never edit applied ones):
& $supa migration new <short_name>
```

The project is already linked (`.temp/linked-project.json` → `vsuraksha-dev`,
ref `xzpoxqdtcqojmosnrotp`). Login state lives in the CLI (`supabase login`).

## Local test execution (no Supabase account needed)

`backend/tests/db/` runs the same migrations against a self-healing local
PostgreSQL 18 cluster (data dir `~\.vsuraksha-pg\pgdata`, port 54329, trust auth)
with a Supabase emulation (`auth.uid()`, API roles, storage schema):

```powershell
cd backend
python -m pytest tests/db -q
```

The harness never relies on administrator/service-role access to validate RLS:
every test runs as an emulated `anon` / `authenticated` / `service_role` actor
with per-transaction JWT claims, mirroring PostgREST.

## Security posture

- RLS enabled on every sensitive table; audit/outbox have **no** client policies
  (deny by default) and no client grants.
- `question_options.is_correct` has no client grant — the answer key never leaves
  the server.
- `token_ledger` is append-only with unique `idempotency_key`; clients read, the
  service writes.
- Report owners cannot raise their own `visibility` (publication is a separate
  reviewer-only decision; enforced in the UPDATE policy's WITH CHECK).
- Enterprise runs must be tenant-owned (CHECK) and events are server-authored
  (no client INSERT grant).
- Storage buckets are private; evidence access is owner-or-reviewer by policy;
  assessment artifacts have no client policy at all.
