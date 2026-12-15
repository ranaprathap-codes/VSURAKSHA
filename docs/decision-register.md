# V**SURAKSHA** — Decision Register

**Status:** Approved by product owner, 2026-12-07.
**Purpose:** Single authoritative record of product/engineering decisions that resolve conflicts between the 20 baseline documents. Per D-001, this register is the arbiter going forward: when documents disagree, this file wins; unlisted conflicts are escalated to the product owner.

| ID | Decision | Resolution | Resolves | Date |
|---|---|---|---|---|
| D-001 | Conflict authority | Latest engineering specifications (Docs 13/14/16) govern schema/API mechanics; PRD (Doc 01) governs product intent; all resolutions are recorded here. | I-01, I-02, I-04, I-05, I-08, I-13, I-14 | 2026-12-07 |
| D-002 | Milestone 1 scope | Identity + RBAC + Organization foundation + Report submission + private Evidence + Moderation + Audit + CI. India map, AI, awareness, enterprise, and assurance are excluded until M1 exits its acceptance gate. | Milestone boundary | 2026-12-07 |
| D-003 | Report submission permission | Any email-verified authenticated user may submit reports. "Contributor" is an earned reputation tier (Release 2+), never a submission gate. The security matrix row in VS-SEC-005 §6.2 is corrected accordingly. | I-03 | 2026-12-07 |
| D-004 | AI posture (controlled pilot) | Rules + TF-IDF baseline classification + lexical duplicate detection only. No external LLM processes private evidence during the pilot. LLM assistance deferred until redaction, DPA and prompt-injection tests exist (per DOC-15 staging). | AI open decision | 2026-12-07 |
| D-005 | Canonical taxonomy | The 12-label taxonomy from DOC-15 §8.1 is canonical, stored as versioned reference data plus a DB CHECK constraint. See canonical-register.md §3. | I-02 | 2026-12-07 |
| D-006 | Capacity model | Irregular availability (academic/work dependent). Delivery is planned as vertical slices with acceptance gates, not calendar sprints. | DOC-09 planning assumption | 2026-12-07 |
| D-007 | Supabase development workflow | Hosted Supabase development project + Supabase CLI migrations stored in the repository (`supabase/migrations/`). Local Postgres (Podman) is used for fast migration/RLS rehearsal only. | tech.md §22 item 2 | 2026-12-07 |
| D-008 | Anonymous reporting | Excluded from the MVP. Reporting requires authentication and email verification. | screen.md §19 item 4 | 2026-12-07 |
| D-009 | Assessment-agent pilot transport | Offline signed packages first; online mTLS added second. (This sequences the pilot risk; mTLS remains the confirmed target transport per ADR-010 and DOC-18.) | DOC-18 pilot sequencing | 2026-12-07 |
| D-010 | Repository layout authority | Frontend: DOC-12 (`apps/web`, JS-only). Backend: DOC-14 (`backend/`). Database: DOC-13 (`supabase/migrations/`). Infra: `infra/`. | tech.md §5 vs DOC-12/13/14 layout conflict | 2026-12-07 |

## Open decisions intentionally deferred

| Ref | Topic | Needed before |
|---|---|---|
| I-06 | India map requirements, aggregate API, privacy thresholds | Map milestone (post-M1) |
| I-07 | Community hub/discussion backend (or descope) | Public release planning |
| I-09 | Notifications (tables, API, provider) | Release 2 |
| I-10 | Research reputation methodology | Release 2+ |
| I-11 | pgvector vs application-side similarity index | AI slice |
| I-15 | Enterprise incident evidence storage | Enterprise slice (R3) |
| I-16 | Public incident visibility states | Any public incident endpoint |
| I-17 | OpenAPI artifact generated from FastAPI | First route implementation (S5) |
| I-18 | Weekly top-100 reward policy | Awareness rewards |

## Amendment procedure

1. Propose the decision with affected document references.
2. Product owner approves or rejects.
3. Add a row above; update `canonical-register.md` if mechanics change.
4. Never amend an approved decision silently.

## Audit note — 2026-12-14

D-001 through D-010 are unchanged. The reconciliation of the repository, specifications and linked Supabase project is in `docs/00-project-audit-and-implementation-readiness.md`.

Observations recorded there, and not new product decisions:

- Hosted `vsuraksha-dev` has migrations 001–018 applied. Local untracked migration 019 (`audit.idempotency_keys`) is not on the remote history.
- An uncommitted API slice implements account, reports, evidence, moderation, public threats and awareness routes. Awareness is ahead of the D-002 Milestone 1 gate.
- `README.md` on local `main` still contains unresolved merge conflict markers and a stale “nothing implemented” status.
- Document 09 (`docs/implementation.md`) remains the delivery plan. It is not an implementation-status log.
