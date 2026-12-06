# V**SURAKSHA** — Document 11
## Screen Inventory, Wireframe Blueprint and Interaction Specifications

**Document ID:** VSURAKSHA-UX-11  
**Version:** 1.0  
**Status:** Proposed product and interaction baseline  
**Prepared:** 7 December 2026  
**Owner:** Product / Engineering  
**Depends on:** Document 07 (Functional Requirements and MVP Scope), Document 08 (Technical Stack and Repository Engineering), Document 09 (Implementation Plan), Document 10 (UI/UX Design System and Experience Specification)

> **Status integrity:** This document defines intended screens, routes, interaction behavior and acceptance criteria. It does not mean that screens, APIs, permissions, wireframes, or tests have been implemented or validated.

---

# 1. Purpose

This document converts the approved V**SURAKSHA** product direction and UI/UX system into a screen-level blueprint that can be implemented consistently.

It answers:

- Which screens must exist?
- Who can access each screen?
- What information appears, and in what hierarchy?
- What can a user do on each screen?
- What happens after each interaction?
- Which APIs and data objects are required?
- How do loading, empty, error, denied-access and offline states behave?
- How do screens adapt to desktop, tablet and mobile?
- How are sensitive enterprise, evidence and assessment details protected?
- How can each screen be tested before release?

This is a screen and interaction specification, not a visual mockup or final API contract.

# 2. Product and design constraints

All screens must preserve these decisions:

1. Product: **V**SURAKSHA** — Intelligence. Collaboration. Protection.
2. Experience: premium cybersecurity intelligence, futuristic but usable.
3. Theme: light-first, white surfaces, purposeful semantic colour.
4. Homepage: cinematic hero followed by intelligence dashboard.
5. India map: state-level statistics, animated regional connections, filters and timelines. No initial district/city drill-down.
6. 3D: use selectively for the India map, connected threat graph and simulation canvas. Do not make every page a 3D scene.
7. Structure: public platform plus dedicated enterprise workspace with shared authentication.
8. Data: real verified intelligence and clearly labelled demo data must be distinguishable.
9. Responsive: desktop, tablet and mobile are first-class.
10. Development: solo developer initially.
11. Frontend: JavaScript only (`.js` / `.jsx`). Do not introduce TypeScript (`.ts` / `.tsx`).
12. Evidence: Supabase Storage, with private buckets and server-authorized access.
13. Launch: controlled pilot with both public users and selected enterprise participants.
14. Certification: human assessment oversight; AI cannot independently certify.
15. Scores: private by default. Public disclosure requires explicit organization consent.
16. Company-hosted assessment agent: outbound authenticated connection using mTLS as the primary direction; offline signed packages as fallback. This is a selected design direction, not a completed security implementation.

# 3. Screen specification conventions

## 3.1 Priority

| Priority | Meaning |
|---|---|
| P0 | Required for a safe, usable controlled MVP |
| P1 | Required for the planned pilot experience, but can follow core workflows |
| P2 | Valuable enhancement; defer unless pilot evidence justifies it |
| P3 | Future capability |

## 3.2 Status vocabulary

Use these labels in project tracking:

- **Proposed:** described but not approved.
- **Approved:** product decision accepted.
- **Designed:** wireframe or interaction design created.
- **Implemented:** code exists.
- **Tested:** defined tests executed and passed.
- **Security-reviewed:** relevant security review completed.
- **Pilot-approved:** release gate passed for the controlled pilot.

Do not use “done” to mean merely discussed or drafted.

## 3.3 Shared screen anatomy

Most authenticated screens should use this layout:

```text
┌──────────────────────────────────────────────────────────────────┐
│ Global header: brand | primary nav | search | alerts | profile   │
├───────────────┬──────────────────────────────────────────────────┤
│ Workspace     │ Breadcrumb / page title / primary action         │
│ navigation    ├──────────────────────────────────────────────────┤
│               │ Context summary / filters                         │
│               ├──────────────────────────────────────────────────┤
│               │ Main content                                      │
│               │                                                  │
│               ├──────────────────────────────────────────────────┤
│               │ Supporting panel / activity / contextual help     │
└───────────────┴──────────────────────────────────────────────────┘
```

Public marketing and discovery pages may use a simplified header and footer. Enterprise screens use a clearly labelled organization workspace and must not visually imply that public content is private company data.

## 3.4 Standard interaction rules

- Use buttons for actions, links for navigation.
- Every destructive or irreversible action requires a confirmation step.
- Disable duplicate submission while a request is in progress.
- Preserve form values after recoverable network errors.
- Show field-level validation beside the relevant field.
- Show a concise page-level error when an operation fails.
- Do not silently discard unsaved changes.
- Use optimistic UI only for low-risk reversible actions. For moderation, certification, consent, evidence, scores and financial/reward actions, wait for server confirmation.
- Use server-authoritative timestamps and statuses.
- Use cursor pagination for large feeds and tables.
- Filters must be reflected in URL query parameters when practical, so views can be bookmarked and shared without exposing private data.
- A user must never infer that a report is verified merely because it appears in a feed.
- Demo data must have persistent, visible **DEMO DATA** labelling in charts, cards, map legends and exports.

# 4. Global route and navigation inventory

The routes below are proposed Next.js App Router paths. They are not yet implemented.

## 4.1 Public routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| PUB-001 | `/` | Public homepage | P0 | Visitor and signed-in user |
| PUB-002 | `/threat-intelligence` | Threat intelligence feed | P0 | Public |
| PUB-003 | `/threat-intelligence/[threatId]` | Threat detail | P0 | Public-safe fields only |
| PUB-004 | `/community` | Community hub | P1 | Public read; signed-in contribution |
| PUB-005 | `/community/[discussionId]` | Discussion detail | P1 | Public read; signed-in interaction |
| PUB-006 | `/awareness` | Awareness library | P0 | Public |
| PUB-007 | `/awareness/articles/[slug]` | Article reader | P0 | Public |
| PUB-008 | `/security-lab` | Public lab landing | P1 | Public |
| PUB-009 | `/security-lab/scenarios/[scenarioId]` | Educational simulation | P1 | Signed-in user to participate |
| PUB-010 | `/about` | About, methodology and trust | P0 | Public |
| PUB-011 | `/certifications` | Public certification directory | P1 | Public-safe records only |
| PUB-012 | `/certifications/[certificateId]` | Certification verification | P1 | Public-safe fields only |

## 4.2 Authentication and account routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| AUTH-001 | `/sign-up` | Registration | P0 | Visitor |
| AUTH-002 | `/sign-in` | Sign in | P0 | Visitor |
| AUTH-003 | `/forgot-password` | Password recovery request | P0 | Visitor |
| AUTH-004 | `/reset-password` | Password reset | P0 | Valid recovery session |
| AUTH-005 | `/verify-email` | Email verification status | P0 | Signed-in / verification link |
| AUTH-006 | `/onboarding` | First-use onboarding | P1 | Signed-in user |
| ACC-001 | `/account` | Account overview | P0 | Account owner |
| ACC-002 | `/account/profile` | Profile settings | P1 | Account owner |
| ACC-003 | `/account/security` | Security settings and sessions | P1 | Account owner |
| ACC-004 | `/account/notifications` | Notification preferences | P2 | Account owner |

## 4.3 Public community and contribution routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| NET-001 | `/reports/new` | Report submission | P0 | Signed-in user |
| NET-002 | `/reports/[reportId]` | Report status/detail | P0 | Owner and authorized reviewers; public-safe view if published |
| NET-003 | `/my/reports` | My reports | P0 | Report owner |
| NET-004 | `/community/new` | Create discussion | P1 | Signed-in user |
| NET-005 | `/researchers/[username]` | Public contributor profile | P2 | Public-safe profile |

## 4.4 Awareness routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| AWR-001 | `/awareness` | Awareness home | P0 | Public |
| AWR-002 | `/awareness/articles/[slug]` | Article and learning content | P0 | Public |
| AWR-003 | `/awareness/articles/[slug]/quiz` | Article comprehension quiz | P0 | Signed-in user to earn tokens |
| AWR-004 | `/awareness/results/[attemptId]` | Quiz result and explanations | P0 | Attempt owner |
| AWR-005 | `/awareness/leaderboard` | Weekly awareness leaderboard | P1 | Public-safe |
| AWR-006 | `/awareness/rewards` | Rewards catalogue and eligibility | P2 | Signed-in user |

## 4.5 Verification and administration routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| VER-001 | `/admin/review` | Review queue | P0 | Moderator / analyst |
| VER-002 | `/admin/review/[caseId]` | Review case workspace | P0 | Assigned reviewer |
| VER-003 | `/admin/sources` | Trusted source registry | P1 | Authorized administrator |
| VER-004 | `/admin/referrals` | Authority referral tracking | P1 | Restricted reviewer |
| VER-005 | `/admin/disclosures` | Private vulnerability disclosure queue | P1 | Restricted disclosure team |
| VER-006 | `/admin/disclosures/[disclosureId]` | Disclosure case workspace | P1 | Assigned disclosure team |
| VER-007 | `/admin/audit` | Audit event search | P1 | Authorized auditor/admin |
| VER-008 | `/admin/users` | User and role administration | P1 | Restricted administrator |
| VER-009 | `/admin/content` | Article and quiz management | P1 | Content editor |
| VER-010 | `/admin/system` | System health and configuration | P2 | Platform administrator |

## 4.6 Enterprise routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| ENT-001 | `/enterprise` | Enterprise workspace entry | P1 | Verified organization member |
| ENT-002 | `/enterprise/overview` | Organization overview | P1 | Organization member |
| ENT-003 | `/enterprise/threat-analytics` | Threat analytics | P1 | Authorized analyst |
| ENT-004 | `/enterprise/incidents` | Internal incident list | P1 | Authorized organization member |
| ENT-005 | `/enterprise/incidents/new` | Create internal incident | P1 | Authorized organization member |
| ENT-006 | `/enterprise/incidents/[incidentId]` | Internal incident detail | P1 | Tenant-authorized member |
| ENT-007 | `/enterprise/simulations` | Enterprise simulation library | P1 | Authorized organization member |
| ENT-008 | `/enterprise/simulations/[runId]` | Live and historical simulation | P1 | Run-authorized member |
| ENT-009 | `/enterprise/assessments` | Assessment list | P1 | Authorized organization member |
| ENT-010 | `/enterprise/assessments/new` | Assessment request and scope | P1 | Organization admin |
| ENT-011 | `/enterprise/assessments/[assessmentId]` | Assessment workspace | P1 | Explicitly authorized member |
| ENT-012 | `/enterprise/reports/[reportId]` | Confidential assessment report | P1 | Authorized report recipient |
| ENT-013 | `/enterprise/team` | Team and invitations | P1 | Organization admin |
| ENT-014 | `/enterprise/settings` | Organization settings | P1 | Organization admin |

## 4.7 Assurance and certification reviewer routes

| Screen ID | Route | Screen | Priority | Access |
|---|---|---|---|---|
| ASS-001 | `/assurance` | Assurance overview | P1 | Organization admin / assessment team |
| ASS-002 | `/assurance/methodology` | Methodology and criteria | P1 | Public summary; detailed reviewer view restricted |
| ASS-003 | `/assurance/reviewer/queue` | Assessment review queue | P1 | Assessment reviewer |
| ASS-004 | `/assurance/reviewer/[assessmentId]` | Assessment evidence and review | P1 | Assigned reviewer |
| ASS-005 | `/assurance/reviewer/certification/[assessmentId]` | Certification decision | P1 | Authorized reviewer and independent expert |
| ASS-006 | `/assurance/consent/[assessmentId]` | Publication consent | P1 | Authorized organization representative |
| ASS-007 | `/assurance/agent` | Agent deployment instructions | P1 | Authorized organization admin |
| ASS-008 | `/assurance/agent/status` | Agent connectivity and health | P1 | Authorized organization admin |

## 4.8 Shared system routes

| Screen ID | Route | Screen | Priority |
|---|---|---|---|
| SYS-001 | `/403` | Access denied | P0 |
| SYS-002 | `/404` | Not found | P0 |
| SYS-003 | `/maintenance` | Planned maintenance | P2 |
| SYS-004 | `/status` | Public service status | P2 |
| SYS-005 | `/legal/privacy` | Privacy notice | P0 |
| SYS-006 | `/legal/terms` | Terms of use | P0 |
| SYS-007 | `/legal/disclosure` | Responsible disclosure policy | P1 |
| SYS-008 | `/legal/certification` | Certification rules and limitations | P1 |

# 5. Role and permission model at screen level

Screen access is only the first authorization layer. Every API request and resource access must independently verify the authenticated principal, role, resource ownership, organization membership, tenant, assignment and action permission.

| Persona / role | Typical screens | Important restrictions |
|---|---|---|
| Visitor | Public routes, public threat details, awareness, public certification verification | Cannot submit reports, earn tokens, view private evidence or enterprise data |
| Registered user | Account, report submission, own reports, awareness quiz | Can view only own private submissions and attempts |
| Contributor | Registered user screens plus community participation | Reputation does not grant moderation privileges |
| Security researcher | Contributor screens, approved disclosure submission | No access to another researcher's private disclosure |
| Moderator | Review queue and assigned review cases | Cannot certify organizations merely by moderating reports |
| Security analyst | Intelligence analysis and authorized review screens | Access limited by assigned duties and data classification |
| Organization member | Enterprise overview and permitted organization resources | Must belong to the relevant tenant; membership alone does not imply every permission |
| Organization analyst | Threat analytics, incidents, simulations | No access to other tenants or restricted assessment decisions |
| Organization admin | Team, settings, assessment requests, consent | Cannot self-approve V**SURAKSHA** certification |
| Assessment reviewer | Assigned assurance cases and evidence | Must declare conflicts; cannot unilaterally bypass certification policy |
| Independent expert | Assigned independent review and decision input | No broad platform administration by virtue of expert status |
| Platform administrator | Operational administration | Break-glass access must be limited, justified and audited |
| Auditor | Audit views and evidence of decisions | Read-only unless separately granted another role |

**Critical:** Never rely on hidden navigation items as security. Route guards improve UX; backend authorization is the security boundary.

# 6. Global layout and navigation blueprint

## 6.1 Public header

```text
┌────────────────────────────────────────────────────────────────┐
│ V**SURAKSHA**  Home  Threat Intelligence  Community  Awareness   │
│                         Security Lab  About  [Sign in] [Join]    │
└────────────────────────────────────────────────────────────────┘
```

Behavior:
- Brand link returns to `/`.
- Public navigation links to the corresponding public routes.
- Signed-in users see an account menu and a clearly labelled Enterprise Workspace entry only if they have organization access.
- On mobile, navigation collapses into an accessible menu button.
- Keyboard focus order follows visual order.
- The menu closes on Escape and after navigation.

## 6.2 Enterprise shell

```text
┌────────────────────────────────────────────────────────────────┐
│ V**SURAKSHA** | ENTERPRISE | Organization selector | Profile     │
├──────────────────┬─────────────────────────────────────────────┤
│ Overview         │ Breadcrumb / page title / page actions       │
│ Threat Analytics ├─────────────────────────────────────────────┤
│ Simulations      │ Main content                                 │
│ Assessments      │                                              │
│ Reports          │                                              │
│ Team             │                                              │
│ Settings         │                                              │
└──────────────────┴─────────────────────────────────────────────┘
```

Rules:
- Organization name and workspace context remain visible.
- Switching organizations requires explicit selection and a server-authorized membership check.
- A tenant switch clears or reloads tenant-scoped cached data.
- Never show a previous tenant's data during a workspace transition.
- Confidential screens use clear labels such as **CONFIDENTIAL — ORGANIZATION WORKSPACE**.

## 6.3 Reviewer shell

Reviewer and administration screens use a separate navigation group and explicit role context. Do not mix reviewer controls into public user navigation.

# 7. Screen-by-screen wireframe and interaction specifications

## 7.1 PUB-001 — Public homepage (`/`)

**Priority:** P0  
**Primary users:** Visitors, registered users, enterprise prospects.

### Purpose
Explain the ecosystem quickly and demonstrate the relationship between community intelligence, verification, awareness, simulation and enterprise security.

### Wireframe

```text
┌───────────────────────────────────────────────────────────────┐
│ PUBLIC HEADER                                                  │
├───────────────────────────────────────────────────────────────┤
│ CINEMATIC HERO                                                  │
│ Headline + short proposition + primary CTA + secondary CTA     │
│ Subtle connected-node visual / abstract security motion         │
├───────────────────────────────────────────────────────────────┤
│ LIVE INTELLIGENCE SNAPSHOT                                      │
│ [verified items] [active themes] [recent alerts] [last updated] │
│ DEMO / LIVE provenance label                                   │
├───────────────────────────────────────────────────────────────┤
│ INDIA INTELLIGENCE MAP                                          │
│ State-level activity + regional connections + timeline         │
│ Filters | legend | accessible list alternative                 │
├───────────────────────────────────────────────────────────────┤
│ THREAT INTELLIGENCE FEED                                        │
│ Verified / official / community status clearly distinguished   │
├───────────────────────────────────────────────────────────────┤
│ HOW V**SURAKSHA** WORKS                                         │
│ Report → Analyze → Human review → Learn → Defend                │
├───────────────────────────────────────────────────────────────┤
│ AWARENESS + SECURITY LAB + ENTERPRISE / ASSURANCE                │
├───────────────────────────────────────────────────────────────┤
│ TRUST, METHODOLOGY, LIMITATIONS, FOOTER                          │
└───────────────────────────────────────────────────────────────┘
```

### Primary interactions
1. **Explore threat intelligence** → `/threat-intelligence`.
2. **Report a threat** → sign-in if anonymous; after authentication return to `/reports/new`.
3. **Learn to stay safe** → `/awareness`.
4. **Explore Security Lab** → `/security-lab`.
5. Select a state on the map → show state-level aggregate panel, not individual victims or exact addresses.
6. Change timeline/filter → update map and associated summary using the same filter state.
7. Select a map connection → show a safe explanation of the aggregated relationship; do not imply causation unless supported.
8. Select a feed item → open its public-safe threat detail page.

### Data and trust rules
- Each metric shows source/provenance, time window and last-updated time.
- If live verified data is unavailable, show an explicitly labelled demo state; do not fabricate live counts.
- Do not mix demo and live values in one unlabeled chart.
- State-level counts must be privacy-reviewed and use aggregation thresholds to avoid exposing individuals.
- “Verified” must be based on a recorded human verification decision or an approved authoritative source policy.

### States
- Loading: skeleton blocks with fixed dimensions.
- No public data: explain that no publishable intelligence is currently available.
- API failure: show cached safe snapshot only if its age is visible; otherwise show an error and retry.
- Map unsupported: show a state list/table and summary metrics.
- Reduced motion: static map and non-animated connection indicators.

### Responsive
- Desktop: full cinematic hero, map and dashboard side-by-side where space allows.
- Tablet: stacked hero and map; compact filters.
- Mobile: concise hero, map with list alternative, horizontally scrollable metric strip only when keyboard-accessible; no tiny interactive map targets.

### Acceptance criteria
- Homepage distinguishes real verified and demo data.
- All primary CTAs work and preserve intended destination.
- Map filters update all linked summaries consistently.
- Map has a keyboard-usable list alternative.
- No exact victim location or private incident data is exposed.
- Mobile layout has no horizontal page overflow.

## 7.2 PUB-002 — Threat intelligence feed (`/threat-intelligence`)

**Priority:** P0  
**Purpose:** Discover public-safe intelligence records.

### Wireframe

```text
Page title + explanation + [Report a threat]
Search input
Filter row: category | status | date | source | region
Active filter chips | clear all
┌───────────────────────────────┬───────────────────────────────┐
│ Threat feed                   │ Context panel                 │
│ Threat card                   │ Trend summary / methodology   │
│ Threat card                   │ Selected filters              │
│ Threat card                   │                               │
└───────────────────────────────┴───────────────────────────────┘
Pagination / Load more
```

### Threat card fields
- Title.
- Category.
- Public-safe summary.
- Status badge: Official alert, Verified report, Community report, Under investigation, Resolved, Rejected (rejected items should normally not appear in the public feed).
- First observed / last updated.
- Source/provenance summary.
- Confidence only if policy permits public display and the meaning is explained.
- Region only at safe aggregation level.
- Related campaign label only when established.

### Interactions
- Search by text and supported filters.
- Combine filters; show active chips.
- Clear one filter or all filters.
- Sort by latest update, relevance or severity where permitted.
- Open threat detail.
- Copy/share public URL.
- Report a related incident.
- Follow category or threat topic only if notification preferences and consent are implemented.

### API dependencies
- `GET /threats` with cursor, search, category, public status, time range and safe region filters.
- `GET /threats/{threatId}`.
- Optional public aggregate endpoint for trend summary.
- Server must enforce public visibility and redact restricted fields.

### Acceptance criteria
- Feed contains only records approved for public visibility.
- Status and provenance are visible on every card.
- Filter state survives refresh through URL parameters.
- Pagination does not duplicate or skip records under stable ordering.
- Search errors are recoverable and do not erase the user's query.

## 7.3 PUB-003 — Threat detail (`/threat-intelligence/[threatId]`)

**Priority:** P0

### Wireframe

```text
Breadcrumb
Threat title | status | severity (if approved)
Last updated | provenance | [Share]
Summary
What happened / indicators / who may be affected (carefully qualified)
Recommended protective actions
Timeline of verified public updates
Related threats / campaign (only supported relationships)
Sources and verification notes
Correction / feedback route
```

### Interactions
- Expand source details.
- Open related threat records.
- Share public URL.
- Submit a correction or additional evidence through a controlled workflow.
- Report a separate incident without changing the existing threat record.

### Safety and integrity
- Clearly distinguish allegation, report, analysis and verified finding.
- Do not expose raw evidence, personal data, credentials, secrets, exploit instructions or private reporter identity.
- Avoid naming an accused person or company unless publication is legally and editorially approved.
- Do not treat AI confidence as proof.
- Display “last reviewed” only when an actual review event exists.

### Acceptance criteria
- All displayed fields are public-safe and permission-filtered server-side.
- Source provenance is traceable.
- Corrections create a review workflow; they do not directly overwrite verified history.

## 7.4 NET-001 — Report submission (`/reports/new`)

**Priority:** P0  
**Purpose:** Collect structured, useful reports without encouraging unsafe disclosure.

### Form blueprint

```text
Step 1 — What are you reporting?
  Category
  Short title
  Approximate date/time
  General region (optional)

Step 2 — Describe what happened
  Description
  Suspected channel / platform
  Impact category (optional)
  Is this ongoing? (yes/no/unsure)

Step 3 — Evidence
  Upload files (optional)
  Evidence description
  Sensitive-data warning

Step 4 — Review and submit
  Privacy explanation
  Accuracy declaration
  Consent / terms acknowledgement
  [Submit report]
```

### Field rules
- Category: required, from controlled taxonomy.
- Title: required, bounded length, plain text.
- Description: required, bounded length, sanitize output and store safely.
- Event date: optional or approximate; do not force a false exact date.
- Region: optional, coarse-grained; do not request exact home address.
- Evidence: optional; allowed MIME types, file size limits, malware scanning and server-side validation required.
- Evidence must not include passwords, OTPs, full payment credentials, private keys or unrelated personal documents. Warn users before upload.
- Reporter contact details should come from account profile where possible; do not request unnecessary personal data.
- User must be able to submit without attaching evidence.

### Interactions
- Step navigation preserves valid input.
- Inline validation identifies missing/invalid fields.
- Upload progress and per-file status.
- Remove an upload before submission.
- Final review screen summarizes the submission.
- Submit creates a report and returns a report reference.
- Duplicate click is blocked by client state and server idempotency.
- After submission, show status and next-step explanation; do not promise verification time unless an approved service target exists.

### API dependencies
- `POST /reports` with idempotency key.
- Evidence upload authorization / signed upload workflow.
- `GET /reports/{reportId}` after creation.
- Server assigns status and identifiers; client cannot set `verified`, `published`, severity or review decision.

### Failure behavior
- If upload fails, preserve report text and allow retry or removal.
- If report creation fails, preserve all form data.
- If session expires, request reauthentication and safely resume only if server-side draft support exists; otherwise explain what can be recovered.
- Never display a success state until the server confirms creation.

### Acceptance criteria
- Report can be submitted without evidence.
- Sensitive credential warnings are prominent.
- User cannot self-assign verification status.
- Duplicate requests do not create duplicate reports.
- Uploaded objects remain private until explicitly approved for publication.
- Reporter identity and evidence are not exposed in public response payloads.

## 7.5 NET-002 / NET-003 — Report detail and My Reports

**Priority:** P0

### My Reports list
- Report reference.
- Submitted date.
- Category.
- Current status.
- Last update.
- Request for more information indicator.

### Report detail
- Submitted content as visible to the owner.
- Status history with timestamps.
- Reviewer request for clarification.
- User response area.
- Evidence list with safe preview/download controls.
- Correction/withdrawal request where policy permits.

### Interactions
- Open report.
- Respond to clarification request.
- Add supplemental evidence only through a new controlled upload.
- Request correction or withdrawal; action enters review, does not silently erase audit history.
- View status explanation.

### Access
Only the owner and explicitly authorized reviewers may see private report details. A published threat is a separate public-safe record.

### Acceptance criteria
- User can see only reports they own.
- Reviewer notes marked internal never appear to the reporter.
- Public publication does not expose the private report object wholesale.
- Status history is server-authored and auditable.

## 7.6 VER-001 / VER-002 — Review queue and case workspace

**Priority:** P0  
**Users:** Moderator, security analyst, assigned reviewer.

### Review queue wireframe

```text
Review Queue
Filters: status | category | age | assignment | risk
┌─────────────────────────────────────────────────────────────┐
│ Case ref | category | submitted | priority | assigned | age │
└─────────────────────────────────────────────────────────────┘
Bulk actions: limited to safe administrative actions only
```

### Case workspace wireframe

```text
Case header: reference | status | assigned reviewer | audit trail
┌──────────────────────────────┬──────────────────────────────┐
│ Submitted report             │ Evidence viewer              │
│ Reporter-visible details     │ Access-controlled files      │
│ AI analysis (labelled assist) │ Provenance / file metadata    │
├──────────────────────────────┴──────────────────────────────┤
│ Related reports / possible duplicates / linked threat        │
├─────────────────────────────────────────────────────────────┤
│ Reviewer notes (internal)                                    │
│ Decision: request info / verify / reject / escalate           │
│ Rationale required | [Save decision]                          │
└─────────────────────────────────────────────────────────────┘
```

### Interactions
- Claim or assign case if permission allows.
- View source report and private evidence.
- View AI-generated classification and similarity suggestions with clear “AI-assisted; not a decision” label.
- Compare possible duplicates.
- Link to an existing threat or propose a new threat record.
- Request clarification.
- Verify or reject with mandatory rationale and applicable evidence references.
- Escalate to specialist review.
- View immutable-style decision history.
- Record conflict of interest and recuse.

### Decision controls
- A verification decision must capture actor, time, policy/method version where relevant, rationale and referenced evidence.
- Rejection requires a reason category and explanatory note.
- “Publish” is a separate permission/action from “verify” where policy requires separation.
- Authority referral requires a separate human-approved workflow.
- Bulk verification is not permitted in the initial MVP.

### Acceptance criteria
- Only assigned or appropriately privileged reviewers can access the case.
- Every decision produces an audit event.
- AI output cannot directly change case status.
- Reviewer cannot silently alter original submitted content.
- Internal notes are never exposed to public or reporter APIs.
- Conflicts and recusal are supported.

## 7.7 AWR-001 — Awareness home (`/awareness`)

**Priority:** P0

### Content hierarchy
1. Awareness introduction and safety disclaimer.
2. Featured learning article.
3. Topic categories.
4. Recently published articles.
5. Learning progress for signed-in users.
6. Weekly awareness leaderboard preview, if enabled.
7. Clear distinction between educational content and incident alerts.

### Interactions
- Search and filter articles.
- Open article.
- Continue a partially read article if progress tracking exists.
- Signed-in user sees token balance and streak only if backed by server data.
- Visitor can read public articles but must sign in to earn tokens.

### Acceptance criteria
- Articles show publication/update date and author/editorial provenance.
- Token claims are not made for simply opening an article.
- Content is usable without animation or account registration.

## 7.8 AWR-002 / AWR-003 — Article reader and comprehension quiz

**Priority:** P0

### Article reader wireframe

```text
Breadcrumb / topic
Article title
Summary / reading time / reviewed date
Article content with clear headings and examples
Safety checklist / key takeaways
[Start comprehension quiz]
Related learning content
```

### Quiz wireframe

```text
Article title + quiz instructions
Progress: Question 2 of 5
Question
[Option A]
[Option B]
[Option C]
[Option D]
[Previous] [Next]
Final review
[Submit answers]
```

### Quiz rules
- Standard article quiz: five questions.
- Passing threshold: at least four correct out of five (80%).
- Randomize question order and, where appropriate, answer order.
- The server chooses/records the authoritative question set.
- One attempt must have a unique identifier and server-controlled status.
- Token award must be idempotent and recorded in a ledger.
- Retake rules and cooldowns must be configurable and visible.
- Do not reward opening, scrolling, liking or clicking alone.
- Explain correct answers after submission.
- Accessibility: radio controls, keyboard navigation, visible focus, screen-reader labels.

### Interactions
- Start quiz.
- Select one answer per question.
- Navigate without losing answers.
- Review unanswered questions.
- Submit once.
- Show result only after server grading.
- If passed, show token award only after ledger confirmation.
- If failed, show explanations and eligible retake information.

### API dependencies
- `GET /awareness/articles/{slug}`.
- `POST /awareness/quizzes/{quizId}/attempts`.
- `POST /awareness/attempts/{attemptId}/submit`.
- Server determines correctness, pass status and token award.

### Acceptance criteria
- 4/5 correct is pass.
- Client cannot alter score or token amount.
- Duplicate submission cannot award duplicate tokens.
- Results are visible only to attempt owner and authorized staff.
- Question content is not exposed through answer-key fields before submission.

## 7.9 AWR-004 / AWR-005 / AWR-006 — Results, leaderboard and rewards

**Priority:** P0 for results; P1 leaderboard; P2 rewards.

### Results screen
- Score and pass/fail.
- Correct/incorrect explanation per question.
- Tokens earned, if confirmed.
- Retake eligibility.
- Link to next article.

### Leaderboard
- Weekly period clearly stated, including timezone.
- Rank, display name and eligible awareness points.
- Privacy-respecting public alias; do not reveal email or legal identity.
- Anti-abuse review can temporarily withhold suspicious entries.
- Separate awareness leaderboard from research-contributor reputation.

### Rewards
- Show eligibility, redemption conditions, availability and expiry.
- Do not promise a reward until inventory and fulfilment are confirmed.
- Record claim and fulfilment state server-side.
- Apply abuse prevention and duplicate-account controls.

### Acceptance criteria
- Leaderboard values derive from valid ledger entries.
- Period boundaries are deterministic and documented.
- Research reputation is not combined with awareness tokens.
- Reward availability and claim status are truthful.

## 7.10 PUB-008 / PUB-009 — Public Security Lab and educational simulation

**Priority:** P1

### Lab landing
- Explain that scenarios are fictional and educational.
- Browse by learning objective and difficulty.
- Show duration and accessibility notes.
- Do not use real victims' messages or active malicious URLs.

### Simulation canvas wireframe

```text
┌───────────────────────────────────────────────────────────────┐
│ Scenario title | EDUCATIONAL SIMULATION | [Exit]               │
├───────────────────────────────────────────────────────────────┤
│ Scenario context                                               │
│                                                               │
│ Fictional conversation / message / interface                  │
│                                                               │
├───────────────────────────────────────────────────────────────┤
│ Choose the safest next action                                  │
│ [Option 1] [Option 2] [Option 3]                                │
├───────────────────────────────────────────────────────────────┤
│ Progress | hints | accessibility controls                      │
└───────────────────────────────────────────────────────────────┘
```

### Interactions
- Start scenario.
- Choose a response.
- Request hint if allowed.
- Receive immediate educational feedback.
- Continue to next step.
- Complete scenario and see learning summary.
- Exit safely without losing completed progress if persistence exists.

### Safety
- Use fictional brands, people and payment details.
- No live malicious links, real OTPs, credentials or executable payloads.
- No realistic instructions for committing fraud.
- Clearly label the simulation throughout.
- The simulation engine records scenario progress; browser UI does not invent authoritative completion or reward events.

### Acceptance criteria
- Every scenario has a reviewed learning objective and safe content.
- User can complete using keyboard only.
- Simulated data cannot be mistaken for a real alert.
- Completion and any reward are server-confirmed.

## 7.11 ENT-001 / ENT-002 — Enterprise entry and overview

**Priority:** P1

### Enterprise entry
- If user has one organization, open its workspace after server authorization.
- If user has multiple organizations, show only memberships they are currently authorized to access.
- If none, show request/register organization path.
- Pending verification status must be explicit.

### Overview wireframe

```text
Organization header | workspace status | reporting period
[Threat activity] [Open incidents] [Simulation runs] [Assessments]
Recent internal activity
Threat trend chart (tenant scoped)
Recommended actions
Agent / assessment status (if applicable)
```

### Rules
- Every metric is tenant-scoped.
- Distinguish public intelligence from the organization's private incidents and test results.
- A public threat can be linked to an internal incident only through an explicit relationship and authorization.
- Do not expose another company's assessment score or findings.

### Acceptance criteria
- Switching tenant invalidates prior tenant data.
- All API requests enforce tenant membership and resource-level permissions.
- Empty organization state explains next steps without showing fabricated metrics.

## 7.12 ENT-003 — Enterprise threat analytics

**Priority:** P1

### Content
- Public intelligence relevant to selected categories, with provenance.
- Organization's own authorized incident aggregates.
- Time-series trends.
- Filters by date, category, status and source.
- Recommendations clearly labelled as AI-assisted where applicable.

### Interactions
- Select a trend point to inspect underlying authorized records.
- Save filter view only if saved views are implemented.
- Export only approved tenant data and include export timestamp and scope.
- Link a public threat to an internal incident only with explicit confirmation.

### Acceptance criteria
- Public and tenant-private data are visually and structurally separated.
- Export API rechecks permissions and tenant scope.
- AI recommendations are not presented as confirmed findings.

## 7.13 ENT-004 / ENT-005 / ENT-006 — Enterprise incidents

**Priority:** P1

### Incident list
- Internal reference, title, category, severity, status, owner, last update.
- Search and filter.
- No cross-tenant visibility.

### Create incident
- Title, description, category, occurrence window, impact, status, owner.
- Optional private evidence upload.
- Classification and access scope.
- Submit creates a tenant-owned incident.

### Detail
- Summary, timeline, authorized participants, evidence, linked public intelligence, internal notes, action log.
- Clearly label internal-only fields.

### Acceptance criteria
- All records have organization ownership.
- User cannot set another tenant ID in a request to gain access.
- Tenant authorization is checked on list, detail, upload, export and update.
- Private incident content never leaks into public threat endpoints.

## 7.14 ENT-007 / ENT-008 — Enterprise simulations and live tracking

**Priority:** P1

### Simulation library
- Approved synthetic scenario catalogue.
- Scenario objective, version, scope, prerequisites, estimated duration.
- Clear label: synthetic defensive assessment.
- Organization's available detection target and authorization scope.

### Live simulation wireframe

```text
┌────────────────────────────────────────────────────────────────┐
│ Run ID | RUNNING / PAUSED / COMPLETED | [Pause] [Resume] [Stop]│
├──────────────────────────────────────┬─────────────────────────┤
│ SIMULATION CANVAS                    │ LIVE METRICS             │
│                                      │ Events processed         │
│  Node A ─── Node B                   │ Alerts generated         │
│     \       /                        │ Detection rate           │
│      Node C ─── Node D               │ False positives          │
│                                      │ Latency                   │
├──────────────────────────────────────┴─────────────────────────┤
│ Event timeline / sequence / event inspector                    │
└────────────────────────────────────────────────────────────────┘
```

### Node model
Each rendered node must be backed by a server-defined node record with:
- Stable node ID.
- Node type.
- Display label safe for the current tenant.
- State/status.
- Risk/severity classification if applicable.
- Visualization coordinates (not geographic coordinates unless explicitly a map).
- Last event sequence.
- Authorized event history.

### Event model
Each event should include:
- Unique event ID.
- Simulation ID.
- Monotonic sequence number within the run.
- Server timestamp.
- Event type.
- Related node IDs.
- Scenario step or correlation ID.
- Safe structured payload.
- Schema/version identifier.

### Interactions
- Start run after authorization and confirmation.
- Pause/resume/stop according to server state.
- Select node to inspect authorized details.
- Select timeline event to highlight related nodes.
- Filter event stream by event type/severity.
- Replay from a server-supported checkpoint or event cursor.
- Show connection state and last received sequence.
- If sequence gap occurs, request replay/resynchronization.
- If WebSocket disconnects, show reconnecting state and do not invent missing events.
- Export run summary only if permitted.

### Security and correctness
- Backend simulation engine is authoritative.
- Browser visualizes received events; it must not manufacture detection outcomes.
- WebSocket subscriptions require authenticated tenant/run authorization.
- Prevent one tenant from subscribing to another tenant's run.
- Validate event schema and sequence.
- Do not expose real production topology or customer data in a synthetic scenario.
- Public educational simulations and enterprise defensive simulations must use separate authorization and data pathways.

### Acceptance criteria
- Node selection maps to a stable server node ID.
- Timeline and canvas remain synchronized.
- Reconnect recovers events or explicitly reports unrecoverable gaps.
- Tenant isolation applies to initial connection and every subscription/replay request.
- Pause/stop UI reflects server-confirmed state.
- Demo simulation events are visibly labelled DEMO.

## 7.15 ENT-009 / ENT-010 / ENT-011 — Assessment list, request and workspace

**Priority:** P1

### Assessment list
- Assessment reference.
- Product/service under assessment.
- Scope label.
- Status.
- Methodology version.
- Last update.
- Confidentiality label.

### New assessment request
- Organization/product identity.
- Authorized representative.
- Assessment scope and environment.
- Target detection component.
- Requested scenario categories.
- Data handling acknowledgement.
- Agent connectivity constraints.
- Authorization confirmation.
- Submit for scope review; this is not immediate permission to test.

### Assessment workspace
- Scope and authorization record.
- Methodology version and required criteria.
- Agent deployment status.
- Scenario package version/digest.
- Run progress.
- Results availability.
- Findings and remediation status.
- Review and retest history.
- Report and consent status.

### Acceptance criteria
- Assessment scope is explicit and approved before execution.
- Agent status is not represented as proof that assessment passed.
- Results are private by default.
- Scope changes create auditable revisions.
- Unauthorized users cannot retrieve report or result data.

## 7.16 ENT-012 — Confidential assessment report

**Priority:** P1

### Content
- Organization/product and exact assessed scope.
- Assessment dates and methodology version.
- Scenario coverage and limitations.
- V-SEC score only for authorized recipients.
- Dimension-level metrics and uncertainty/limitations.
- Findings classified by severity and evidence.
- Recommendations and remediation actions.
- Retest outcomes.
- Reviewer sign-off and decision status.
- Confidentiality notice and report version.

### Interactions
- View report.
- Download a permission-checked report.
- Acknowledge receipt.
- Request factual correction.
- Request retest.
- Review publication consent separately.

### Rules
- Do not place public score in a public endpoint by default.
- A report download URL must be short-lived and authorized.
- Report exports must be audited.
- Report must state that the score reflects the defined scope and test conditions, not universal security.

### Acceptance criteria
- Only authorized organization members and assigned reviewers can access it.
- Download access is rechecked and expires.
- Report version and methodology are immutable references.
- No publication occurs from this screen without the separate consent workflow.

## 7.17 ASS-003 / ASS-004 / ASS-005 — Reviewer assessment and certification

**Priority:** P1

### Reviewer workspace
- Assessment scope and authorization.
- Methodology and criterion versions.
- Scenario execution evidence.
- Agent identity and version.
- Package digest and run integrity checks.
- Metrics and calculation reproducibility.
- Exceptions, missing evidence and limitations.
- Reviewer comments and conflict declaration.

### Certification decision
- Eligibility checklist.
- Mandatory requirements status.
- Blocking findings.
- Retest requirements.
- Reviewer recommendation.
- Independent expert review input.
- Decision options: approve, reject, defer/request more evidence.
- Mandatory rationale and audit record.

### Governance controls
- AI may calculate metrics and recommend; it cannot issue certification.
- Certification must be bound to the assessed organization, product, scope, version, date and expiry.
- Enforce required reviewer quorum and separation of duties in backend logic.
- A reviewer cannot approve their own conflict-affected assessment.
- Badge issuance follows formal decision, not score alone.
- Revocation, expiry and renewal must be represented explicitly.

### Acceptance criteria
- No badge is issued unless all required criteria and approvals are met.
- Decision records include actors, roles, timestamps, methodology and rationale.
- UI cannot bypass backend quorum or eligibility rules.
- Public verification shows only approved disclosure fields.

## 7.18 ASS-006 — Publication consent

**Priority:** P1

### Consent screen
Show:
- Exact public fields proposed for disclosure.
- Exact score and scope, if any.
- Public summary text.
- Certification status and validity.
- Data that will remain private.
- Duration and withdrawal implications.
- Authorized representative identity and authority.

### Interactions
- Preview public record.
- Select permitted disclosure scope.
- Explicitly consent or decline.
- Confirm the legal entity and authority to consent.
- Withdraw consent where policy permits.

### Rules
- No preselected consent.
- Consent is specific, informed, recorded and revocable subject to legitimate record-retention obligations.
- Declining consent must not affect the confidential assessment outcome.
- No score appears publicly without explicit consent.
- Certification badge publication follows the certification rules and consent policy.

### Acceptance criteria
- Public payload contains only consented fields.
- Consent record captures actor, authority, scope, text/version, time and withdrawal state.
- No public record is created from a mere page view or checkbox default.

## 7.19 ASS-007 / ASS-008 — Assessment agent deployment and status

**Priority:** P1

### Deployment instructions
- Organization and assessment scope confirmation.
- Supported platform and prerequisites.
- Agent version and verified download/package information.
- Package signature verification instructions.
- mTLS enrollment procedure.
- Certificate lifecycle and revocation guidance.
- Approved outbound destinations and network requirements.
- Least-privilege execution requirements.
- Data collection and return allowlist.
- Offline signed-package fallback procedure.
- Incident and support contact.

### Agent status
- Agent identity (non-secret identifier).
- Version.
- Last authenticated check-in.
- Certificate status.
- Current assessment binding.
- Last package digest.
- Last successful run.
- Error state and safe diagnostic code.
- Deactivate/revoke action, with confirmation and audit.

### Security rules
- Never display private keys, enrollment secrets or full credentials after issuance.
- One-time enrollment material must be protected and short-lived.
- No inbound remote shell or remote command execution.
- Agent only accepts authorized, signed, versioned synthetic scenarios.
- Result records must be integrity-protected and replay-resistant.
- A connected agent is not proof of a secure deployment or correct result.

### Acceptance criteria
- Enrollment is bound to organization, agent identity and assessment scope.
- Revoked agents cannot authenticate.
- UI does not expose reusable secrets.
- Agent health and assessment result are separate concepts.

## 7.20 VER-005 / VER-006 — Private vulnerability disclosure

**Priority:** P1

### Disclosure intake
- Affected product/asset and ownership basis.
- Vulnerability description.
- Safe reproduction summary (no harmful payloads in public fields).
- Impact and environment.
- Evidence upload.
- Researcher contact preference.
- Authorization/ownership declaration.
- Coordinated disclosure acknowledgement.

### Case workspace
- Restricted access roster.
- Triage status and severity rationale.
- Asset owner communication log.
- Remediation status.
- Retest record.
- Publication approval and embargo state.

### Rules
- Disclosure is private by default.
- Do not publish unpatched exploit details.
- No automatic public disclosure or authority referral.
- Restrict evidence to assigned personnel.
- Preserve communication and decision history.

### Acceptance criteria
- Public report endpoints cannot access disclosure records.
- Access is restricted and audited.
- Publication requires an explicit, reviewed disclosure decision.

## 7.21 ACC-001 to ACC-004 — Account and security settings

**Priority:** P0 account overview; P1 profile/security; P2 notifications.

### Account overview
- Display name and public alias.
- Email verification status.
- Available workspaces.
- Recent security activity.
- Links to settings.

### Security settings
- Active sessions/devices where supported.
- Sign out other sessions.
- Password update through the identity provider.
- MFA enrollment/status when supported.
- Recovery guidance.
- Security notification preferences.

### Privacy
- Do not expose authentication tokens or secret material.
- Account deletion/export requests follow documented retention and legal rules.
- Public alias is distinct from legal identity/email.

### Acceptance criteria
- Account owner can access only their account.
- Sensitive actions require recent authentication where appropriate.
- Session revocation is server-confirmed.

# 8. Shared components and component-level behavior

The following are conceptual components for Document 12 to translate into a JavaScript/React component architecture.

| Component | Purpose | Key behavior |
|---|---|---|
| `PublicHeader` | Public navigation | Responsive, keyboard accessible |
| `WorkspaceHeader` | Enterprise context | Organization identity and safe tenant switch |
| `SideNavigation` | Authenticated navigation | Permission-aware display; not a security control |
| `Breadcrumbs` | Navigation context | Accessible hierarchy |
| `PageHeader` | Title, description and actions | Consistent page actions |
| `StatusBadge` | Workflow status | Text label plus colour/icon; never colour alone |
| `ProvenanceLabel` | Source and verification context | Links to source/methodology where safe |
| `DemoDataBanner` | Demo-data warning | Persistent and unmistakable |
| `MetricCard` | KPI summary | Label, value, period, source and freshness |
| `FilterBar` | Search/filter controls | URL synchronization and clear-all |
| `ThreatCard` | Public threat summary | Public-safe fields only |
| `EvidenceUploader` | Private evidence upload | Validation, progress, retry and removal |
| `EvidenceViewer` | Restricted evidence view | Permission checked, no public caching |
| `ReviewDecisionPanel` | Human review action | Mandatory rationale and permission |
| `QuizQuestion` | Accessible question | Keyboard and screen-reader support |
| `TokenBalance` | Awareness token summary | Server-authoritative ledger balance |
| `LeaderboardTable` | Weekly awareness ranking | Privacy-safe aliases |
| `IndiaThreatMap` | State-level visualization | List fallback and reduced-motion mode |
| `ThreatGraph` | Relationship visualization | Bounded nodes/edges and accessible detail list |
| `SimulationCanvas` | Live node/event view | Server-authoritative event rendering |
| `EventTimeline` | Ordered simulation events | Sequence gap and replay awareness |
| `TenantScopeBanner` | Enterprise data context | Organization and confidentiality label |
| `AssessmentProgress` | Assessment workflow | Scope-aware and server-authoritative |
| `ScoreBreakdown` | V-SEC metrics | Scope, methodology and limitations visible |
| `CertificationStatus` | Certification state | Scope, expiry and verification link |
| `ConsentPreview` | Publication consent | Exact fields and scope shown before approval |
| `EmptyState` | No records | Useful next action |
| `ErrorState` | Failure | Retry and safe diagnostics |
| `PermissionDenied` | Forbidden resource | No sensitive resource metadata leakage |
| `ConfirmDialog` | Risky action confirmation | Clear consequence and cancel path |
| `LoadingSkeleton` | Loading state | Stable layout and accessible status |

Component implementation must follow Document 10's design tokens and accessibility requirements. Avoid one enormous generic component with many unrelated boolean props; prefer small composable components with clear ownership.

# 9. Forms and validation standards

## 9.1 Validation layers
1. Client validation for immediate usability.
2. Backend schema validation as authoritative input validation.
3. Database constraints for data integrity.
4. Authorization checks independent of validation.

Client validation must never be treated as a security control.

## 9.2 Common form rules
- Label every field.
- Provide required/optional indicators.
- Explain accepted formats and limits before input.
- Use appropriate input types.
- Preserve user input after recoverable errors.
- Avoid error messages that reveal whether another user's email/account exists.
- Normalize data server-side.
- Sanitize rendered text and safely handle uploaded files.
- Record consent version and timestamp when consent is legally/product-relevant.
- Avoid collecting data that is not needed for the stated purpose.

## 9.3 File upload UX
- Show allowed file types and size limits.
- Validate file type by content server-side, not extension alone.
- Scan files before reviewer access where supported.
- Use private storage buckets.
- Generate short-lived, authorized access links.
- Store metadata and object ownership in PostgreSQL.
- Reconcile orphaned uploads and failed database writes.
- Do not expose raw storage paths as public links.

# 10. API dependency map by screen family

These are logical dependencies, not a complete API contract. The final route names and schemas must be reconciled with Document 14 and the OpenAPI specification.

| Screen family | Required backend capabilities |
|---|---|
| Homepage | Public aggregate metrics, public threats, map aggregates, provenance and freshness |
| Threat feed/detail | Public threat search, detail, relationships and safe source references |
| Report submission | Create report, upload authorization, idempotency, report status |
| My reports | Owner-scoped report list/detail, clarification response |
| Review | Queue, assignment, evidence access, AI analysis view, decision and audit |
| Awareness | Article read, quiz attempt, submit/grading, token ledger, leaderboard |
| Public Lab | Scenario catalogue, run creation, event retrieval, result submission |
| Enterprise | Tenant context, incidents, analytics, team membership |
| Enterprise simulation | Scenario catalogue, run lifecycle, authenticated event stream, replay |
| Assurance | Assessment request, scope, agent enrollment/status, results, report |
| Certification | Reviewer queue, review, decision, consent, public verification |
| Admin | User/role/source/content management, audit search |

**API contract rule:** The frontend must not infer permissions from a successful page load. Each endpoint and object operation must enforce authorization. Document 14 must define exact request and response schemas, error codes, pagination and idempotency behavior.

# 11. Data freshness, provenance and demo/live separation

## 11.1 Required metadata for intelligence data
Where applicable, display:
- Record status.
- Source type and source reference.
- First observed time.
- Last updated time.
- Last reviewed time only when available.
- Data freshness indicator.
- Public visibility classification.
- Demo/live classification.

## 11.2 Demo data
- Mark with a persistent label such as **DEMO DATA — NOT A LIVE INCIDENT**.
- Use fictional names, domains, people and organizations.
- Do not use a real company name in a fabricated threat scenario.
- Keep demo and production records distinguishable in database fields and API responses.
- Do not let demo data enter public verified feeds or certification reports.
- Provide a demo-data filter where mixed internal dashboards are deliberately supported.

## 11.3 Live data
- Show source and last-updated time.
- Do not claim real-time if updates are delayed or batch processed.
- If source data becomes stale, show its age and reduce visual emphasis.
- Do not imply a regional connection means an incident originated in that region unless the source supports it.

# 12. Responsive behavior

## 12.1 Desktop
- Full navigation and persistent context panels where useful.
- Use multi-column layouts for review and simulation workspaces.
- Keep high-density tables readable with column prioritization and horizontal scrolling only within the table container when unavoidable.
- 3D canvas may occupy a large central area but must retain a companion event list/summary.

## 12.2 Tablet
- Collapse secondary sidebars into drawers or tabs.
- Preserve primary actions and status context.
- Map filters move into a compact filter panel.
- Review workspace stacks evidence and report panels.

## 12.3 Mobile
- Single-column content flow.
- Sticky primary action only where it does not obscure content.
- Tables become cards or carefully scoped horizontal containers.
- Map and graph must provide list/detail alternatives.
- Simulation controls remain reachable without covering important nodes.
- Avoid hover-only interactions.
- Touch targets should meet WCAG 2.2 AA target-size expectations where applicable.
- Forms use full-width fields and clear progress.

# 13. Accessibility requirements

Target: WCAG 2.2 AA, subject to an actual audit.

Required behaviors:
- Full keyboard navigation.
- Visible focus indicator.
- Semantic heading hierarchy.
- Correct labels and accessible names.
- Form errors associated with fields.
- Status changes announced appropriately to assistive technology.
- Text contrast and non-text contrast tested.
- Colour is never the sole indicator of status.
- Motion can be reduced or disabled.
- No flashing content.
- 3D visualizations have text/list alternatives.
- Canvas events have a synchronized accessible event list.
- Graph relationships can be explored without relying on spatial perception.
- Charts include textual summaries or data tables.
- Authentication flows are accessible.
- Time limits, if any, can be extended where policy allows.

# 14. Navigation, route guards and error handling

## 14.1 Route guard behavior
- Public routes remain accessible without authentication.
- Protected routes require a valid session.
- Role- and tenant-protected routes check access server-side.
- Client route guards may improve UX but cannot grant access.
- Deep links after sign-in return only to validated internal destinations.
- Reject open redirects and unsafe `next` parameters.
- On tenant switch, clear tenant-specific client caches and re-fetch authorized data.

## 14.2 403 — Forbidden
- Explain that the user lacks permission.
- Do not disclose whether a sensitive resource exists if that itself is confidential.
- Provide a safe route back to an accessible page.
- Do not automatically request elevated access.

## 14.3 404 — Not found
- Use for missing or intentionally concealed resources.
- Do not expose internal IDs, storage paths or database details.
- Provide search/home navigation.

## 14.4 Session expiry
- Preserve safe, non-sensitive unsaved work where possible.
- Reauthenticate through the identity provider.
- Never store access tokens in local storage as a shortcut.
- Do not replay a sensitive action without user confirmation.

## 14.5 Network/offline behavior
- Show offline state.
- Do not imply an action succeeded when it was queued locally.
- Do not queue sensitive decisions, certification actions or evidence publication for silent later execution.
- Allow safe retry with idempotency where supported.

# 15. Security and privacy requirements by screen

| Area | Required safeguard |
|---|---|
| Public feed | Only approved public-safe fields |
| Report intake | Minimize personal data; private evidence by default |
| Evidence | Private storage, signed short-lived access, scanning and audit |
| Moderation | Assigned access, separation of duties, decision history |
| Awareness | Server-authoritative quiz scoring and token ledger |
| Leaderboard | Public aliases; no email or legal identity |
| Public simulation | Fictional content, no active malicious payloads |
| Enterprise | Tenant isolation on every data path |
| Simulation stream | Authenticated subscription, tenant authorization, replay controls |
| Assessment reports | Confidential by default; audited access/download |
| Agent | No reusable secrets in UI; scoped identity and revocation |
| Certification | Human oversight, quorum and conflict controls |
| Consent | Explicit, specific and recorded |
| Vulnerability disclosure | Private-by-default restricted workflow |
| Audit | Access-controlled and protected from ordinary modification |

# 16. Screen-level test matrix

Every P0 screen must have tests for:
- Authorized and unauthorized access.
- Loading, empty, error and success states.
- Desktop, tablet and mobile layout.
- Keyboard-only operation.
- Screen-reader labels and status announcements.
- API failure and session expiry.
- Malformed and boundary input.
- Duplicate submission/idempotency where applicable.
- Data provenance and demo/live labelling.
- Privacy and tenant isolation where applicable.

## 16.1 Critical end-to-end scenarios

| Test ID | Scenario | Expected result |
|---|---|---|
| E2E-001 | Visitor opens homepage | Public content loads; no private data |
| E2E-002 | Visitor starts report flow | Redirects to sign-in and returns safely to report form |
| E2E-003 | User submits report without evidence | Report is created and remains private |
| E2E-004 | User attempts to open another user's report | Access denied or concealed 404 |
| E2E-005 | Moderator reviews and verifies a report | Decision and audit record created; publication remains a separate controlled step if required |
| E2E-006 | User completes quiz with 4/5 correct | Pass recorded; token ledger awards once |
| E2E-007 | User resubmits same quiz attempt | No duplicate score or token award |
| E2E-008 | Enterprise user switches organization | Old tenant data disappears before new tenant data is shown |
| E2E-009 | Tenant A requests Tenant B incident | Backend denies access |
| E2E-010 | Enterprise simulation WebSocket reconnects | Sequence gap is detected and replay/resync is attempted |
| E2E-011 | User views assessment report without permission | No report content is disclosed |
| E2E-012 | Organization declines publication consent | Score remains private |
| E2E-013 | Reviewer attempts certification without quorum | Backend rejects decision |
| E2E-014 | Public user opens private disclosure ID | No disclosure metadata is leaked |
| E2E-015 | Demo map is displayed | Persistent demo label is visible |
| E2E-016 | User disables motion preference | Map/graph/simulation provide reduced-motion behavior |
| E2E-017 | Agent certificate is revoked | Agent authentication is rejected |
| E2E-018 | User uploads a disallowed file | Upload is rejected safely with explanation |

## 16.2 Test evidence
For each test, record:
- Test ID and requirement link.
- Environment and build version.
- Test data classification.
- Steps and expected result.
- Actual result.
- Pass/fail/blocked.
- Evidence link or sanitized screenshot.
- Defect reference.
- Tester and timestamp.

Do not use production personal data in test evidence.

# 17. MVP screen implementation order

The route inventory is broader than the first release. Implement in dependency order, not by visual excitement.

## Release 1 — Safe public Network foundation
1. AUTH-001 / AUTH-002 / AUTH-003 / AUTH-004 / AUTH-005.
2. ACC-001.
3. PUB-001 basic homepage.
4. PUB-002 threat feed.
5. PUB-003 threat detail.
6. NET-001 report submission.
7. NET-002 / NET-003 report status and owner view.
8. VER-001 / VER-002 moderation.
9. SYS-001 / SYS-002 and legal pages.
10. Evidence and audit workflows.

## Release 2 — Awareness
1. AWR-001 awareness home.
2. AWR-002 article reader.
3. AWR-003 quiz.
4. AWR-004 results.
5. Token ledger integration.
6. AWR-005 leaderboard after anti-abuse controls are ready.

## Release 3 — Enterprise and simulation pilot
1. ENT-001 organization entry.
2. ENT-002 overview.
3. ENT-004 / ENT-005 / ENT-006 internal incidents.
4. ENT-007 / ENT-008 simulations.
5. ENT-013 team management.
6. Tenant isolation tests before any real enterprise data is loaded.

## Release 4 — Assurance pilot
1. ENT-009 / ENT-010 / ENT-011 assessment workflow.
2. ASS-007 / ASS-008 agent enrollment and status.
3. ENT-012 confidential report.
4. ASS-003 / ASS-004 reviewer workspace.
5. ASS-005 certification decision.
6. ASS-006 consent.
7. Public certification verification only after governance and consent controls are complete.

## Defer until evidence supports it
- Advanced social/community features.
- Rewards marketplace automation.
- Publicly exposed advanced threat graph.
- Highly detailed geographic drill-down.
- Complex predictive analytics.
- Large-scale multi-tenant event streaming.
- Broad third-party integrations.
- Unbounded 3D effects and decorative animation.

# 18. Traceability to prior documents

| This document | Source requirement / design |
|---|---|
| Public homepage, feed, threat detail | Document 07 Network and public intelligence requirements; Document 10 homepage and map experience |
| Report submission and status | Document 07 report requirements; Document 05 workflow/state machines; Database Design V2.0 |
| Review queue and case | Document 07 verification requirements; Document 04 security and authorization |
| Awareness and quiz | Document 07 awareness requirements; Document 05 quiz/token workflow |
| Public simulation | Document 07 Lab requirements; Document 08 simulation architecture; Document 10 simulation UX |
| Enterprise screens | Document 07 enterprise requirements; Document 04 tenant isolation |
| Assurance screens | Document 07 Assurance requirements; ADR-001; Database Design V2.0 |
| Certification and consent | Product decisions and assurance governance |
| Component inventory | Document 10 design system; Document 08 frontend stack |
| MVP sequence | Document 09 implementation plan |

The final requirements traceability matrix should map each screen and interaction to exact FR identifiers and test IDs. This document uses screen-level traceability; it does not replace the requirements register.

# 19. Open decisions before implementation

These should be resolved in the relevant later documents or pilot governance process:

1. Exact public threat fields and publication thresholds.
2. Report retention, deletion and correction policy.
3. Evidence file types, maximum sizes, scanning provider and retention periods.
4. Whether anonymous reporting will be supported later; it is not assumed for the initial authenticated workflow.
5. Public confidence display policy.
6. Public map aggregation thresholds and freshness targets.
7. Exact notification channels and opt-in model.
8. Awareness token values, weekly leaderboard tie-breakers and reward budget.
9. Community discussion moderation and abuse controls.
10. Enterprise organization verification procedure.
11. Enterprise role templates and granular permission catalogue.
12. Simulation event schema versioning and retention.
13. WebSocket provider/hosting limits and reconnect policy.
14. Assessment agent supported operating systems and packaging method.
15. mTLS certificate issuance, renewal, revocation and offline package signing authority.
16. Assessment result envelope format and independent integrity verification.
17. V-SEC methodology calibration and industry-specific thresholds.
18. Certification reviewer quorum and conflict-of-interest rules.
19. Publication consent withdrawal and public-record history behavior.
20. Legal review for privacy, evidence handling, disclosure and certification claims.

Do not invent final policy values in the UI. Use configurable values only after product, legal and security approval.

# 20. What You Must Do

This is the execution checklist for turning this blueprint into implementation-ready design.

## Phase A — Create the design workspace
1. Create a Figma project or equivalent design workspace named `V-SURAKSHA`.
2. Create pages:
   - `00 — Foundations`
   - `01 — Public`
   - `02 — Authentication`
   - `03 — Network`
   - `04 — Awareness`
   - `05 — Security Lab`
   - `06 — Enterprise`
   - `07 — Assurance`
   - `08 — Verification Admin`
   - `09 — Responsive`
   - `10 — Prototype Flows`
3. Bring in Document 10 design tokens and typography rules.
4. Create desktop, tablet and mobile frames for the core P0 screens.

## Phase B — Design the critical user journeys
Design these journeys before polishing secondary screens:
1. Visitor → sign up → submit report → view report status.
2. Moderator → open queue → review evidence → request information or decide.
3. User → open article → complete five-question quiz → see result and token ledger.
4. Enterprise member → open workspace → create internal incident.
5. Enterprise member → run synthetic simulation → inspect nodes and event timeline.
6. Organization admin → request assessment → deploy agent → receive confidential report.
7. Reviewer → inspect evidence → record decision → issue certification only if governance criteria pass.
8. Organization representative → preview exact public fields → consent or decline.

## Phase C — Build screen specifications into a tracker
Create a spreadsheet or project board with columns:
- Screen ID
- Route
- Screen name
- Priority
- Persona
- Permission requirement
- Design status
- API dependency
- Empty/loading/error states
- Responsive status
- Accessibility status
- Security review status
- Test IDs
- Owner
- Blockers

## Phase D — Prototype the high-risk visualizations
1. Prototype the India map with state-level aggregate data and a list fallback.
2. Prototype the connected threat graph with a small, bounded sample.
3. Prototype the live simulation canvas using synthetic events and stable node IDs.
4. Demonstrate reconnect, sequence-gap and replay states.
5. Demonstrate reduced-motion and keyboard alternatives.
6. Ensure every prototype uses labelled demo data until connected to verified sources.

## Phase E — Validate before coding
- Review each screen with the role/permission matrix.
- Walk through all error and empty states.
- Review evidence and assessment confidentiality.
- Check public/private data boundaries.
- Check mobile and keyboard usability.
- Confirm that each primary action maps to a defined backend operation.
- Resolve or explicitly defer open decisions.

## Phase F — Handoff to implementation
For every P0 screen, hand off:
- Final route.
- Wireframe and responsive variants.
- Component inventory.
- Field definitions and validation.
- Interaction states.
- API dependencies.
- Authorization expectations.
- Accessibility notes.
- Acceptance criteria and test IDs.

## Completion checklist
- [ ] Route inventory reviewed.
- [ ] Public and enterprise navigation designed.
- [ ] P0 screen wireframes complete.
- [ ] Desktop/tablet/mobile variants complete.
- [ ] Critical journeys prototyped.
- [ ] Map, graph and simulation prototypes labelled as demo.
- [ ] Loading, empty, error, forbidden and offline states designed.
- [ ] Role and tenant access reviewed.
- [ ] Evidence and score confidentiality reviewed.
- [ ] Accessibility review performed.
- [ ] Screen-to-requirement traceability created.
- [ ] API dependencies reconciled with Document 14.
- [ ] No TypeScript introduced into frontend implementation plan.

# 21. Definition of ready and definition of done

## Screen definition of ready
A screen is ready for implementation only when:
- Purpose and primary persona are defined.
- Route and access rules are defined.
- Content hierarchy and responsive behavior are specified.
- Interactions and server outcomes are known.
- Loading, empty, error and forbidden states are defined.
- API dependencies and data classification are known.
- Accessibility and security requirements are documented.
- Acceptance criteria are testable.

## Screen definition of done
A screen is complete only when:
- Implemented using JavaScript/JSX.
- Uses approved design tokens and shared components.
- Works at desktop, tablet and mobile breakpoints.
- Server-side authorization is enforced for protected data/actions.
- All defined interaction states work.
- Automated tests pass.
- Accessibility checks are performed.
- No sensitive data is exposed in browser logs, URLs, caches or unauthorized responses.
- Relevant security review is completed.
- Status is recorded accurately.

# 22. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Too many screens for a solo developer | Delayed MVP | Implement by release and dependency order |
| Designing 3D before data contracts | Rework and misleading visuals | Prototype with synthetic events, then bind to stable contracts |
| Map implies unsupported geographic certainty | Misleading intelligence | Use state-level aggregation, provenance and careful labels |
| Public/private data mixed in one view | Confidentiality breach | Separate APIs, DTOs, permissions and visual context |
| Client-only route protection | Unauthorized access | Enforce backend authorization on every request |
| Demo data appears real | Loss of trust | Persistent labels and data-source metadata |
| AI output treated as fact | Harmful publication | Human review and provenance |
| Quiz rewards abused | Unfair leaderboard | Server grading, idempotent ledger and anti-abuse controls |
| Simulation WebSocket leaks tenant data | Severe security incident | Authenticated, tenant-scoped subscription and replay authorization |
| Assessment score misunderstood | False assurance | Show scope, methodology and limitations |
| Consent is ambiguous | Unauthorized disclosure | Explicit field-by-field preview and recorded authorization |
| Accessibility added late | Expensive rework | Include keyboard and alternative representations from first prototype |

# 23. Next document

**Document 12 — UI Component and Frontend Architecture Specification**

It should translate this screen blueprint and Document 10 design system into:
- Next.js App Router structure.
- JavaScript-only frontend conventions.
- Public, authenticated, enterprise and reviewer layouts.
- Component hierarchy and ownership.
- State management and data-fetching conventions.
- Form and validation architecture.
- API client and error handling.
- Authentication and route protection.
- Tenant switching and cache isolation.
- Map, graph and simulation component boundaries.
- Accessibility implementation patterns.
- Frontend testing strategy.
- What You Must Do checklist.

---

**Document status:** Proposed screen inventory and interaction blueprint v1.0. It is ready for design review and refinement. It is not a Figma file, implemented UI, validated API contract, accessibility audit or security approval.
