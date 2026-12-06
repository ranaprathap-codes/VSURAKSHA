# V**SURAKSHA** — Workflow and State-Machine Specification

**Document ID:** VS-WF-006  
**Version:** 1.0  
**Status:** Proposed baseline — implementation and testing pending  
**Product:** V**SURAKSHA**  
**Architecture:** Next.js (JavaScript only), FastAPI, PostgreSQL/Supabase, Supabase Auth, Supabase Storage  
**Launch model:** Controlled pilot  
**Development model:** Solo developer initially

---

# 1. Purpose

This document defines the operational workflows and state machines for V**SURAKSHA**.

It explains how users, moderators, security analysts, AI services, organizations and assessment reviewers interact with the platform.

It establishes:

- Workflow entry conditions.
- Valid states.
- Allowed transitions.
- Responsible actors.
- Authorization requirements.
- Validation rules.
- Notifications.
- Audit events.
- Failure and recovery behavior.
- Acceptance criteria.

The objective is to prevent inconsistent records, unauthorized state changes, accidental publication, duplicate rewards, incorrect certification and incomplete workflows.

# 2. Global workflow principles

All modules must follow these rules.

## 2.1 State transition control

A resource cannot jump arbitrarily between states.

Example:

A report cannot move directly from `submitted` to `verified` without the required review process.

## 2.2 Backend-controlled transitions

The backend must validate every transition.

The frontend may display available actions, but it must never be trusted to enforce workflow permissions.

## 2.3 Auditability

Every important transition must record:

- Resource ID.
- Previous state.
- New state.
- Actor.
- Timestamp.
- Reason or decision.
- Request or correlation ID.
- Relevant evidence references.

## 2.4 Concurrency protection

Two moderators must not accidentally overwrite each other's decisions.

Use appropriate database transactions, optimistic concurrency checks or row locking for sensitive transitions.

## 2.5 Idempotency

Repeated requests must not create duplicate:
- Reports.
- Quiz rewards.
- Assessment results.
- Certification records.
- Invitations.
- Authority referrals.

## 2.6 AI and human responsibility

AI may:
- Classify.
- Summarize.
- Detect similarities.
- Recommend severity.
- Suggest relationships.
- Prioritize review.

AI cannot independently:
- Verify an important public allegation.
- Decide guilt.
- Publish sensitive intelligence.
- Approve a vulnerability disclosure.
- Issue a certification.

# 3. Global workflow architecture

```mermaid
flowchart TD
    A[User or Organization Action] --> B[Authentication]
    B --> C[Authorization]
    C --> D[Input Validation]
    D --> E[Application Workflow]
    E --> F[Database Transaction]
    F --> G[Audit Event]
    G --> H[Background Processing if Required]
    H --> I[Notification or Next Workflow]
    I --> J[User or Reviewer Action]
```

Every workflow must preserve its own domain state. Do not create one generic status field for unrelated resources.

# 4. Workflow 01 — User registration and onboarding

## 4.1 Purpose

Register users and establish their identity, profile and initial permissions.

## 4.2 States

```text
registered
   |
   v
email_verification_pending
   |
   v
active
   |
   +----> restricted
   |
   +----> suspended
   |
   +----> closed
```

Additional states such as `deletion_pending` may be needed for account closure and data-retention workflows.

## 4.3 Workflow

1. User opens registration.
2. User provides required information.
3. Backend validates the request.
4. Supabase Auth creates the identity.
5. Verification message is sent.
6. User verifies email.
7. Profile record is initialized.
8. Default user permissions are assigned.
9. User completes optional onboarding.
10. User can access permitted platform features.

## 4.4 Rules

- Never accept client-supplied administrative roles.
- Never allow users to assign themselves moderator or assessment-reviewer permissions.
- Do not collect unnecessary personal information.
- Rate-limit registration and verification requests.
- Log account restriction and suspension actions.
- Account closure must follow an approved retention and deletion policy.

## 4.5 Acceptance criteria

- Duplicate registration is handled safely.
- Unverified accounts cannot access restricted features.
- A user cannot escalate privileges by changing browser requests.
- Account restrictions take effect on subsequent authorized operations.

# 5. Workflow 02 — Community report submission

## 5.1 Purpose

Allow users to report suspected scams, cyber incidents and emerging threats.

A report is an observation or allegation. It is not automatically a verified incident.

## 5.2 Report states

```text
draft
  |
  v
submitted
  |
  v
ai_analysis_pending
  |
  v
under_review
  |
  +----> more_information_required
  |                |
  |                v
  |          under_review
  |
  +----> accepted_for_publication
  |
  +----> rejected
  |
  +----> duplicate
  |
  +----> restricted
  |
  v
published
  |
  v
resolved
  |
  v
archived
```

A published report may also enter `correction_pending` if a credible challenge or correction request is received.

## 5.3 Submission workflow

1. User selects report category.
2. User enters the incident description.
3. User supplies optional supporting evidence.
4. User confirms that they are authorized to submit the information.
5. Backend validates input.
6. Evidence is stored in private Supabase Storage.
7. Evidence metadata is committed.
8. Report record is created.
9. Unique report ID is generated.
10. Report status becomes `submitted`.
11. Audit event is created.
12. AI analysis job is scheduled.

## 5.4 Required report fields

- Report ID.
- Reporter ID or approved anonymous submission reference.
- Category.
- Description.
- Approximate occurrence date, if known.
- Affected service or platform, if known.
- Evidence references.
- Consent and privacy flags.
- Submission timestamp.
- Current status.

Do not require users to provide passwords, OTPs, payment PINs or other authentication secrets.

## 5.5 AI analysis workflow

The AI service receives only authorized, validated input.

It may generate:

- Suggested category.
- Threat indicators.
- Summary.
- Potential duplicate matches.
- Similarity score.
- Preliminary severity.
- Confidence estimate.
- Recommended review priority.

The output is stored separately from the original report.

AI analysis must never overwrite the original user submission.

## 5.6 Human review

The reviewer checks:

- Report completeness.
- Evidence relevance.
- Potential duplicate reports.
- Source credibility.
- Personal information exposure.
- Potential defamation or misattribution.
- Whether publication creates security risk.

Available decisions:

- Accept for publication.
- Request more information.
- Reject.
- Mark as duplicate.
- Restrict pending investigation.

Every decision requires an actor and reason.

## 5.7 Duplicate handling

A duplicate report must not automatically be deleted.

Instead:
1. Identify the likely existing report or incident.
2. Record the relationship.
3. Preserve original provenance.
4. Link the new report to the relevant threat or incident.
5. Prevent duplicate public alerts where appropriate.

## 5.8 Acceptance criteria

- Every report receives a unique ID.
- AI analysis does not modify the original submission.
- No important report is publicly verified solely by AI.
- Evidence remains private unless publication is explicitly approved.
- Every moderation decision is auditable.

# 6. Workflow 03 — Threat, incident and campaign management

These are separate domain objects.

## 6.1 Threat

Represents a threat pattern or intelligence concept.

Example: A phishing campaign impersonating a payment provider.

Suggested lifecycle:

```text
proposed
   |
   v
under_analysis
   |
   +----> active
   |
   +----> rejected
   |
   v
monitoring
   |
   v
inactive
   |
   v
archived
```

## 6.2 Incident

Represents a specific occurrence or event.

Suggested lifecycle:

```text
reported
   |
   v
triaging
   |
   +----> confirmed
   |
   +----> unconfirmed
   |
   +----> false_positive
   |
   v
responding
   |
   v
contained
   |
   v
resolved
   |
   v
archived
```

Not every incident will pass through every state.

## 6.3 Campaign

Represents a collection of related incidents or threat activity.

Suggested lifecycle:

```text
candidate
   |
   v
under_analysis
   |
   +----> active
   |
   +----> rejected
   |
   v
monitoring
   |
   v
closed
   |
   v
archived
```

## 6.4 Correlation workflow

1. AI identifies potentially related reports.
2. System calculates similarity and extracts shared indicators.
3. Candidate relationships are created.
4. Analyst reviews the evidence.
5. Analyst accepts or rejects the relationship.
6. Confirmed relationships are recorded.
7. Relevant threat or campaign summaries are updated.
8. Public alerts are considered separately through publication review.

A high similarity score does not prove that two events share the same attacker or campaign.

## 6.5 Threat Intelligence Record

Use a stable threat identifier:

`VS-000001`

The identifier is a human-readable reference, not a substitute for the database UUID.

The Threat Intelligence Record connects:
- Reports.
- Threats.
- Incidents.
- Campaigns.
- AI analysis.
- Evidence provenance.
- Review decisions.
- Awareness content.
- Educational simulations.
- Enterprise defensive scenarios.
- Assessment findings.

Each module must retain its own access controls and lifecycle.

# 7. Workflow 04 — AI intelligence processing

## 7.1 Processing states

```text
queued
  |
  v
processing
  |
  +----> completed
  |
  +----> failed
  |
  +----> retry_scheduled
  |
  +----> cancelled
```

## 7.2 Processing stages

1. Input retrieval.
2. Source and permission validation.
3. Normalization.
4. Text extraction.
5. Classification.
6. Indicator extraction.
7. Similarity analysis.
8. Duplicate detection.
9. Threat correlation.
10. Confidence and severity estimation.
11. Result validation.
12. Result persistence.
13. Human review scheduling.

## 7.3 Failure handling

- Retry transient failures with bounded retries.
- Do not retry invalid or unauthorized inputs indefinitely.
- Use idempotency keys.
- Record model and prompt versions.
- Record processing timestamps.
- Preserve failed job details without exposing sensitive data.
- Provide a controlled manual-review path.

## 7.4 AI result fields

Suggested fields:

- Analysis ID.
- Source resource ID.
- Model/provider identifier.
- Model version.
- Prompt or pipeline version.
- Classification.
- Confidence.
- Severity.
- Indicators.
- Similarity references.
- Generated summary.
- Source provenance.
- Review status.
- Created timestamp.

Confidence and severity must remain separate.

# 8. Workflow 05 — Human verification and publication

## 8.1 Review states

```text
pending
   |
   v
assigned
   |
   v
in_review
   |
   +----> more_information_required
   |
   +----> approved
   |
   +----> rejected
   |
   +----> escalated
```

## 8.2 Review procedure

1. Create review case.
2. Assign eligible reviewer.
3. Check conflicts of interest.
4. Inspect report and evidence.
5. Examine AI suggestions.
6. Verify relevant sources.
7. Record findings.
8. Select a decision.
9. Record reason and evidence references.
10. Update the relevant resource lifecycle.
11. Notify relevant parties.

## 8.3 Publication workflow

Approval for review and approval for public publication are separate decisions.

Before publication:
- Check personal data.
- Remove victim-identifying information.
- Remove authentication secrets.
- Remove active malicious links or unsafe technical details.
- Confirm source attribution.
- Confirm publication status.
- Record the publication decision.

A report may be accepted for internal intelligence without being suitable for public publication.

## 8.4 Appeals and corrections

Users may request a review of a decision through a defined process.

Appeal states:

```text
submitted
   |
   v
pending_review
   |
   +----> upheld
   |
   +----> overturned
   |
   +----> more_information_required
   |
   v
closed
```

An appeal should be reviewed by an appropriately independent person where practical.

# 9. Workflow 06 — Private vulnerability disclosure

Vulnerability disclosure must remain separate from ordinary community reporting.

## 9.1 States

```text
submitted
   |
   v
received
   |
   v
triaging
   |
   +----> needs_information
   |
   +----> accepted
   |
   +----> rejected
   |
   v
assigned
   |
   v
organization_notified
   |
   v
remediation_in_progress
   |
   v
ready_for_retest
   |
   v
retested
   |
   +----> remediation_required
   |
   +----> resolved
   |
   v
disclosure_review
   |
   +----> approved_for_publication
   |
   +----> remain_private
   |
   v
closed
```

## 9.2 Workflow rules

- Submissions are private by default.
- Only assigned reviewers can access restricted evidence.
- Verify authorization and scope before testing.
- Avoid executing untrusted proof-of-concept material.
- Communicate through approved channels.
- Track remediation and retesting.
- Publication requires a separate decision.
- Do not expose unpatched vulnerability details.

## 9.3 Acceptance criteria

- Disclosure evidence is not visible in public report endpoints.
- Organization access is limited to its assigned disclosure.
- Researcher identity is protected according to policy.
- Every disclosure communication is auditable.
- Publication cannot occur without approval.

# 10. Workflow 07 — Awareness articles and quizzes

## 10.1 Article states

```text
draft
  |
  v
editorial_review
  |
  +----> revision_required
  |
  +----> approved
  |
  v
published
  |
  v
updated
  |
  v
archived
```

## 10.2 Quiz workflow

1. User opens a published article.
2. User reads the educational material.
3. User selects the quiz.
4. Backend verifies article and quiz availability.
5. Backend creates an attempt.
6. Questions are selected and randomized.
7. User submits answers.
8. Backend validates the attempt.
9. Answers are evaluated.
10. Result is recorded.
11. Explanations are displayed.
12. Reward eligibility is evaluated.
13. Token ledger entry is created if eligible.
14. Badge eligibility is recalculated.

## 10.3 Quiz policy

Initial standard configuration:

- Five questions per standard article.
- Four correct answers required.
- Passing threshold: 80%.
- Randomized question order and, where appropriate, question selection.
- Explanations after submission.
- One reward per eligible successful attempt under the applicable policy.

Do not reward article clicks, likes or opening a page alone.

## 10.4 Attempt states

```text
created
  |
  v
in_progress
  |
  +----> submitted
  |         |
  |         v
  |      evaluated
  |         |
  |         +----> passed
  |         |
  |         +----> failed
  |
  +----> expired
  |
  +----> abandoned
```

## 10.5 Reward controls

- Award tokens through an append-oriented token ledger.
- Enforce unique reward references.
- Prevent duplicate reward processing.
- Validate attempt ownership.
- Validate quiz version and pass threshold.
- Apply attempt limits and abuse controls.
- Keep awareness tokens separate from security research reputation.

A client must never be allowed to directly submit an arbitrary token amount.

## 10.6 Badge workflow

Badge eligibility is calculated from validated activity.

Examples:
- First successful quiz.
- Five successful quizzes.
- Seven-day learning streak.
- Twenty successful quizzes.

Badge thresholds are provisional and require calibration.

Badge awards must be idempotent.

# 11. Workflow 08 — Leaderboards and rewards

## 11.1 Separate leaderboards

Maintain two distinct leaderboards:

**Awareness leaderboard**
- Measures validated learning participation.
- Uses earned awareness tokens.
- Has a defined weekly period.

**Security contributor leaderboard**
- Measures approved contributions.
- Uses research reputation or another governed scoring system.
- Requires quality review.

Quiz activity must not automatically increase security research reputation.

## 11.2 Weekly leaderboard workflow

1. Define leaderboard period.
2. Collect eligible ledger entries.
3. Exclude reversed or invalid entries.
4. Calculate standings.
5. Apply anti-abuse checks.
6. Freeze the period snapshot.
7. Review suspicious results.
8. Approve eligible winners.
9. Notify winners.
10. Initiate reward fulfillment.

## 11.3 Reward states

```text
eligible
   |
   v
pending_review
   |
   +----> disqualified
   |
   v
approved
   |
   v
fulfillment_pending
   |
   v
fulfilled
```

Rewards must be subject to published terms, budget limits, eligibility and fraud controls.

# 12. Workflow 09 — Public educational simulations

## 12.1 Purpose

Teach users how to recognize common scams using safe fictional simulations.

Examples:
- Fake customer-support conversation.
- Suspicious payment request.
- Phishing-style message.
- Impersonation scenario.
- Fake delivery notification.

## 12.2 Workflow

1. User selects a simulation.
2. System loads an approved fictional scenario.
3. User examines the scenario.
4. User identifies suspicious indicators.
5. User chooses a safe action.
6. System evaluates responses.
7. User receives feedback.
8. Learning progress is recorded.
9. Eligible rewards are issued under the applicable policy.

## 12.3 Simulation states

```text
available
   |
   v
started
   |
   +----> completed
   |
   +----> abandoned
   |
   +----> expired
```

## 12.4 Safety requirements

- Use fictional identities and payment information.
- Do not use real victim credentials.
- Do not provide live malicious links.
- Do not initiate real payments.
- Do not collect OTPs or passwords.
- Do not execute malware.
- Clearly label simulations as educational.

# 13. Workflow 10 — Enterprise defensive simulations

This workflow tests detection performance in an authorized and controlled environment.

## 13.1 Workflow

1. Organization is registered and verified.
2. Organization administrator authorizes the test.
3. Assessment scope is defined.
4. Organization selects approved scenarios.
5. Synthetic test dataset is generated or selected.
6. Authorized detection component processes the scenarios.
7. Metrics are captured.
8. Results are validated.
9. Private dashboard is updated.
10. Recommendations are generated.
11. Organization remediates weaknesses.
12. Retest is performed.

## 13.2 Simulation states

```text
draft
   |
   v
authorized
   |
   v
scheduled
   |
   v
running
   |
   +----> failed
   |
   +----> cancelled
   |
   v
results_pending_validation
   |
   v
completed
   |
   v
reviewed
   |
   v
archived
```

## 13.3 Metrics

- Precision.
- Recall.
- Detection rate.
- False-positive rate.
- False-negative rate.
- Response latency.
- Scenario coverage.
- Reliability.
- Robustness.

Metrics must include definitions and denominator rules.

## 13.4 Privacy

- Results remain private to the organization and authorized reviewers.
- Other organizations cannot access results.
- Public display requires explicit consent.
- Synthetic scenarios must not contain confidential customer data.

# 14. Workflow 11 — Organization registration and membership

## 14.1 Organization states

```text
draft
   |
   v
submitted
   |
   v
verification_pending
   |
   +----> more_information_required
   |
   +----> verified
   |
   +----> rejected
   |
   v
active
   |
   +----> suspended
   |
   v
closed
```

## 14.2 Membership states

```text
invited
   |
   v
accepted
   |
   v
active
   |
   +----> suspended
   |
   +----> revoked
```

## 14.3 Rules

- Only authorized organization administrators manage membership.
- Invitations must expire.
- Membership permissions must be explicit.
- Revoked users must lose access.
- Organization verification must not be confused with security certification.

# 15. Workflow 12 — Suraksha Assurance assessment

This is the formal workflow for independent assessment.

## 15.1 Assessment states

```text
draft
   |
   v
authorization_pending
   |
   v
scope_review
   |
   +----> scope_revision_required
   |
   v
approved_for_execution
   |
   v
agent_setup
   |
   v
agent_verified
   |
   v
assessment_scheduled
   |
   v
running
   |
   +----> execution_failed
   |
   +----> suspended
   |
   v
results_validation
   |
   v
scoring
   |
   v
review_pending
   |
   +----> remediation_required
   |              |
   |              v
   |           retest
   |              |
   |              v
   |         results_validation
   |
   +----> decision_pending
   |
   v
completed
```

The final certification decision is a separate workflow and must not be represented merely by an assessment status.

## 15.2 Assessment workflow

1. Organization registers for assessment.
2. Organization identity and authority are verified.
3. Assessment profile is selected.
4. Scope and product version are documented.
5. Assessment criteria are agreed.
6. Required scenarios are selected.
7. Organization authorizes execution.
8. Company-hosted agent is provisioned.
9. Agent identity is verified.
10. Agent receives approved assessment packages.
11. Synthetic scenarios are executed locally.
12. Approved result data is returned.
13. Result integrity and replay protections are checked.
14. Metrics are calculated.
15. V-SEC Score is generated.
16. Confidential report is produced.
17. Assessment reviewers inspect the evidence.
18. Remediation is requested or the case proceeds to certification review.
19. Retest occurs when required.
20. Assessment record is finalized.

## 15.3 Assessment profile

Different industries require different profiles.

Examples:
- Banking and financial services.
- Payment applications.
- Fintech platforms.
- E-commerce.
- SaaS applications.

The profile determines:
- Applicable criteria.
- Scenario coverage.
- Metric definitions.
- Required evidence.
- Minimum thresholds.
- Critical failure conditions.

Do not use one unmodified score methodology for every industry.

# 16. Workflow 13 — Assessment agent lifecycle

## 16.1 Agent states

```text
provisioned
   |
   v
registration_pending
   |
   v
active
   |
   +----> restricted
   |
   +----> update_required
   |
   +----> suspended
   |
   +----> revoked
```

## 16.2 Agent onboarding

1. Organization receives an agent enrollment package.
2. Agent generates or receives an approved unique identity.
3. Agent establishes authenticated outbound connectivity.
4. Server validates the agent identity.
5. Agent is linked to the authorized organization and assessment.
6. Agent receives only permitted capabilities.
7. Registration event is audited.

## 16.3 Primary transport

Use authenticated outbound connection with mTLS.

Requirements:
- Unique agent identity.
- Certificate lifecycle.
- Approved server identity.
- Restricted destinations.
- Authenticated package delivery.
- Integrity-protected result submission.

## 16.4 Offline fallback

For restricted environments:

1. Server generates a signed package.
2. Authorized organization downloads it.
3. Agent verifies the signature.
4. Agent validates scope and expiry.
5. Agent executes approved synthetic scenarios.
6. Agent creates a signed result package.
7. Authorized user uploads the result.
8. Server verifies signature, identity and replay controls.

## 16.5 Revocation

An agent must be revocable when:
- Credentials are compromised.
- The organization requests deactivation.
- The agent is tampered with.
- The assessment authorization expires.
- An unauthorized execution is detected.

Revocation must prevent further assessment operations.

# 17. Workflow 14 — V-SEC scoring

## 17.1 Scoring inputs

The initial provisional score dimensions:

| Dimension | Weight |
|---|---:|
| Scam and fraud detection | 25% |
| Phishing and impersonation detection | 20% |
| Account security and takeover detection | 15% |
| Transaction risk detection | 15% |
| Response and alert effectiveness | 15% |
| Reliability and false-positive control | 10% |
| **Total** | **100%** |

These weights are provisional. Industry experts must calibrate the methodology before formal certification.

## 17.2 Scoring workflow

1. Confirm assessment scope.
2. Confirm required scenario coverage.
3. Validate test execution.
4. Validate result integrity.
5. Calculate individual metrics.
6. Normalize applicable metrics.
7. Apply approved methodology version.
8. Calculate weighted score.
9. Evaluate mandatory criteria.
10. Generate score snapshot.
11. Submit for human review.

## 17.3 Score interpretation

Provisional bands:

| Score | Interpretation |
|---|---|
| 9.0–10.0 | Excellent test performance |
| 8.0–8.9 | Strong |
| 7.0–7.9 | Good |
| 5.0–6.9 | Improvement required |
| Below 5.0 | Significant weaknesses |

A score describes performance within the assessed scope and methodology. It does not prove that an organization is secure against every attack.

## 17.4 Versioning

Every score must preserve:
- Methodology version.
- Assessment profile.
- Scope.
- Product version.
- Scenario suite version.
- Metrics.
- Calculation version.
- Review decision.

Never silently recalculate an old score using a newer methodology.

# 18. Workflow 15 — Certification decision

Assessment completion and certification are separate.

## 18.1 Certification states

```text
not_eligible
   |
   v
eligible_for_review
   |
   v
independent_review
   |
   +----> additional_evidence_required
   |
   +----> rejected
   |
   v
approved
   |
   v
issued
   |
   +----> suspended
   |
   +----> revoked
   |
   v
expired
```

A rejected or expired certification may require a new assessment or reassessment before approval.

## 18.2 Eligibility criteria

An organization must:

- Have verified identity and authorization.
- Complete the defined assessment scope.
- Complete required scenarios.
- Meet minimum performance thresholds.
- Meet mandatory security requirements.
- Resolve certification-blocking findings.
- Complete required retests.
- Pass independent review.

## 18.3 Approval governance

- AI may calculate scores and recommend outcomes.
- Assessment reviewers examine the evidence.
- Independent cybersecurity experts provide oversight.
- Approval follows a documented decision process.
- Conflicts of interest must be declared and handled.
- Every approval or rejection must have recorded reasons.

The exact reviewer quorum remains a governance decision and must be finalized before certification is offered.

## 18.4 Certification record

A certificate must include:

- Unique certification ID.
- Organization.
- Assessed product.
- Scope.
- Product version or assessed release.
- Assessment date.
- Issue date.
- Expiry date.
- Validity status.
- Verification URL.
- Applicable methodology reference.

The public badge must not imply universal security or guarantee against cyberattacks.

# 19. Workflow 16 — Publication consent and withdrawal

## 19.1 Consent states

```text
not_requested
   |
   v
requested
   |
   +----> declined
   |
   v
granted
   |
   v
published
   |
   +----> withdrawal_requested
   |
   v
withdrawn
```

## 19.2 Rules

- Consent must identify exactly what may be published.
- Consent must be recorded by an authorized organizational representative.
- A score must not be public without explicit consent.
- Non-participation must not be displayed as zero.
- Withdrawal must trigger a controlled review and update process.
- Existing legal or audit retention obligations must be handled separately.

## 19.3 Public verification

The public verification page may show approved information such as:
- Organization/product.
- Certification ID.
- Scope.
- Issue date.
- Expiry date.
- Current validity status.
- Approved high-level summary.

Never publish confidential evidence or exploitable weaknesses.

# 20. Workflow 17 — Notifications

Notifications are generated by workflow events.

Examples:
- Report submitted.
- More information requested.
- Report published.
- Appeal decision made.
- Quiz evaluated.
- Badge awarded.
- Reward approved.
- Organization invitation received.
- Assessment scheduled.
- Assessment results available.
- Retest requested.
- Certification issued or revoked.

## 20.1 Notification states

```text
pending
   |
   v
queued
   |
   v
sent
   |
   +----> failed
   |
   +----> retried
```

Rules:
- Do not include confidential evidence in email notifications.
- Link to an authenticated page.
- Use idempotency keys.
- Apply retry limits.
- Record delivery status.
- Respect user notification preferences.

# 21. Workflow 18 — Audit events and transactional outbox

## 21.1 Audit workflow

Sensitive state changes must generate audit events.

Audit records should capture:
- Actor.
- Action.
- Resource.
- Previous state.
- New state.
- Reason.
- Timestamp.
- Request ID.
- Outcome.

## 21.2 Transactional outbox

For operations that must trigger background jobs or notifications:

1. Update domain state.
2. Insert audit event.
3. Insert outbox event.
4. Commit all three in one database transaction.
5. Worker reads pending outbox records.
6. Worker processes the event.
7. Worker marks delivery or schedules retry.

This prevents a successful database operation from silently losing its required follow-up event.

## 21.3 Outbox states

```text
pending
   |
   v
processing
   |
   +----> delivered
   |
   +----> retry_scheduled
   |
   +----> dead_letter
```

Workers must process events idempotently.

# 22. Workflow 19 — Corrections, disputes and appeals

Any important public intelligence record must support a correction process.

## 22.1 Correction workflow

1. User or authorized party submits a correction request.
2. Request is recorded.
3. Eligible reviewer is assigned.
4. Evidence is evaluated.
5. Decision is recorded.
6. Original record history is preserved.
7. Corrected information is published if approved.
8. Relevant users are notified.

## 22.2 Rules

- Do not silently erase the history of a material decision.
- Do not expose private information through correction responses.
- Do not allow a subject organization to control unrelated independent findings.
- Provide a documented escalation process for serious disputes.

# 23. Workflow implementation architecture

Each workflow should be implemented using a consistent application-service structure.

Example:

```text
backend/
  app/
    modules/
      reports/
        models.py
        schemas.py
        repository.py
        service.py
        routes.py
        policies.py
        transitions.py
        events.py
        tests/
      assurance/
        models.py
        schemas.py
        repository.py
        service.py
        routes.py
        policies.py
        transitions.py
        events.py
        tests/
```

Each module should own its domain rules.

A transition function should:
1. Load the current resource.
2. Verify the current state.
3. Verify the actor.
4. Verify authorization.
5. Validate transition-specific data.
6. Apply the transition transactionally.
7. Create audit and outbox events.
8. Return the updated resource.

Use explicit transition functions rather than allowing arbitrary updates to a `status` field.

# 24. State transition testing

For every state machine, test:

- Valid transition.
- Invalid transition.
- Unauthorized transition.
- Duplicate request.
- Concurrent transition.
- Missing required evidence.
- Expired authorization.
- Failure during transaction.
- Audit event creation.
- Notification or outbox creation.
- Recovery after worker failure.

Example report test cases:

| Test | Expected outcome |
|---|---|
| Submit valid report | `submitted` |
| Submit invalid report | Validation error |
| AI completes analysis | Analysis result saved |
| AI fails | Job enters retry/failure path |
| Unauthorized user approves report | Denied |
| Reviewer requests more information | State changes correctly |
| Duplicate report found | Relationship recorded |
| Publish without approval | Denied |
| Repeat token reward event | No duplicate reward |

# 25. Recommended implementation order

Build workflows in dependency order.

**Phase 1 — Identity**
- Registration.
- Authentication.
- Roles.
- Organization membership.

**Phase 2 — Public reporting**
- Report submission.
- Evidence lifecycle.
- AI analysis.
- Moderation.
- Publication.

**Phase 3 — Intelligence**
- Threat records.
- Incidents.
- Campaigns.
- Correlation.
- Provenance.

**Phase 4 — Awareness**
- Articles.
- Quizzes.
- Attempts.
- Token ledger.
- Badges.
- Leaderboards.

**Phase 5 — Enterprise**
- Organization registration.
- Tenant isolation.
- Internal incidents.
- Defensive simulations.

**Phase 6 — Assurance**
- Assessment registration.
- Scope approval.
- Agent lifecycle.
- Synthetic scenarios.
- Metrics.
- Scoring.
- Independent review.
- Certification and publication consent.

**Phase 7 — Operational readiness**
- Audit and outbox.
- Notifications.
- Appeals.
- Corrections.
- Monitoring.
- Backup and recovery.

# 26. Unresolved implementation decisions

The following require explicit resolution before production:

1. Final state names and transition rules for every resource.
2. Whether reports can be submitted anonymously and under what safeguards.
3. Moderator assignment and escalation rules.
4. Review quorum for high-impact public alerts.
5. Exact quiz attempt limits and cooldowns.
6. Reward budget, eligibility and anti-abuse thresholds.
7. Contributor reputation methodology.
8. Organization verification procedure.
9. Assessment reviewer quorum.
10. Industry-specific V-SEC methodology.
11. Certification validity period and renewal process.
12. Appeal deadlines and escalation.
13. Data retention and deletion behavior.
14. Notification delivery providers.
15. Operational incident-response ownership.

These must not be silently converted into assumptions.

# 27. Acceptance criteria

- [ ] Each major resource has its own state machine.
- [ ] Backend controls all important state transitions.
- [ ] Invalid transitions are rejected.
- [ ] Sensitive transitions require correct permissions.
- [ ] Important transitions generate audit events.
- [ ] Background processing uses retry and idempotency controls.
- [ ] Report, threat, incident and campaign lifecycles remain separate.
- [ ] AI and human review responsibilities are separated.
- [ ] Private vulnerability disclosures remain private.
- [ ] Awareness rewards cannot be duplicated.
- [ ] Enterprise simulations enforce tenant isolation.
- [ ] Assessment and certification are separate workflows.
- [ ] Publication consent is explicit and auditable.
- [ ] Certification approval follows independent governance.
- [ ] Automated transition tests are implemented and passing.

---

# 28. What You Must Do

## Task 1 — Save this document

Save the complete document as:

`docs/06-workflow-and-state-machines.md`

## Task 2 — Create the workflow inventory

Create:

`docs/workflow-inventory.md`

List every workflow, its owning module, main resource, state machine and responsible role.

## Task 3 — Create a state-machine test plan

Create:

`tests/workflows/WORKFLOW-TEST-PLAN.md`

Begin with:
- Report submission.
- Report moderation.
- AI analysis.
- Quiz reward.
- Enterprise tenant access.
- Assessment and certification.

## Task 4 — Identify implementation dependencies

Make sure the following documents are available:

- Product vision and requirements.
- API contract.
- Database design V2.0.
- Security and authorization specification.
- Workflow and state-machine specification.

Reconcile naming differences between the API, database and workflow documents before implementation.

## Task 5 — Do not implement all workflows at once

Start with identity, organization membership and report submission. These are foundational dependencies for most other modules.

## Task 6 — Record progress honestly

For each workflow, track:
- Designed.
- Implemented.
- Unit tested.
- Integration tested.
- Security tested.
- Accepted.

A documented workflow is not an implemented workflow.

---

# 29. Final status

**Document 06 status: Proposed workflow and state-machine baseline.**

The workflows are defined at a product and application-design level. They have not yet been implemented, executed or validated against a running database or API.

**Next document: Document 07 — Functional Requirements and MVP Scope Specification.**