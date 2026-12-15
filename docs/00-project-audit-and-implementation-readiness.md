# V SURAKSHA — Project Audit and Implementation Readiness

**Date:** 2026-12-14  
**Stage:** Audit and reconciliation only. No feature code and no database mutation were performed for this report.  
**Authority:** `docs/decision-register.md` (D-001…D-010) and `docs/canonical-register.md` win when earlier documents disagree. This file records repository facts, gaps and the implementation order. It does not replace Documents 01–20.

## 1. Repository findings

### 1.1 Where the project actually is

The Cursor workspace `C:\Users\ranap\vit` is empty. Git at that path resolves to `C:\Users\ranap`, a repository with no commits whose untracked set is the user profile. Do not commit from that directory.

The engineering repository is:

`C:\Users\ranap\OneDrive\Documents\Desktop\V-SURAKSHA`

| Item | Observed state |
|---|---|
| Branch | `main`, tracking `origin/main`, **ahead by 3 commits** (not pushed) |
| Remote | `https://github.com/ranaprathap-codes/VSURAKSHA` |
| Latest local commit | `736d070` — `feat(slice-2): complete database implementation - 18 migrations, RLS, tests` |
| `origin/main` | `69a8d3b` — `Initial commit` |
| Working tree | Modified backend core files plus a large **untracked** API slice and migration 019 |

Unpushed local history: `80a5922` Initial commit, `2ed2f29` merge of `origin/main`, `736d070` slice-2 database.

A second tree, `C:\Users\ranap\VSURAKSHA` (`github.com/kondahasini/VSURAKSHA`, Express, Mongoose, Vite), is an older prototype. It is not this stack. Do not merge it into this repository.

### 1.2 Layout that exists

D-010 is the layout authority and matches the real tree:

```text
apps/web/              Next.js 15, React 19, JavaScript/JSX, Tailwind 4, Vitest
backend/               FastAPI modular monolith (Python >= 3.12)
supabase/migrations/   18 committed SQL migrations + 1 untracked
supabase/config.jsonc  local CLI config; project_id "V-SURAKSHA" is the local name
supabase/seed.sql
infra/compose.yaml     Postgres 16 for optional container rehearsal
docs/                  Documents 01–20 + decision and canonical registers
.github/workflows/ci.yml
```

Empty directories `frontend/`, `assessment-agent/`, `database/` and `tests/` contain no files. They are leftovers from earlier layout language. The live paths are `apps/web`, `backend`, `supabase/` and `backend/tests`.

### 1.3 What is implemented

**Committed on local `main` (slice 2, not on `origin`):**

- Ordered SQL migrations 001–018 covering identity, enterprise tenancy, network, intelligence, verification, disclosure, awareness, lab, assurance, audit/outbox, RLS, Storage buckets and indexes.
- Database tests under `backend/tests/db/` against a local PostgreSQL 18 cluster (`~\.vsuraksha-pg`, port 54329) with a Supabase role emulation. This audit did not re-run them.
- Frontend skeleton: root layout, placeholder home page, one component test, no-TypeScript CI guard.
- API skeleton that, **in the committed revision**, exposes `/healthz` and `/readyz` only.

**Uncommitted working tree (slice 3, preserve it; it is not approved or deployed):**

- JWT verification (`backend/app/core/security.py`), permission checks, psycopg2 pool, in-process rate limit, audit and outbox writers, storage upload-intent helper.
- Routes: `GET/PATCH /api/v1/me`; report create/list/get/patch; evidence intent and complete; comments; reviewer queue, case, verify, decision and publication; public threat list and detail; awareness articles, quizzes, attempts, submit and token balance.
- API tests: `backend/tests/api/test_reports_api.py`, `test_awareness_api.py`.
- Migration `supabase/migrations/20261214000001_019_idempotency_keys.sql` (`audit.idempotency_keys`, service-role only).

`README.md` still contains Git conflict markers (`<<<<<<< HEAD` … `>>>>>>> 80a5922`) and says no product features exist. That sentence is false for the database and for the uncommitted API. The home page repeats the stale planning banner. Nav links to `/threat-intelligence`, `/awareness` and `/about` have no pages.

`backend/pyproject.toml` lists packages `app` and `app.core` only. `app.api` and `app.services` are not included. Pytest can still import them from the `backend/` directory on `sys.path`. A wheel install would omit them.

### 1.4 Tooling and CI

| Layer | Version observed |
|---|---|
| Frontend | `next` ^15.1, `react` ^19, Tailwind ^4, Vitest ^2, ESLint 9, Node 22 in CI |
| Backend | FastAPI >=0.115, Uvicorn, Pydantic v2, PyJWT and psycopg2 only in the uncommitted diff, Ruff, Pytest, Python 3.12 in CI |
| Supabase CLI | 3.6.0 (`scoop`) |
| Hosted Postgres (CLI temp metadata) | 17.12 |
| `infra/compose.yaml` | `postgres:16-alpine` on `127.0.0.1:5432` |
| DB test harness (documented) | PostgreSQL 18 |

CI (`.github/workflows/ci.yml`) runs frontend lint, Vitest, production build and a no-TypeScript check, then backend Ruff and Pytest. It does not start Postgres, so `backend/tests/db` is not part of CI. There is no Playwright job, no deploy workflow, no OpenAPI file in the repo, and no Sentry or OpenTelemetry code.

Lockfile present: `apps/web/package-lock.json`. Backend has no lockfile. Environment template: `.env.example` (placeholders only). `docs/supa.txt` is gitignored and holds a short opaque string; review it privately and delete it if it is a secret fragment. It is not quoted here.

## 2. Documentation coverage

Documents were read from `docs/` (headings plus the sections that define modules, schema, auth, workflows and pilot scope). Downloads copies of Documents 08–11 and 16–20 were not used; the repository copies are the set under review.

**Database Design V1.0:** no separate file. `docs/database-design-v2.md` is VS-DB-001 version 2.0 and is the logical design. Document 13 is the physical schema.

**Document 13:** present at `docs/VSURAKSHA_Document_13_Database_Physical_Schema_and_SQL_Migration_Specification_v1.0.md`. The “Doc 13 numbering gap” note in Document 20 is stale. Canonical register I-14 already records that.

| Path | Version | Reviewed | Engineering responsibility | Depends on | Gaps |
|---|---|---|---|---|---|
| `docs/product-requirements.md` | VS-PRD-001 v1.0 | Yes | Product intent, eight modules, audiences | — | Contributor/researcher language predates D-003 |
| `docs/system-architecture.md` | VS-ARCH-001 v1.0 | Yes | Modular monolith, trust boundaries, ADR-001…013 | PRD | Diagram is logical, not a deployed system |
| `docs/api-contract.md` | API contract v1 | Yes | Endpoint catalogue and error model | PRD, workflows | §9.2 public report listing superseded (canonical §7) |
| `docs/database-design-v2.md` | VS-DB-001 v2.0 | Yes | Logical entities and ownership | PRD, architecture | Membership role names superseded by Doc 13 §5.2 |
| `docs/security-authorization.md` | VS-SEC-005 | Yes | Trust zones, JWT, RLS, storage, AI, tenant rules | Architecture | §6.2 still gates report submit on Contributor; D-003 corrects it |
| `docs/workflows-state-machines.md` | VS-WF-006 v1.0 | Yes | Transitions, actors, audit | Security, DB | §5.2 single-axis report diagram superseded by canonical §1 |
| `docs/Functional_Requirements.md` | Doc 07 | Yes | Module requirements and release slices | PRD | Release 1 includes basic AI; D-004 narrows the pilot classifier |
| `docs/tech.md` | Doc 08 v1.1 | Yes | Stack and environment | ADRs | Folder sketch predates D-010; Redis deferred |
| `docs/implementation.md` | Doc 09 v1.0 | Yes | Milestone plan | All prior | Plan, not a status log. Sprint calendar superseded by D-006 |
| `docs/uidesign.md` | Doc 10 v1.0 | Yes | Visual system, map, graph, canvas | PRD | Not implemented |
| `docs/screen.md` | Doc 11 | Yes | Screen inventory and interactions | Doc 10, API | Anonymous reporting excluded by D-008 |
| `docs/VSURAKSHA_Document_12_…` | Doc 12 v1.0 | Yes | Frontend architecture, FE-00…FE-09 | Doc 10, D-010 | Only FE-00 skeleton exists |
| `docs/VSURAKSHA_Document_13_…` | Doc 13 v1.0 | Yes | Physical schema, RLS, migrations | DB v2, canonical | Provenance “claim” entity is conceptual (see Doc 16) |
| `docs/VSURAKSHA_Document_14_…` | Doc 14 v1.0 | Yes | API implementation, auth, idempotency, OpenAPI | Doc 13, security | Committed OpenAPI artifact still open (I-17) |
| `docs/VSURAKSHA_Document_15_…` | Doc 15 v1.0 | Yes | AI pipeline, taxonomy, evaluation gates | Canonical §3, D-004 | No model code, dataset or worker |
| `docs/VSURAKSHA_Document_16_…` | Doc 16 v1.0 | Yes | Reports, observations, claims, threats, incidents, indicators, campaigns, provenance | Doc 13 | No `claims` or source-item table in SQL |
| `docs/VSURAKSHA_Document_17_…` | Doc 17 v1.0 | Yes | Simulation domain, events, WebSocket | Doc 13 lab schema | Schema only; no engine |
| `docs/VSURAKSHA_Document_18_…` | Doc 18 v1.0 | Yes | Company-hosted agent, mTLS, signed packages | ADR-010, D-009 | `assessment-agent/` is empty |
| `docs/VSURAKSHA_Document_19_…` | Doc 19 v1.0 | Yes | Test pyramid and release gates | All | Gates 2–5 not met |
| `docs/VSURAKSHA_Document_20_…` | Doc 20 v1.0 | Yes | Environments, CI/CD, pilot ops | Doc 19 | No staging, deploy, backup drill or monitoring |
| `docs/decision-register.md` | D-001…D-010, 2026-12-07 | Yes | Conflict authority | Docs 13/14/16, PRD | Unchanged by this audit |
| `docs/canonical-register.md` | 2026-12-07 | Yes | Report axes, taxonomy, roles, buckets, report columns | Decision register | Unchanged mechanics |
| OpenAPI 3.1 file | — | Absent | I-17 | Doc 14 §15 | FastAPI can serve `/api/openapi.json` at runtime once the uncommitted app runs; no committed artifact |
| ADR set | ADR-001…013 inside architecture § | Yes | Stack decisions | — | No separate `docs/adr/` directory |

## 3. Product understanding

V SURAKSHA is a controlled-pilot ecosystem: people report threats, AI assists, humans verify and publish, the public learns, and organizations privately test and seek certification. The backend is authoritative. The frontend never enforces security.

These are separate records. A link table may connect them. None of them is a substitute for another.

| Record | Meaning |
|---|---|
| Report | A user’s submission of an observation or allegation |
| Evidence item | A private file plus metadata and a content hash; it does not prove the report |
| Observation | A source-backed statement extracted from material |
| Claim | A specific assertion that still needs evidence and review |
| Indicator | An observable value (for example a phone number or URL) associated with possible malicious activity |
| Threat | A reusable malicious pattern, with its own verification and publication status |
| Incident | A bounded case. Public incidents and enterprise `internal_incidents` are different tables |
| Campaign | A reviewed grouping of related incidents over time. It is not an attribution of a threat actor |
| Relationship | A typed, provenance-bearing link with its own lifecycle |
| Assessment finding | A scoped result from an authorized defensive test. It is not a public accusation |

### 3.1 Suraksha Network

Public discovery of **published threat projections**, plus authenticated report submission. Email-verified active users may submit (D-003). Reports use taxonomy v1 (`upi_payment_fraud` through `other`). Two axes: `submission_status` (verification) and `visibility` (`private`, `reviewer_only`, `public_sanitized`). Public pages read sanitized threats, not raw report rows. Evidence bytes live in the private `private-evidence` bucket; PostgreSQL stores path, type, size, SHA-256 and scan status. Anonymous reporting is out of the MVP (D-008).

### 3.2 Suraksha Intelligence

Normalizes submissions, classifies them, suggests duplicates and relationships, and keeps model version and provenance. Pilot posture (D-004) is rules plus TF-IDF classification and lexical duplicate detection. No external LLM may process private evidence until redaction, a data-processing agreement and prompt-injection tests exist. AI output never verifies, publishes or certifies. Analysis jobs and results are separate from the source report.

### 3.3 Suraksha Awareness

Published articles, server-graded quizzes (standard set: five questions, four correct to pass), explanations after submit, an append-only token ledger with idempotency, badges, weekly leaderboards and later reward fulfillment. Awareness tokens, research reputation and certification are three different scores and must stay separate.

### 3.4 Suraksha Verification

Human review queue, evidence inspection, decisions with actor and reason, append-only decision history, and a **separate** publication decision before `visibility` becomes `public_sanitized`. Appeals and private vulnerability disclosure (its own schema and the `private-disclosure-evidence` bucket) stay off the public feed. Authority referrals are a later, controlled record.

### 3.5 Suraksha Lab

Two products share an event model and must not be mixed:

- **Public educational simulations** use fictional scenarios, grade learner choices, and never move money or run real attacks.
- **Enterprise defensive simulations** run only inside an authorized tenant, use synthetic data, and keep metrics private.

Runs, nodes, edges and ordered events are persisted. Live delivery is a FastAPI WebSocket with sequence numbers so clients can detect gaps and replay. The server authors events. The canvas is a view.

### 3.6 Suraksha Enterprise

Organizations have a lifecycle (`pending` through `closed`) and membership roles `owner`, `admin`, `analyst`, `viewer`, `assessment_contact`. Every tenant request checks membership. Internal incidents are tenant-owned. A member cannot read another organization’s private rows by changing an id. Organization admins are not platform admins.

### 3.7 Suraksha Assurance

Scoped assessments against a versioned methodology and criteria. The company-hosted agent is installed by the customer, runs least-privilege, and connects **outbound**. Target transport is mutual TLS (ADR-010). Offline signed packages are the fallback. D-009 only changes pilot **order**: build the offline signed-package path first, then mTLS. Results are integrity-protected envelopes. The provisional V-SEC weights (25/20/15/15/15/10, scale 0–10) describe performance inside the approved scope. They need expert calibration before anyone treats them as certification criteria. A score stays private. Public display requires an explicit, scoped, revocable consent record. Certification is a human decision after mandatory criteria; finishing an assessment does not issue a badge. Invalid or replayed results are rejected.

### 3.8 Administration

Platform admins assign roles inside their scope, moderators use review queues, assessment reviewers see assigned assessments, and sensitive actions hit `audit.audit_events`. Sponsors cannot influence verification or certification. The transactional outbox is how later workers learn about committed transitions.

### 3.9 Public users and enterprise users

Public users discover published threats, submit reports, learn, and take educational simulations. Enterprise users act inside one organization: members, internal incidents, private simulations, confidential assessment reports, and consent. The same human may hold both a global role and an organization membership. Those grants are stored separately and checked separately.

### 3.10 Authentication and permissions

Supabase Auth issues the JWT. FastAPI verifies signature, issuer, audience and expiry, then loads roles from PostgreSQL. Token role claims are not authorization. Global roles in the canonical register: `registered_user`, `moderator`, `security_analyst`, `platform_admin`, `assessment_reviewer`, `independent_expert`. `contributor` and `security_researcher` are later reputation tiers, not submission gates. RLS is enabled on domain tables. Audit and outbox have no client policies.

## 4. Confirmed decisions (unchanged)

| Decision | Status in this repo |
|---|---|
| Next.js, React, JavaScript, JSX. No TypeScript | Enforced by CI and `apps/web/scripts/check-no-typescript.mjs` |
| Python FastAPI | `backend/` |
| PostgreSQL through Supabase | Migrations 001–018 applied on `vsuraksha-dev` |
| Supabase Auth and Supabase Storage | Specified and represented in SQL; live Auth users were not inspected |
| Modular monolith | One FastAPI app |
| Public users and enterprise organizations; controlled pilot; solo developer | PRD and D-006 |
| Premium light theme, cinematic hero, public/enterprise navigation, India map, restrained glass and neumorphism, selective 3D | Specified in Docs 10–12. Not built |
| Threat graph, live simulation canvas, discovery cards to approved research reports | Specified. Not built |
| Responsive desktop, tablet, mobile | Specified. Not built |
| Agent: company-hosted, outbound mTLS primary, offline signed-package fallback | ADR-010 and Doc 18. D-009 sequences offline first for the pilot |
| Certification needs defined criteria and a human approval | Schema and requirements exist. No reviewer workflow code |
| Public scores need explicit organizational consent | `assurance.publication_consents`. No API |

No stack substitution is required. The contradictions below are document drift and sequencing, not a reason to change the stack.

## 5. Supabase status

| Check | Result |
|---|---|
| CLI | 3.6.0, available |
| Config | `supabase/config.jsonc`. Local `project_id` is `V-SURAKSHA`. Data API schemas listed are `public` and `graphql_public`, so domain schemas are not auto-exposed through PostgREST. That matches “FastAPI is the API” |
| Link | `supabase/.temp/linked-project.json` (gitignored) names **`vsuraksha-dev`**. The ref is the one already written in `supabase/README.md` |
| Local stack | Not running (`127.0.0.1:54322` refused). `supabase migration list` without `--remote` therefore fails |
| Remote history | `supabase migration list --remote` succeeded. Migrations `20261207132718` through `20261210001500` (001–018) match local and remote |
| Migration 019 | Local file only. Remote column empty. **Not applied.** This audit did not push, repair, or reset |
| Buckets in migration 017 | `private-evidence`, `private-disclosure-evidence`, `private-assessment-artifacts`, `private-report-exports`, all private. Assessment artifacts and exports have no client policies; the backend is expected to use signed URLs |
| CLI environment label | The CLI printed `environment: production` for this linked project. The project **name** is `vsuraksha-dev`. Treat the label as a dashboard setting to confirm before any future write. This audit issued no SQL and no `db push` |

Not verified: row counts, Auth user list, Storage object contents, dashboard backups, or that every policy inside migration 017 matches the live catalog byte for byte. Migration history shows 017 was applied. A schema diff was not run, because a shadow database needs the local stack.

## 6. Contradictions and missing specifications

Already resolved, and left resolved: report state machine (canonical §1), taxonomy (canonical §3), submission permission (D-003), membership role names (canonical §4.2), bucket names (canonical §5), public `GET /reports` (superseded; public content is threats), evidence upload (intent → upload → complete), human-readable report ids deferred, Doc 20’s “missing Doc 13” note.

Still open in the decision register, and still open after this audit: I-06 India map API and privacy thresholds, I-07 community hub, I-09 notifications, I-10 research reputation, I-11 pgvector versus application similarity, I-15 enterprise incident evidence bucket, I-16 public incident visibility, I-17 committed OpenAPI artifact, I-18 weekly top-100 reward policy.

Additional facts:

| Topic | Why it matters |
|---|---|
| README conflict markers committed on local `main` | The front door of the repo contradicts itself and understates slice 2 |
| Slice 3 awareness routes vs D-002 | D-002 holds awareness until Milestone 1 exits its gate. The uncommitted code already serves quizzes and tokens |
| Doc 16 claims / source items vs SQL | Intelligence tables cover sources, jobs, results, indicators, indicator observations and threat relationships. There is no claims table and no separate observation entity beyond indicator observations |
| `network.comments.report_id` | Comments attach to reports. Public corroboration is specified against published intelligence. A threat-level comment target is unspecified |
| Postgres 16 (compose) / 17 (hosted) / 18 (test harness) | Migration behaviour can diverge, especially around RLS and features used in tests |
| Security §6.1 still lists Visitor, Contributor, Fintech analyst, Sponsor | Canonical roles are the ones to implement. The matrix is historical |
| Doc 09 calendar sprints vs D-006 | Vertical slices with gates, irregular availability |
| In-process rate limit | Correct for one API process. A second instance will not share counters |
| No malware-scanning worker | `scan_status` defaults to `pending`. Nothing moves it to `clean` |

No new product decision is required before reviewing the existing report/moderation slice. Map thresholds, notifications, pgvector, public incident visibility and reward policy stay deferred.

## 7. Feasibility

The repository is the right place to continue. The approved stack can carry the product: Next.js for the experience, FastAPI for rules, Supabase Postgres for tenant isolation, Supabase Auth for identity, Supabase Storage for evidence. A solo developer can ship a controlled pilot if scope stays on vertical slices.

| Can be built in this repo | Needs external setup | Needs independent review | Needs human governance | Defer past the first pilot slice |
|---|---|---|---|---|
| Report API, evidence metadata, moderation, public threat read models, audit | Supabase Auth project settings, JWT/JWKS env, private buckets already created by migration 017 | Storage path authorization and RLS before real user evidence | Moderator roster and publication policy | India map, 3D scenes, community hub |
| Awareness content API (already drafted) | Article editorial process | Quiz answer-key exposure (column is service-only in SQL; keep it that way) | Which articles are approved | Leaderboard prizes (I-18) |
| Rules/TF-IDF worker writing `intelligence.analysis_*` | Labelled evaluation set | Prompt-injection and redaction **before any LLM on private evidence** | Reviewers accept or reject suggestions | Campaign attribution, forecasting |
| Simulation schema is ready for a static public scenario | WebSocket hosting and sticky sessions later | Scenario content stays fictional | — | Enterprise live attack-style orchestration |
| Assurance tables | Customer agent host, certificate authority, signing keys | **Cryptographic protocol, mTLS, package signatures, result envelopes.** Compiling later code will not make this secure | Methodology calibration, certification board, consent text | Public V-SEC badges |
| CI lint and unit tests | Staging host, secrets manager, backups, error reporting (Doc 20) | Penetration test before pilot data (Doc 19 Gate 3) | Go/no-go | Multi-region, Redis, microservices |

Implementation capability and security assurance are different. The assessment agent and the certification system are specified. They are not built, not independently reviewed, and not safe to point at a customer environment.

## 8. Prioritized risks

| Pri | Issue | Files | Why it matters | Resolution | Approval |
|---|---|---|---|---|---|
| P0 | Wrong folder / home-directory Git | `C:\Users\ranap\vit`, `C:\Users\ranap\.git` | A commit from the open workspace can sweep the user profile | Open the Desktop `V-SURAKSHA` repo. Leave the profile repo untouched until the owner removes it deliberately | Owner must confirm before deleting that `.git` |
| P0 | README conflict and false status | `README.md`, `apps/web/src/app/page.jsx`, `layout.jsx` | Contributors will trust the wrong status | Resolve markers. State slice 2 committed locally, slice 3 uncommitted, nothing pilot-approved | No |
| P0 | Slice 3 and migration 019 are uncommitted; 019 is not on the remote | `backend/app/api/**`, `backend/app/core/{database,permissions,rate_limit,security}.py`, `backend/app/services/**`, `backend/tests/api/**`, migration 019 | The only API implementation can be lost; applying 019 is a hosted schema change | Review, test, commit the code. Apply 019 only after that review, in a later change | Apply 019 only when ready to migrate the hosted dev project |
| P0 | Package list omits new modules | `backend/pyproject.toml` | Installed API would miss routes | Add `app.api`, `app.services` (or `find` packages) before relying on an install | No |
| P0 | Milestone 1 is not done | Frontend routes, AI worker, Doc 19 gates | D-002 blocks map, enterprise and assurance | Finish Network + Verification vertical slice and its tests before new modules | Product owner if awareness stays in this slice |
| P1 | Awareness implemented before the D-002 gate | `backend/app/api/v1/routes/awareness.py` | Scope leak relative to the approved gate | Keep the code, and either park the router until M1 exits or record an explicit D-002 amendment | Product owner |
| P1 | OpenAPI artifact missing (I-17) | No `openapi.json` in repo | Contract drift versus Doc 14 | Export the generated schema and diff it against Doc 14 §8 when the slice lands | No |
| P1 | DB tests absent from CI; Postgres major versions differ | `ci.yml`, `infra/compose.yaml`, test harness, hosted PG 17 | A migration can pass locally and fail on Supabase | Align the rehearsal image to 17 and run `tests/db` in CI with a service container | No |
| P1 | Evidence `scan_status` has no scanner | migration 004, storage service | Pending files could be treated as available | Define who may download `pending` objects. Do not mark clean without a scanner decision | Security reviewer before real uploads |
| P1 | Doc 16 claim/observation model is not fully physical | Doc 16 §3–7, migrations 005–006 | Correlation can collapse claims into free text | Add tables only in the intelligence slice, with a migration, after the report slice | No, until that slice |
| P1 | Public comments target reports, while the public object is a threat | `network.comments`, NET-009 | Corroboration may leak private report ids | Specify the public comment parent before building community UI | Product owner at community slice (I-07) |
| P1 | Rate limit is process-local | `backend/app/core/rate_limit.py` | Ineffective once two workers run | Accept for a single pilot process; document the limit | No |
| P1 | No deploy, backup restore drill, or monitoring | Doc 20, CI | Pilot cannot be operated | After the vertical slice, add staging and a restore exercise | Operator |
| P2 | Empty legacy directories | `frontend/`, `database/`, `assessment-agent/`, `tests/` | Confuse the layout | Remove when touching repo hygiene, after confirming they are untracked empties | No |
| P2 | I-06, I-09, I-11, I-15, I-16, I-18 | Decision register | Real, and not on the critical path | Leave deferred | When each slice starts |
| P2 | Stale security matrix and Doc 20 numbering note | `security-authorization.md`, Doc 20 | Readers may reintroduce the Contributor gate | Edit on the next authorized doc pass. Canonical register already wins | No |

Cryptographic review is required before any customer runs the agent or before a certificate is shown to the public. Human certification governance is required before any badge. Neither is a blocker for the report slice.

## 9. Implementation blueprint

### 9.1 Current architecture

Next.js placeholder and a FastAPI process. Committed behaviour is health checks plus a full SQL schema with RLS. Uncommitted behaviour adds JWT-backed Network, Verification, public Threat read, and Awareness routes. Workers, WebSockets, the map, the agent and certification services do not exist. Domain tables are reached through FastAPI, not through the Data API schema list.

### 9.2 Target architecture

Keep the modular monolith in `backend/app`: `api` (HTTP), `core` (config, security, db), `services` (audit, storage, later intelligence and simulation). Modules may call shared audit and identity. They must not write each other’s tables except through an explicit service. Background work consumes `audit.transactional_outbox`. The assessment agent is a separate company-hosted program, not a function inside the web app. Live simulation is a WebSocket endpoint on the same API until load says otherwise.

### 9.3 Module dependency map

```text
identity + enterprise membership
    -> network reports and evidence
        -> verification decisions and publication
            -> network.threats public projection
                -> intelligence jobs (reads reports, writes analysis_*)
                -> awareness articles (may cite published threats)
                -> lab public scenarios (fictional, generalized)
enterprise membership
    -> internal incidents
    -> lab enterprise runs
    -> assurance assessments -> agent packages -> result envelopes
        -> human review -> certification decision -> publication consent
audit/outbox is written by every transition and read by workers
```

### 9.4 Database and migration strategy

Migrations 001–018 are the hosted baseline. Do not edit them. Migration 019 is the next file and is the right shape (new table, RLS on, service-role grants, no client policy). Leave it unapplied until the API that uses it has been reviewed. Future schema changes are new timestamped files only. Rehearse on PostgreSQL 17 to match `vsuraksha-dev`. Do not `db reset` the linked project.

### 9.5 Backend sequence

1. Land packaging, README truth, and the existing report/evidence/moderation/threat routes. Export OpenAPI.
2. Prove JWT, RLS and storage authorization with the API tests plus `tests/db`.
3. Outbox worker for `submitted → ai_analyzed` using the D-004 baseline only.
4. Awareness routes after an explicit gate decision.
5. Enterprise membership APIs, then lab public engine, then assurance protocol (design review before code that handles keys).

### 9.6 Frontend sequence

FE-00 is done. Next, after the API slice is trustworthy: design tokens and primitives (FE-01), layouts with real public and account navigation (FE-02), Supabase session and the API client (FE-03), report and public threat screens (FE-04). Map, threat graph and simulation canvas (FE-07) wait on I-06 and the event contract. Enterprise and assurance screens (FE-06, FE-08) wait on their APIs.

### 9.7 AI and simulation sequence

AI-0 taxonomy is already in `shared.categories` and the report CHECK constraint. Next is a worker that writes `intelligence.analysis_jobs` and `analysis_results` without mutating the report body, plus an evaluation set and the Doc 15 release gates. Simulation: freeze the event envelope (Doc 17 §7), then one static public scenario, then server-authoritative events, then WebSocket replay. Enterprise simulation and the agent come after tenant APIs and a written threat model.

### 9.8 Security and testing checkpoints

- Before any real evidence: download of `pending` scans is defined; service-role key stays server-side; API tests cover cross-user report reads.
- Before a second deploy: CI runs migration and RLS tests on PostgreSQL 17.
- Before an LLM sees private text: redaction, DPA, prompt-injection tests (D-004).
- Before a customer agent: independent review of mTLS, signing, nonce/replay and data minimization (Doc 18 §20, Doc 19 Gate 3).
- Before a public badge: methodology version, human decision row, consent row, and a verifier that exposes only approved fields.

### 9.9 Controlled pilot MVP

Use Functional Requirements §16.2 as the product MVP, narrowed by D-002 and D-004:

**In the first gate:** identity, report submission, private evidence, owner status, moderator queue, publication as a separate decision, public threat read, audit, JWT, RLS, rate limit, input validation.

**In that same gate only as a baseline:** rules and lexical duplicates, recorded as suggestions.

**After that gate:** awareness loop, India map, enterprise workspace, lab, assurance, certification, notifications, community hub.

### 9.10 Prioritized backlog

1. Open this repository in the editor. Stop using `C:\Users\ranap\vit` as the project root.
2. Resolve `README.md` conflict markers and correct the status sentences.
3. Review the uncommitted slice against Doc 14 §8.1–8.4 and canonical §1. Fix the setuptools package list.
4. Run `pytest` and the frontend test/build locally. This audit did not.
5. Commit the slice when it passes. Keep migration 019 in that commit only if the idempotency code is part of it.
6. Apply 019 to `vsuraksha-dev` with `supabase db push` in a dedicated step after the commit. Not part of this audit.
7. Add the OpenAPI artifact (I-17).
8. Put PostgreSQL 17 database tests on CI.
9. Implement the D-004 analysis worker.
10. Then FE-01…FE-04 for the report and threat experience.

## 10. P0 blockers and next action

**Blockers**

- The open workspace is not the project.
- Local `main` contains a broken README and is three commits ahead of GitHub.
- The API implementation and migration 019 exist only as uncommitted files. 019 is not on the hosted database.
- Nothing in the UI, AI, lab, enterprise or assurance path is pilot-ready.
- Agent and certification security are unspecified in code and unreviewed.

**No new P0 product question.** D-001…D-010 are sufficient for the next slice. The awareness-before-M1 issue is a P1 scope acknowledgement, not a reason to redesign the stack.

**Next implementation action (do not start it in this stage):** in `C:\Users\ranap\OneDrive\Documents\Desktop\V-SURAKSHA`, repair the README status, review and land the existing uncommitted Network and Verification API (packaging included), and only then apply migration 019 to `vsuraksha-dev`. Do not begin the India map, the agent, or certification.

## 11. Completion check

| Criterion | Result |
|---|---|
| Repository inspected | Yes, including git history, manifests, CI, routes and migrations |
| Specifications accounted for | Yes. Document 13 exists. Database Design V1.0 does not exist as a file |
| Supabase checked without mutation | Yes. Remote migration list only. No push, reset, repair or SQL |
| Modules and dependencies understood | Yes, §3 and §9.3 |
| Contradictions documented | Yes, §6 |
| Feasibility and order clear | Yes, §7–9 |
| This report exists | This file |
| Feature code and database unchanged by the audit | Yes. The only edits are this report and the audit note in `docs/decision-register.md` |
