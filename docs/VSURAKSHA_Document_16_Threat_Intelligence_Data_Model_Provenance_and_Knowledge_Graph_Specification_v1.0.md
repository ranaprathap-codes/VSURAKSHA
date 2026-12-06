# V**SURAKSHA** — Document 16
## Threat Intelligence Data Model, Provenance and Knowledge Graph Specification

**Document ID:** VS-DOC-16  
**Version:** 1.0  
**Status:** Draft engineering specification  
**Prepared:** 7 December 2026  
**Depends on:** Product Vision, Database Design V2.0, Document 13 — Physical Schema & SQL Migrations, Document 14 — API Implementation, Document 15 — AI/ML Intelligence Architecture, Security & Authorization Specification, Workflow and State-Machine Specification  
**Next document:** Document 17 — Simulation Engine Architecture and Live Event Tracking Specification

---

## 1. Purpose

This document defines the canonical threat-intelligence data model for V**SURAKSHA**. It explains how reports, observations, incidents, threats, indicators, campaigns, evidence and sources relate without collapsing them into one ambiguous record.

The objective is to make intelligence:
- Traceable to its original sources.
- Explicit about what is alleged, observed, inferred, corroborated or verified.
- Versioned and auditable.
- Safe to share publicly after review.
- Segregated across public, private and enterprise contexts.
- Reusable by awareness, simulations, enterprise analytics and assurance workflows without leaking restricted information.

The central principle is simple: **every meaningful intelligence claim must have provenance, a status and an accountable lifecycle.**

This is a logical and physical design specification, not a claim that the schema or graph has already been implemented.

## 2. Design principles

1. **Evidence before inference:** a relationship is not a fact merely because a model suggests it.
2. **Separate domain objects:** reports, incidents, threats, indicators and campaigns are different entities.
3. **Provenance by default:** preserve source, time, method and reviewer for material claims.
4. **Uncertainty is first-class:** represent unknown, disputed, candidate and corroborated states.
5. **Tenant isolation:** enterprise-private intelligence remains within its authorized tenant.
6. **Safe publication:** public views are sanitized projections, not direct exposure of internal records.
7. **Versioned decisions:** preserve changes to claims, links, classifications and verification outcomes.
8. **No automatic attribution:** correlation does not identify an actor.
9. **Least privilege:** users see only the fields and relationships permitted by their role and context.
10. **Interoperability:** stable identifiers and versioned schemas support future APIs and integrations.

## 3. Canonical domain vocabulary

| Object | Definition | Not equivalent to |
|---|---|---|
| Report | A submission describing an observation, allegation or experience | A verified incident |
| Observation | A discrete source-backed statement or event extracted from material | The source document itself |
| Evidence item | A file, message, screenshot, document or other supporting artifact | Proof that every claim is true |
| Source | Origin or publisher of an item of information | A guaranteed trustworthy source |
| Claim | A specific assertion about an entity, event or relationship | An established fact |
| Incident | A bounded occurrence or case supported by one or more observations | A general threat pattern |
| Threat | A reusable malicious pattern, technique or risk concept | A particular incident |
| Indicator | An observable value associated with possible malicious activity | A confirmed malicious artifact |
| Campaign | A reviewed grouping of related incidents over time | A confirmed threat actor |
| Relationship | A typed link between domain objects with provenance and status | A simple unqualified foreign key |
| Assessment finding | A scoped result from an authorized defensive assessment | A public accusation or general security rating |

### 3.1 Examples

- A user submits a report about a fake bank support message: this is a **report**.
- The message contains a suspicious phone number: the phone number is an **indicator candidate**.
- The message appears to impersonate a bank: this is a **claim** requiring evidence and review.
- Multiple independently submitted reports describe the same event: they may relate to one **incident**.
- Several incidents use a similar fake-support technique: they may exhibit one **threat pattern**.
- Similar incidents across time and infrastructure may be grouped into a **campaign**, if reviewed.
- None of the above alone establishes who operated the activity.

## 4. Conceptual model

```text
SOURCE ──< SOURCE_ITEM ──< OBSERVATION ──< CLAIM
   |                           |             |
   |                           |             v
   |                           |       CLAIM_EVIDENCE
   |                           |             ^
   |                           v             |
   |                     REPORT_OBSERVATION  EVIDENCE_ITEM
   |                           |
   |                           v
   |                         REPORT
   |                           |
   |                    REPORT_INCIDENT_LINK
   |                           |
   |                           v
   |                        INCIDENT
   |                         /    \
   |                        /      \
   |               INCIDENT_THREAT  INCIDENT_INDICATOR
   |                      /             \
   |                     v               v
   |                   THREAT         INDICATOR
   |                     |
   |              THREAT_CAMPAIGN_LINK
   |                     |
   |                     v
   |                  CAMPAIGN
   |
   +── provenance on every material observation/claim/link
```

The diagram is conceptual. Implement explicit relational tables and foreign keys for core relationships. Do not implement arbitrary polymorphic references that cannot be protected by real foreign keys.

## 5. Identifier strategy

### 5.1 Internal primary keys

Use UUID primary keys for internal records. UUIDs should be generated by the database or a cryptographically secure application library. Use `timestamptz` for event timestamps.

### 5.2 Human-readable identifiers

Use a separate human-readable identifier for public or support-facing references:
- Threat: `VS-000001`
- Incident: `VI-000001`
- Campaign: `VC-000001`
- Report: `VR-000001`

These examples are illustrative. The exact prefixes and exposure policy must be approved.

Do not use `MAX(number) + 1`; it is race-prone. Use a database sequence or dedicated allocator within a transaction. Keep UUID as the actual primary key. Never expose sequential identifiers where enumeration could reveal sensitive activity; use opaque public IDs or authorization-protected routes.

### 5.3 Identifier immutability

Once assigned, an identifier must not change when title, category, status or ownership changes. Never recycle identifiers after deletion or archival.

## 6. Source and provenance model

### 6.1 Source registry

A source record describes where information originates and the permitted way V**SURAKSHA** may process it.

Required attributes:
- Internal UUID.
- Source name and publisher.
- Source class.
- Canonical URL or source reference, if permitted.
- Acquisition method.
- License/terms review state.
- Trust tier and rationale.
- Data sensitivity.
- Permitted processing purposes.
- Permitted redistribution scope.
- Retention policy.
- Last reviewed date.
- Active/disabled state.
- Created/updated timestamps.

Trust tier must not be treated as a truth score for each source item.

### 6.2 Source item

A source item represents a specific article, advisory, report, feed entry or authorized submission from a source.

Attributes:
- Source item UUID.
- Source UUID.
- External source reference.
- Source publication time.
- Retrieved time.
- Content digest.
- Content type.
- Language.
- Original content reference, if retained lawfully.
- Normalized content reference.
- Parser/adapter version.
- Ingestion status.
- Sensitivity and tenant context.

Use a unique constraint on `(source_id, external_reference)` when the source provides a stable reference. Where it does not, use a carefully defined digest/time deduplication strategy.

### 6.3 Provenance record

A provenance record explains how a derived item was obtained.

Minimum provenance fields:
- `provenance_id`
- `source_item_id` or other explicit source FK
- `derived_object_type` only for descriptive metadata, not as the sole integrity link
- Explicit derived-object link table
- Transformation name and version
- Actor type: user, reviewer, system, model, integration
- Actor ID where appropriate
- Observed/created time
- Input digest
- Output digest
- Notes or reason code
- Review status

For important claims and relationships, use dedicated link tables such as `claim_source_items`, `claim_evidence_items`, `relationship_source_items` and `relationship_evidence_items`. Each must have normal FKs.

### 6.4 Provenance chain

A derived claim should be traceable through:
1. The claim.
2. Its evidence links.
3. The evidence item.
4. The source item or report that supplied it.
5. The original source registry record.
6. Any transformations or model versions used.
7. Human review decisions.

A chain may contain multiple independent sources. Preserve each one separately.

## 7. Reports, observations and claims

### 7.1 Report

A report is a user or authorized organization submission. It must retain:
- Reporter/submitter reference.
- Submission time.
- Report category.
- Narrative and structured fields.
- Visibility classification.
- Consent and privacy state.
- Review lifecycle state.
- Tenant reference if private enterprise content.
- Sanitized public projection state.
- Evidence references.
- Audit history.

The original submission and later sanitized version must be distinguishable. Do not silently overwrite the original narrative.

### 7.2 Observation

An observation is a discrete statement extracted from a report, source item or authorized feed.

Examples:
- “The message displayed this sender name.”
- “The user received a payment request.”
- “The screenshot contains this URL.”
- “The organization published this advisory.”

Observation fields:
- Observation UUID.
- Observation type.
- Subject/object references using explicit typed relations.
- Observed time or time range.
- Source reference.
- Exact source span or artifact location, where available.
- Extraction method.
- Confidence or quality indicator.
- Sensitivity.
- Review state.

An observation records what a source says or shows; it does not automatically certify the underlying event.

### 7.3 Claim

A claim is a proposition that can be assessed independently.

Examples:
- A message impersonates a named service.
- A URL was present in a submitted screenshot.
- Two reports may describe the same incident.
- An incident appears to use a known social-engineering technique.

Claim fields:
- Claim UUID.
- Claim type.
- Subject reference.
- Predicate/relationship.
- Object reference or structured value.
- Claim text.
- Status.
- Confidence band, if validated.
- Severity relevance.
- Created by.
- Model/human origin.
- Taxonomy/schema version.
- Created/updated timestamps.

Claim status suggestions:
- `proposed`
- `under_review`
- `corroborated`
- `accepted`
- `disputed`
- `rejected`
- `withdrawn`
- `superseded`

Do not use `verified` as a generic status for every claim. Define exactly what verification means for each claim type.

## 8. Evidence model

### 8.1 Evidence metadata

Evidence metadata is stored in PostgreSQL; file bytes are stored in private Supabase Storage buckets.

Metadata includes:
- Evidence UUID.
- Owner/submitter.
- Tenant ID when applicable.
- Storage bucket and object key.
- Original filename (sanitized).
- Detected MIME type.
- Byte size.
- SHA-256 digest.
- Upload time.
- Malware scanning state.
- Redaction state.
- Sensitivity.
- Retention classification.
- Access classification.
- Evidence processing version.
- Deletion/legal-hold state.

Do not trust the browser-provided MIME type, filename or digest. Recalculate and inspect server-side.

### 8.2 Evidence-to-claim links

Use an explicit many-to-many table:
- `claim_evidence_items`
- Claim UUID.
- Evidence UUID.
- Link purpose.
- Source span/page/time offset.
- Reviewer assessment.
- Link status.
- Created by/time.

A single evidence item may support one claim, contradict another or be irrelevant to a third. Represent each relationship separately.

### 8.3 Integrity and chain of custody

For evidence requiring stronger integrity:
- Compute digest at trusted ingestion.
- Record uploader and receipt time.
- Record every transformation as a new derived artifact.
- Preserve original object under restricted access when retention is justified.
- Record download/access events for sensitive evidence.
- Avoid in-place modification.
- Document time synchronization and administrative access.

A hash demonstrates that bytes match a recorded digest; it does not prove who created the content or that the content is truthful.

### 8.4 Storage object paths

Use opaque, non-guessable object keys, for example:

```text
evidence/{tenant_uuid}/{evidence_uuid}/{object_uuid}
```

For public submissions without a tenant, use a controlled non-tenant namespace. Do not place names, phone numbers, email addresses or report titles in object paths.

All buckets should be private by default. Access should be mediated by authenticated backend authorization and short-lived signed URLs only when appropriate. Signed URLs are bearer credentials and must be kept short-lived and out of logs.

## 9. Threat model

### 9.1 Threat entity

A threat is a reusable pattern, technique, malicious behavior or risk concept. It is not an individual incident.

Fields:
- Threat UUID.
- Stable threat identifier.
- Title and concise description.
- Threat taxonomy/category.
- Technique tags.
- Typical lures/behaviors.
- Target/service class.
- Defensive guidance.
- Lifecycle status.
- First/last observed dates.
- Public/private visibility.
- Created/updated timestamps.
- Version.

Threat records should distinguish:
- General educational pattern.
- Observed pattern supported by reports.
- Reviewed intelligence pattern.
- Retired/outdated pattern.

### 9.2 Threat versions

When meaningfully changing a published threat description, category, guidance or relationship:
- Create a version snapshot or version event.
- Record editor, timestamp and reason.
- Preserve previous public view for audit.
- Mark superseded content where necessary.

Do not rewrite history to make an earlier analysis appear more certain than it was.

## 10. Incident model

### 10.1 Incident definition

An incident is a bounded event or case. It may be created from one report or multiple observations, but its status must reflect the available evidence.

Fields:
- Incident UUID and opaque public ID.
- Incident title.
- Incident type.
- Time range and time precision.
- Coarse region if safe and justified.
- Affected service class.
- Impact summary.
- Severity.
- Confidence/evidence state.
- Lifecycle status.
- Tenant scope.
- Public visibility.
- Created/updated timestamps.

### 10.2 Report-to-incident links

Use a dedicated `report_incident_links` table:
- Report UUID.
- Incident UUID.
- Relationship type.
- Candidate/accepted/rejected state.
- Supporting rationale.
- Provenance.
- Reviewer.
- Created/updated time.

A report may be related to multiple incidents only where the report actually describes multiple events. Avoid indiscriminate many-to-many links.

### 10.3 Incident lifecycle

Suggested states:
- `candidate`
- `under_review`
- `substantiated`
- `published`
- `resolved`
- `disputed`
- `rejected`
- `archived`

Transitions must be enforced by backend workflow rules and audited. “Substantiated” must have a documented evidence threshold; do not use it as a synonym for “many people reported it.”

## 11. Indicator model

### 11.1 Indicator types

Potential indicator types:
- Domain.
- URL.
- IP address.
- Email address.
- Phone number.
- Payment handle.
- File hash.
- Wallet address.
- Vulnerability identifier.
- Malware family.
- Certificate fingerprint.
- Other explicitly governed observable.

Some values can identify private individuals. Apply stricter visibility and retention controls to personal contact details and payment identifiers.

### 11.2 Indicator fields

- Indicator UUID.
- Type.
- Canonical value.
- Display-safe value.
- Normalization method/version.
- First observed time.
- Last observed time.
- Lifecycle status.
- Sensitivity.
- Confidence band, if calibrated.
- Expiry/review date.
- Created/updated time.

For sensitive values, consider keyed hashing for equality matching rather than storing or exposing the raw value in general-purpose indexes. If the raw value is needed for authorized investigation, keep it encrypted and separately access-controlled. Hashing low-entropy values without a secret key is not sufficient protection.

### 11.3 Indicator lifecycle

- `observed`
- `candidate`
- `corroborated`
- `disputed`
- `expired`
- `rejected`
- `withdrawn`

A status change must preserve the prior state, reason, actor and time.

### 11.4 Indicator observations

Use `indicator_observations` to link an indicator to the exact source observation:
- Indicator UUID.
- Observation UUID.
- Source/evidence reference.
- First/last observed.
- Extraction method.
- Reviewer state.
- Link confidence.
- Created time.

Do not treat an indicator as malicious solely because it appears in a report.

## 12. Campaign model

### 12.1 Campaign definition

A campaign is a reviewed cluster of related incidents. It may describe shared lures, infrastructure, targeting or behavior. It does not necessarily identify a common operator.

Fields:
- Campaign UUID and opaque public ID.
- Title.
- Neutral summary.
- Start/end observed dates.
- Target pattern.
- Status.
- Confidence/evidence state.
- Visibility.
- Analyst owner.
- Created/updated timestamps.
- Version.

### 12.2 Incident-to-campaign links

Use `incident_campaign_links` with:
- Incident UUID.
- Campaign UUID.
- Relationship basis.
- Candidate/accepted/rejected state.
- Supporting evidence.
- Contradictory evidence.
- Reviewer and review time.
- Relationship version.

A campaign can be split, merged or retired. Preserve the history of those operations and their rationale.

### 12.3 Attribution boundary

Campaign clustering is not threat-actor attribution. Do not publish actor names or state that one actor operated multiple incidents unless there is independently reviewed, sufficient evidence and a published attribution standard.

## 13. Relationship graph

### 13.1 Why a graph

The product needs to explore connections among reports, incidents, threats, indicators, campaigns and sources. The graph should expose relationships with evidence, not simply draw lines between records.

### 13.2 Initial relational implementation

Start with PostgreSQL relationship tables and indexed queries. A separate graph database is not required for the pilot.

Potential relationship tables:
- `report_incident_links`
- `incident_threat_links`
- `incident_indicator_links`
- `indicator_observations`
- `incident_campaign_links`
- `claim_evidence_items`
- `claim_source_items`
- `threat_relationships`
- `campaign_relationships`

Every relationship table should include:
- UUID primary key.
- Both endpoint FKs.
- Relationship type.
- Status.
- Provenance.
- Created by/time.
- Reviewed by/time where applicable.
- Version or history linkage.

Use unique constraints to prevent duplicate active relationships with the same endpoints and type, while allowing historical revisions where needed.

### 13.3 Relationship lifecycle

Suggested states:
- `suggested`
- `under_review`
- `accepted`
- `rejected`
- `disputed`
- `withdrawn`
- `superseded`

Machine-generated links begin as `suggested`. Human review or a narrowly defined deterministic policy is required before high-impact/public use.

### 13.4 Relationship strength

A model similarity score is not a universal relationship strength. Store method-specific outputs:
- Similarity method.
- Model/version.
- Feature evidence.
- Raw score.
- Calibration version.
- Threshold used.
- Reviewer disposition.

Do not compare scores from different models or methods as though they were directly equivalent.

### 13.5 Graph query safeguards

- Apply authorization before expanding graph edges.
- Enforce tenant boundary at every traversal step.
- Limit depth, node count and execution time.
- Exclude restricted nodes and edges from public graph results.
- Avoid revealing hidden nodes through counts, error messages or timing.
- Paginate large neighborhoods.
- Prevent user-controlled arbitrary graph queries.
- Log privileged graph exports.

## 14. Intelligence confidence and evidence quality

Keep separate:
- Source reliability.
- Evidence quality.
- Claim confidence.
- Incident substantiation state.
- Threat severity.
- Operational review priority.

These values answer different questions.

A proposed confidence rubric:
- **Low:** single weak or incomplete observation; substantial uncertainty.
- **Moderate:** plausible evidence, but material gaps remain.
- **High:** multiple consistent sources or strong reproducible evidence.
- **Not assessed:** insufficient basis to rate.

The rubric is qualitative until inter-reviewer agreement and calibration studies justify numeric scoring. Record the rubric version and rationale.

## 15. Public and private projections

### 15.1 Internal canonical record

The canonical record can contain restricted fields, original text, private evidence references, reviewer notes and enterprise data. It must never be returned wholesale to public clients.

### 15.2 Public intelligence projection

Build an explicit sanitized projection with only approved fields:
- Opaque public ID.
- Reviewed title and summary.
- Category.
- Public lifecycle status.
- Safe time range.
- Coarse geographic region where appropriate.
- Defensive guidance.
- Approved indicators only.
- Provenance summary.
- Last reviewed date.
- Correction/appeal route.

Do not expose:
- Reporter identity.
- Victim details.
- Private contact/payment information.
- Original evidence files.
- Internal reviewer notes.
- Unverified allegations as facts.
- Enterprise tenant data.
- Unpatched vulnerability details.
- Restricted source material.

### 15.3 Publication workflow

1. Candidate intelligence record is created.
2. AI analysis is stored separately.
3. Reviewer checks evidence and provenance.
4. Privacy and legal/policy checks are completed.
5. A human approves a specific public projection.
6. Sanitized projection is published.
7. Corrections, disputes and withdrawals are supported.
8. Every change is audited.

Publication approval applies to a specific version. Material edits require re-review.

### 15.4 Public status language

Use clear labels:
- Community report.
- Under review.
- Corroborated observation.
- Verified intelligence (only with a documented standard).
- Resolved.
- Disputed.
- Withdrawn.

Explain what each label means. Avoid a single green “verified” badge for all related objects when only one claim or indicator has been reviewed.

## 16. Enterprise-private intelligence

Enterprise-private records must include tenant ownership and explicit visibility policy.

Rules:
- A tenant can access only its own private incidents, evidence, simulations and findings.
- Public intelligence may be shared into an enterprise workspace through an approved reference or copy with provenance.
- Private enterprise observations do not become public automatically.
- One tenant's reports, indicators, graph edges and analytics must not appear in another tenant's search, recommendations, embeddings or graph traversal.
- A company cannot approve or suppress public claims about itself.
- Cross-tenant correlation is disabled by default for private content. If ever introduced, it requires explicit governance, authorization, privacy review and carefully designed non-disclosing outputs.

Use composite tenant foreign keys where appropriate, for example `(tenant_id, incident_id)` referencing a unique `(tenant_id, id)` pair. Do not rely only on a frontend tenant filter.

## 17. AI outputs and intelligence lineage

Store AI outputs as immutable/versioned analysis records linked to the input digest and domain object.

Required metadata:
- Analysis job ID.
- Input object reference.
- Input digest.
- Model/provider and version.
- Prompt/template version, if applicable.
- Taxonomy version.
- Inference timestamp.
- Output schema version.
- Structured output.
- Safety/validation result.
- Reviewer disposition.
- Superseded analysis reference.

Never overwrite an old AI result when a new model runs. A new analysis creates a new record and may supersede an earlier recommendation.

Human decisions must be separate records, not edits to the AI output.

## 18. API read models

Expose purpose-specific API representations.

Suggested resources:
- `GET /api/v1/threats`
- `GET /api/v1/threats/{public_id}`
- `GET /api/v1/incidents/{public_id}`
- `GET /api/v1/campaigns/{public_id}`
- `GET /api/v1/indicators/{indicator_id}` — authorized analyst scope only
- `GET /api/v1/threats/{public_id}/relationships`
- `GET /api/v1/intelligence/search`
- `GET /api/v1/review/claims/{claim_id}` — reviewer-only
- `GET /api/v1/enterprise/intelligence` — tenant-scoped

These are resource concepts; reconcile exact paths, fields and response schemas with Document 14 and the OpenAPI contract before implementation.

API rules:
- Return only approved projections.
- Use opaque public IDs.
- Apply authorization before search and graph expansion.
- Use cursor pagination.
- Enforce maximum query depth and result size.
- Do not expose raw internal database IDs unnecessarily.
- Include `schema_version` for complex graph/export responses.
- Return source/provenance summaries only where permitted.

## 19. Search and indexing

### 19.1 Initial search

Use PostgreSQL:
- B-tree indexes for IDs, status, category, tenant and timestamps.
- GIN indexes for appropriate JSONB/array fields.
- Full-text search for reviewed public text.
- Trigram search for typo-tolerant text matching where justified.
- Carefully scoped indicator indexes.

Do not index sensitive raw values into broadly accessible search structures.

### 19.2 Search authorization

Authorization must constrain the candidate set before results are returned. Do not fetch a global result set and filter it only in the browser.

### 19.3 Later evolution

Consider OpenSearch when search volume, ranking needs or query complexity justify operational cost. Consider a graph database only when measured graph query needs exceed what indexed relational queries can support. Neither is required for the controlled pilot.

## 20. Data lifecycle, corrections and deletion

- Preserve audit history for material decisions.
- Apply retention schedules by data class.
- Support correction, dispute and appeal.
- Distinguish deletion of personal data from preservation of a legally required audit record.
- Use tombstones or restricted archival only where lawful and necessary.
- Propagate approved corrections to public projections, caches and search indexes.
- Record deletion jobs and completion state.
- Ensure Storage objects and database metadata are reconciled.
- Define legal hold and incident-response preservation procedures.
- Do not promise irreversible deletion until backups, replicas, logs and derived stores are covered by an approved policy.

## 21. Audit events

Audit events should record:
- Actor and role context.
- Tenant context.
- Action.
- Resource type and UUID.
- Before/after digest or approved field diff.
- Reason code.
- Request/correlation ID.
- Timestamp.
- Source IP/device metadata only where lawful and necessary.

High-impact actions:
- Claim acceptance/rejection.
- Incident publication.
- Campaign merge/split.
- Indicator status change.
- Evidence access/export.
- Tenant sharing.
- Public projection change.
- Correction/withdrawal.
- Privileged graph export.

Append-only application permissions are useful but do not guarantee immutability against privileged database compromise. Consider external tamper-evident export or protected audit storage for critical records.

## 22. Test strategy

### 22.1 Data integrity tests

- Every core relationship has valid foreign keys.
- Invalid endpoint types cannot be linked.
- Duplicate active relationships are prevented.
- Threat/public IDs are unique and concurrency-safe.
- State transitions follow the workflow.
- Superseded analysis outputs remain retrievable to authorized reviewers.
- Claim and relationship provenance is present where required.

### 22.2 Authorization tests

- Anonymous users see only approved public projections.
- A reporter cannot read another reporter's private evidence.
- Tenant A cannot access Tenant B records or graph edges.
- A tenant cannot infer hidden node existence from graph counts.
- Public search excludes private and restricted records.
- Review-only claims and notes are not exposed to ordinary users.
- Signed evidence URLs expire and cannot bypass resource authorization beyond their lifetime.

### 22.3 Publication tests

- Unreviewed claims cannot be published.
- Material edits invalidate prior approval.
- Redacted fields remain absent from public responses.
- Disputed/withdrawn status propagates to public projection.
- Private enterprise data cannot be published without an approved process.

### 22.4 Provenance tests

- Every public factual summary has a traceable source or approved reviewer basis.
- Model-derived relationships preserve model/version/input digest.
- Source withdrawal or correction can be traced to derived records.
- Evidence transformations create new artifacts and preserve lineage.

### 22.5 Graph tests

- Depth and node limits are enforced.
- Cycles do not cause unbounded traversal.
- Tenant filters apply at every hop.
- Rejected relationships are excluded from accepted graph views.
- Candidate links are visibly distinct from accepted links.

## 23. Implementation sequence

### TI-0 — Canonical vocabulary and governance
- Approve definitions and taxonomy.
- Approve claim and relationship status semantics.
- Define public/private/restricted data classes.
- Define source trust and reuse policy.

### TI-1 — Relational foundation
- Implement source registry and source items.
- Implement report, evidence and observation links.
- Implement threat, incident, indicator and campaign entities.
- Implement explicit relationship tables and constraints.

### TI-2 — Provenance and review
- Implement claims and evidence/source links.
- Implement relationship review lifecycle.
- Implement audit events and version snapshots.
- Implement correction and appeal linkage.

### TI-3 — Public projection
- Implement sanitized read models.
- Add publication approval and version binding.
- Add public search and safe graph endpoints.
- Add privacy regression tests.

### TI-4 — Enterprise isolation
- Add tenant-scoped intelligence records.
- Add composite tenant integrity constraints.
- Add RLS and backend authorization tests.
- Verify graph/search isolation.

### TI-5 — Analytics and evolution
- Add model-suggested relationships.
- Add analyst graph visualization read model.
- Measure query performance.
- Consider specialized search/graph infrastructure only if justified.

## 24. What You Must Do

### Phase A — Agree on the vocabulary

1. Review the definitions of report, observation, claim, incident, threat, indicator and campaign.
2. Confirm status meanings and who can transition each state.
3. Confirm the difference between candidate, corroborated and verified.
4. Confirm the public/private/restricted data classification.
5. Approve the source trust and permitted-use register.

**Expected output:** A signed-off domain glossary and lifecycle matrix.

### Phase B — Reconcile the database

1. Compare this model against Database Design V2.0.
2. Compare all entities and relationships with Document 13 physical SQL.
3. Remove any polymorphic relationship that lacks enforceable integrity.
4. Add explicit provenance link tables.
5. Add tenant composite constraints and indexes.
6. Confirm evidence metadata and Supabase Storage policies.

**Expected output:** Reconciled ERD, table inventory and migration backlog.

### Phase C — Build provenance first

1. Implement source registry.
2. Implement source items and content digests.
3. Implement evidence metadata and restricted object storage.
4. Implement observations and claims.
5. Implement claim-to-evidence and claim-to-source links.
6. Add audit records for material changes.

**Expected output:** A traceable evidence-to-claim chain.

### Phase D — Add the intelligence graph

1. Implement threat, incident, indicator and campaign records.
2. Implement typed relationship tables.
3. Implement candidate/accepted/rejected states.
4. Add reviewer workflows for relationship decisions.
5. Build bounded, authorization-aware graph queries.
6. Add tests for cycles, hidden nodes and tenant boundaries.

**Expected output:** A relational intelligence graph with auditable relationships.

### Phase E — Publish safely

1. Create separate public projection models.
2. Implement human approval bound to a specific version.
3. Add privacy redaction and publication tests.
4. Add correction, dispute and withdrawal flows.
5. Verify that public APIs never return internal canonical records.

**Expected output:** Safe public intelligence views with traceable provenance.

### Immediate first task

Create the **domain glossary and relationship matrix** before writing more SQL. If the team disagrees about what a report, claim, incident or threat means, the database will encode that confusion permanently.

## 25. Open decisions

- Final public identifier prefixes and enumeration policy.
- Exact source trust tiers and review cadence.
- Exact definition and evidence threshold for “verified intelligence”.
- Which claim types require dual review.
- Retention periods for source snapshots and evidence.
- Whether private indicators are encrypted at field level or stored in a separate restricted table.
- Whether cross-tenant aggregate analytics will ever be allowed.
- Public graph depth and node-count limits.
- Whether external tamper-evident audit export is required for pilot.
- Whether a graph/search product is justified after measuring PostgreSQL performance.

## 26. Status and limitations

**Status: Draft threat-intelligence data model and provenance specification v1.0.**

This document defines the logical model and implementation requirements. It does not prove that the schema exists, that provenance is complete, that RLS policies are correct, or that public projections are safe. No SQL migrations, graph queries, search indexes, storage policies or authorization tests have been executed as part of creating this document.

All status labels, source trust tiers, retention rules and publication thresholds require product, security, privacy and operational approval before production use.

---

**Next:** Document 17 — Simulation Engine Architecture and Live Event Tracking Specification, covering safe synthetic scenarios, authoritative server-side event generation, node identity/state tracking, WebSocket delivery, replay, metrics and enterprise isolation.
