# V**SURAKSHA** — Canonical Register (Reconciled Baseline)

**Status:** Approved baseline, 2026-12-07. Derived from decision-register.md (D-001…D-010).
**Authority order:** this register → Docs 13/14/16 (mechanics) → PRD (product intent). Where an earlier document contradicts this register, this register wins.

---

## 1. Report lifecycle (two axes)

A report has an independent **verification axis** and **publication axis**.

### 1.1 `submission_status` (verification axis)

```text
submitted ──> ai_analyzed ──> under_review ⇄ more_information_required ──> verified
                                                                     ├──> rejected
                                                                     ├──> duplicate
                                                                     └──> restricted
verified ──> resolved ──> archived
rejected / duplicate / restricted ──> archived
```

- `ai_analyzed` is informational (an analysis result exists); it never implies verification.
- `verified` means a human reviewer accepted the finding. It does NOT make the report public.
- `duplicate` links the report to an existing threat/incident (relationship recorded; provenance preserved; no deletion).
- DB CHECK: `('submitted','ai_analyzed','under_review','more_information_required','verified','rejected','duplicate','restricted','resolved','archived')`.

### 1.2 `visibility` (publication axis)

`private → reviewer_only → public_sanitized` (+ nullable `published_at`; CHECK: `published_at IS NULL OR visibility = 'public_sanitized'`).

- Publication to `public_sanitized` requires a **separate, audited publication decision** (WF-006 §8.3) by an authorized reviewer.
- Public pages render sanitized **threat** projections, never raw report rows.

### 1.3 Deferred states

| State | Disposition |
|---|---|
| `draft` | Post-M1 (no draft persistence in M1) |
| `accepted_for_publication` | Represented as `verified` + separate publication decision record |
| `published` | Represented as `visibility='public_sanitized'` + `published_at` |
| `correction_pending` | Correction workflow (Release 2+) |

---

## 2. Reconciled state ownership

| Resource | Source of truth for states |
|---|---|
| Report | This register §1 (overrides WF-006 §5.2 diagram and DOC-13 enum) |
| Threat | DOC-13 §6.3 (`verification_status`, `publication_status`) |
| Incident | DOC-16 §10.3 lifecycle; public eligibility = I-16 (open) |
| Campaign | DOC-13 §6.5 |
| Quiz attempt | WF-006 §10.4 |
| Organization / membership | DOC-13 §5.2 |
| Assessment / agent / certification | DOC-13 §11.2 + WF-006 §15/§16/§18 |
| Simulation run / events | DOC-17 §9 / §7 |

---

## 3. Canonical report/threat taxonomy v1

`taxonomy_version = 1` (from DOC-15 §8.1). Stored in a versioned reference table AND enforced by CHECK on `network.reports.category`.

| Key | Label | PRD group |
|---|---|---|
| `upi_payment_fraud` | UPI / payment fraud | Financial fraud |
| `phishing` | Phishing | Financial fraud |
| `impersonation` | Impersonation | Financial fraud |
| `fake_support` | Fake customer support / helpdesk | Financial fraud |
| `investment_fraud` | Investment / financial deception | Financial fraud |
| `identity_abuse` | Identity abuse | Financial fraud |
| `account_takeover` | Account takeover | Cyber incidents |
| `malware` | Malware-related incidents | Cyber incidents |
| `data_exposure` | Data exposure | Cyber incidents |
| `social_engineering` | Social engineering | Cyber incidents |
| `vulnerability_disclosure` | Vulnerability disclosure | Security intelligence |
| `other` | Other / unknown | — |

---

## 4. Roles and permissions

### 4.1 Global roles (`identity.roles`)

`registered_user`, `moderator`, `security_analyst`, `platform_admin`, `assessment_reviewer`, `independent_expert`. Deferred: `contributor` and `security_researcher` become **earned reputation tiers** (Release 2+), not global roles. `sponsor` module remains out of scope (PRD deferral stands).

### 4.2 Membership roles (`enterprise.organization_members.membership_role`)

`owner | admin | analyst | viewer | assessment_contact` (DOC-13 §5.2 supersedes DB-v2 §6.2 names).

### 4.3 Submission rule (D-003)

Any authenticated user with `account_status='active'` and verified email may create reports. No role gate.

---

## 5. Supabase Storage buckets (canonical)

| Bucket | Purpose | Visibility |
|---|---|---|
| `private-evidence` | Report evidence | Private |
| `private-disclosure-evidence` | Vulnerability disclosure evidence | Private (most restrictive) |
| `private-assessment-artifacts` | Assessment artifacts/reports | Private |
| `private-report-exports` | Authorized exports | Private |

Enterprise incident evidence: pending I-15 (before R3). Public assets bucket: deferred until needed.

---

## 6. `network.reports` canonical columns (M1)

DOC-13 §6.1 **plus** product-intent fields resolved per D-001:

| Column | Type | Notes |
|---|---|---|
| `id` | uuid PK | |
| `reporter_user_id` | uuid FK → identity.profiles | ON DELETE SET NULL |
| `category` | text CHECK | taxonomy v1 (§3) |
| `title` | text CHECK 5–180 | |
| `description` | text CHECK 20–20000 | |
| `channel` | text NULL CHECK | e.g. messaging_application, phone, email, website, other |
| `region_code` | text NULL | coarse region only; never precise location |
| `is_ongoing` | text NULL CHECK | `yes | no | unsure` |
| `consent_flags` | jsonb NOT NULL DEFAULT '{}' | versioned consent state |
| `submission_status` | text CHECK | §1.1 |
| `visibility` | text CHECK | §1.2 |
| `occurred_at` | timestamptz NULL | approximate allowed |
| `submitted_at` | timestamptz NOT NULL DEFAULT now() | |
| `published_at` | timestamptz NULL | §1.2 CHECK |
| `updated_at` | timestamptz NOT NULL DEFAULT now() | |

Identifier strategy (I-13): UUID PK only in M1; opaque public references on public routes; `VR-…` style display refs deferred.

---

## 7. Superseded artifacts

| Artifact | Superseded by |
|---|---|
| api-contract.md §9.2 public `GET /reports` listing | DOC-14 §8.2 (owner-only `/reports/mine`; public content served from `network.threats`) |
| api-contract.md single-step `POST /reports/{id}/evidence` | DOC-14 §10 upload-intent → upload → complete flow |
| DB-v2 §6.2 membership role names | DOC-13 §5.2 |
| DB-v2 §17 bucket names | This register §5 |
| DOC-20 §27 "Doc 13 numbering gap" note | Stale text; Doc 13 exists. Correct on next edit of Doc 20 |
| WF-006 §5.2 single-axis report state diagram | This register §1 |

---

## 8. Reconciliation ledger

| Issue | Topic | Status |
|---|---|---|
| I-01 | Report state machine | **Resolved** (§1) |
| I-02 | Taxonomy | **Resolved** (§3) |
| I-03 | Submission permission | **Resolved** (D-003, §4.3) |
| I-04 | Membership role names | **Resolved** (§4.2) |
| I-05 | Bucket names | **Resolved** (§5) |
| I-06 | India map requirements/API/thresholds | Open — map milestone |
| I-07 | Community hub backend | Open — descope decision pending |
| I-08 | api-contract outdated sections | **Resolved** (§7) |
| I-09 | Notifications | Open — Release 2 |
| I-10 | Research reputation | Open — Release 2+ |
| I-11 | pgvector decision | Open — before AI slice |
| I-12 | Report field drift | **Resolved** (§6) |
| I-13 | Human-readable report IDs | **Resolved** (§6 note) |
| I-14 | DOC-20 stale note | **Resolved** (§7) |
| I-15 | Enterprise incident evidence | Open — before R3 |
| I-16 | Public incident visibility states | Open — before any public incident endpoint |
| I-17 | Missing OpenAPI artifact | Open — generated at S5 |
| I-18 | Weekly top-100 reward policy | Open — P2 |
