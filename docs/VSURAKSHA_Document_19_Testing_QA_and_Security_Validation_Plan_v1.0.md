# V**SURAKSHA** — Document 19
## Testing, Quality Assurance and Security Validation Plan

**Document ID:** VS-DOC-19  
**Version:** 1.0  
**Status:** Draft quality and validation specification  
**Prepared:** 7 December 2026  
**Depends on:** Product Vision, Functional Requirements and MVP Scope, System Architecture, Database Design V2.0, Security & Authorization Specification, Workflow and State-Machine Specification, Documents 08–18  
**Next document:** Document 20 — Deployment, DevOps and Pilot Operations Specification

---

## 1. Purpose

This document defines how V**SURAKSHA** will demonstrate that its software behaves correctly, protects users and organizations, preserves data integrity, and is operationally ready for a controlled pilot.

Testing is not a final activity. It is a continuous engineering discipline that begins with requirements and continues through design, implementation, integration, release and operations.

The plan covers:
- Functional correctness.
- Database constraints and migration safety.
- Authentication, authorization and tenant isolation.
- API contracts and compatibility.
- Evidence storage and privacy.
- AI/ML evaluation and human-review boundaries.
- Public learning and enterprise simulations.
- Company-hosted assessment agent.
- Accessibility and responsive behavior.
- Performance, reliability and recovery.
- Security assurance and release gates.
- Pilot acceptance and post-release monitoring.

**Important status rule:** A test plan is not evidence that a test passed. Every result must be recorded with its environment, version, evidence, owner and outcome.

## 2. Quality objectives

V**SURAKSHA** quality objectives are:

1. Correctness: implemented behavior matches approved requirements.
2. Security: users and services can access only authorized resources.
3. Privacy: sensitive data is minimized, protected and disclosed only through approved workflows.
4. Integrity: important records, events, scores and decisions are traceable.
5. Reliability: failures are detected, contained and recovered without inventing success.
6. Usability: users can understand states, actions, limitations and errors.
7. Accessibility: key workflows work for keyboard, assistive technology and varied devices.
8. Performance: response and rendering remain within measured, approved budgets.
9. Explainability: important AI-assisted outputs include evidence, limitations and human review status.
10. Reproducibility: releases and assessment results can be tied to versions and test evidence.

## 3. Quality governance

### 3.1 Roles

For a solo developer, one person may perform several roles, but high-risk decisions should receive independent review before pilot.

| Role | Responsibility |
|---|---|
| Product owner | Requirement acceptance and scope decisions |
| Developer | Implementation and unit/integration tests |
| QA owner | Test plans, execution records, defect verification |
| Security reviewer | Threat model, security tests and release findings |
| Privacy reviewer | Data flows, retention and disclosure review |
| Assessment reviewer | Assessment methodology and result quality |
| Independent expert | Review of high-impact certification and security decisions |
| Pilot organization administrator | Authorization, scope and pilot acceptance |

Where the same person implements and reviews a security-critical feature, record the conflict and obtain independent review before external pilot.

### 3.2 Defect severity

Suggested severity levels:

- **Critical:** unauthorized access, cross-tenant disclosure, remote code execution, material integrity compromise, exposed credentials, or severe safety failure.
- **High:** major security control bypass, private evidence exposure, incorrect certification decision, or core workflow failure with substantial impact.
- **Medium:** important feature failure with workaround; limited data inconsistency; significant usability/accessibility issue.
- **Low:** cosmetic issue, minor text defect or non-critical inconvenience.

Severity and priority are separate. A low-frequency defect can still be critical if its impact is severe.

### 3.3 Defect lifecycle

`New → Triaged → Assigned → In Progress → Fixed → Ready for Retest → Verified → Closed`

Alternative outcomes:
- Rejected with rationale.
- Duplicate with canonical issue link.
- Deferred with owner, risk and target milestone.
- Accepted risk with explicit approval and expiry/review date.

Never close a defect solely because code was changed. Retest the original failure and relevant regression paths.

## 4. Test strategy and layers

### 4.1 Test pyramid

```text
                 +--------------------+
                 | Manual / Pilot UAT |
                 +--------------------+
              +--------------------------+
              | End-to-end / Browser     |
              +--------------------------+
           +--------------------------------+
           | API / Integration / Contract   |
           +--------------------------------+
        +--------------------------------------+
        | Unit / Schema / Database Constraints |
        +--------------------------------------+
```

Build a broad base of fast unit and schema tests, a substantial integration suite, a smaller set of end-to-end tests and focused manual/pilot exercises.

### 4.2 Test categories

| Category | Purpose |
|---|---|
| Unit | Individual functions and domain rules |
| Schema | Request, response, event and package validation |
| Database | Constraints, migrations, transactions and RLS |
| Integration | Multiple services working together |
| Contract | API compatibility and schema conformance |
| End-to-end | Complete user journeys |
| Security | Abuse, access control and threat mitigation |
| Privacy | Minimization, redaction and disclosure boundaries |
| AI evaluation | Model quality, calibration and failure behavior |
| Performance | Latency, throughput, memory and concurrency |
| Resilience | Recovery from dependency and network failures |
| Accessibility | WCAG-oriented and assistive technology checks |
| Usability | Comprehension, navigation and task success |
| Operational | Monitoring, backup, restore and incident procedures |

## 5. Requirements traceability

Every requirement must map to:
- Requirement ID.
- User/business risk.
- Design component.
- Implementation issue or pull request.
- Test case ID.
- Test result.
- Evidence reference.
- Release/milestone.
- Owner.
- Status.

Suggested status vocabulary:
- `not_started`
- `designed`
- `implemented`
- `test_written`
- `test_passed`
- `blocked`
- `waived`
- `retired`

A requirement is not “done” merely because a screen exists. Define measurable acceptance criteria.

### 5.1 Traceability example

| Requirement | Risk | Test | Evidence |
|---|---|---|---|
| FR-SEC-TENANT-001 | Cross-tenant data exposure | SEC-TENANT-001..010 | Test report and request logs |
| FR-EVID-PRIVATE-001 | Private evidence leakage | PRIV-EVID-001..008 | Storage policy test output |
| FR-LAB-EVENT-001 | Forged simulation events | SIM-EVENT-001..012 | Event integrity test report |
| FR-ASSURE-AGENT-001 | Unauthorized agent execution | AGENT-AUTH-001..015 | Protocol test report |
| FR-AI-HUMAN-001 | AI auto-publishing a claim | AI-GOV-001..008 | Workflow integration test |

IDs are illustrative; reconcile with the approved requirements register.

## 6. Test environments

### 6.1 Local development

- Developer-owned local environment.
- Synthetic data only.
- Separate local credentials.
- No production secrets.
- Tests must be repeatable from documented commands.

### 6.2 Continuous integration

- Clean, isolated environment per pipeline run.
- Ephemeral database or isolated schema.
- Seeded synthetic fixtures.
- No production customer data.
- Least-privilege CI credentials.
- Store test results and artifacts with retention controls.

### 6.3 Staging

- Production-like configuration where practical.
- Separate Supabase project and keys.
- Separate storage buckets.
- Separate signing keys and agent identities.
- Synthetic or explicitly approved test data.
- Controlled access and audit.

### 6.4 Pilot/production

- Explicitly approved real organization and scope.
- No test-only credentials or debug routes.
- Security monitoring enabled.
- Backup and restore procedure validated.
- Rollback and incident response ready.
- Feature flags and kill switches for risky modules.

Never copy production personal data into development or staging merely to make testing easier.

## 7. Test data governance

Use:
- Synthetic identities.
- Fictional organization names.
- Reserved example domains.
- Synthetic messages and transactions.
- Generated indicators that cannot be mistaken for live malicious infrastructure.
- Artificial evidence fixtures with embedded test labels.

Do not use:
- Real victim reports without explicit authorization and minimization.
- Real passwords, OTPs, card details or payment credentials.
- Unredacted personal contact data.
- Production customer records.
- Live malicious URLs as clickable test fixtures.

Test datasets must have:
- Owner.
- Purpose.
- Source.
- License/permission.
- Sensitivity.
- Retention.
- Version.
- Known limitations.
- Deletion plan.

## 8. Database and migration QA

### 8.1 Schema tests

Verify:
- Primary keys and foreign keys.
- Unique constraints.
- Check constraints and enumerations.
- Nullability and defaults.
- Composite tenant ownership constraints.
- Referential actions and deletion behavior.
- Indexes for important access paths.
- Timestamp and timezone behavior.
- Sequence/identifier concurrency.
- Transaction boundaries.

### 8.2 Migration tests

For every migration:
1. Apply to an empty database.
2. Apply in order to a representative prior schema.
3. Validate expected tables, constraints, policies and indexes.
4. Run seed and smoke tests.
5. Test failure behavior where practical.
6. Confirm migration is repeatable only if designed to be.
7. Document rollback or forward-fix strategy.
8. Back up before production migration.

Do not assume all migrations can safely be rolled back. Some data transformations require forward recovery.

### 8.3 Supabase RLS tests

Test policies using realistic authenticated identities:
- Anonymous user.
- Registered user.
- Contributor.
- Moderator.
- Enterprise member.
- Enterprise administrator.
- Assessment reviewer.
- Platform administrator.

Test both allowed and denied operations for each table and storage object class.

Service-role credentials can bypass RLS. Therefore test backend authorization independently and do not treat RLS as the only security layer.

### 8.4 Storage tests

- Private bucket access by default.
- Unauthorized object read denied.
- Unauthorized object write denied.
- Cross-tenant object access denied.
- Signed URL expiry enforced.
- Object path cannot be used to infer another user's records.
- MIME type and size validated server-side.
- Upload completion and metadata consistency verified.
- Orphaned upload cleanup works.
- Deletion and legal hold rules respected.

## 9. Authentication and authorization testing

### 9.1 Authentication

Test:
- Valid and invalid JWT.
- Wrong issuer/audience.
- Expired token.
- Not-yet-valid token.
- Invalid signature.
- Missing subject.
- Disabled/revoked account.
- Session renewal and logout.
- Rate limits and abuse controls.

### 9.2 Authorization

Test every sensitive endpoint with:
- No identity.
- Correct role, correct resource.
- Correct role, wrong resource owner.
- Correct role, wrong tenant.
- Wrong role, correct tenant.
- Revoked membership.
- Suspended organization.
- Expired assessment scope.
- Attempt to change role/tenant in request body.

The server must derive identity, roles and tenant membership from trusted server-side context. Never accept client-supplied role names or tenant IDs as authorization proof.

### 9.3 Horizontal and vertical privilege escalation

- Horizontal: user A accesses user B's report/evidence.
- Tenant horizontal: tenant A accesses tenant B's records.
- Vertical: ordinary user invokes moderator/admin/reviewer operations.
- Object-level: user changes a resource ID to target another object.
- Function-level: user invokes an admin-only endpoint.
- Workflow-level: user skips required state transitions.

## 10. API and contract testing

- Validate requests against the published OpenAPI contract.
- Validate response bodies and status codes.
- Test cursor pagination boundaries.
- Test filters and sorting allowlists.
- Test malformed JSON and oversized payloads.
- Test rate limiting and idempotency.
- Test duplicate submissions and retry behavior.
- Test error responses do not leak stack traces or secrets.
- Test CORS and origin policy.
- Test request correlation IDs.
- Test backward compatibility for versioned contracts.

Generate API clients or test fixtures from the contract where practical, but do not assume generated code proves the implementation conforms.

## 11. Report, evidence and verification workflow tests

Test scenarios:
1. User submits a report with valid fields.
2. Invalid or oversized evidence is rejected.
3. Evidence is private after upload.
4. AI analysis produces a candidate, not a verified incident.
5. Moderator requests more information.
6. Moderator accepts/rejects with reason.
7. Public projection excludes private fields.
8. Reporter cannot view another reporter's private case.
9. Appeal creates a linked review record.
10. Correction updates the public projection.
11. Withdrawal removes or restricts publication according to policy.
12. Authority referral requires human authorization.
13. Vulnerability disclosure remains private through triage and remediation.
14. Evidence access is audited.

Negative tests are essential: unverified allegations must never be automatically published as verified facts.

## 12. AI/ML evaluation and governance

### 12.1 Evaluation dataset

Maintain a versioned, reviewed dataset with:
- Label definitions.
- Source/license.
- Annotation guidance.
- Annotator/reviewer metadata.
- Disagreement handling.
- Train/validation/test split.
- Leakage controls.
- Known class imbalance.
- PII and secrets removed or protected.

Do not mix near-duplicate examples across train and test splits in a way that inflates evaluation.

### 12.2 Classification

Measure:
- Precision.
- Recall.
- F1.
- Per-class metrics.
- Confusion matrix.
- Calibration where probabilities are presented.
- Abstention/uncertain rate.
- Performance across relevant languages and content types.

Accuracy alone is inadequate for imbalanced threat datasets.

### 12.3 Duplicate and similarity evaluation

Measure:
- Precision@k.
- Recall@k where labels permit.
- False merge rate.
- Candidate-link acceptance rate.
- Review time saved.
- Performance on paraphrases and short/noisy reports.

A false merge can contaminate intelligence relationships; prioritize precision for high-impact merge recommendations.

### 12.4 Extraction and summarization

Evaluate:
- Entity extraction precision/recall.
- Indicator normalization correctness.
- Source span/provenance coverage.
- Summary factual consistency.
- Citation/source coverage.
- Unsupported statement rate.
- Sensitive data leakage rate.

### 12.5 Human review boundary tests

- AI cannot publish a high-impact claim.
- AI cannot make legal/guilt determinations.
- AI cannot autonomously submit authority referrals.
- AI cannot independently issue certification.
- Human rejection/override is preserved.
- Model output is versioned and linked to input digest.
- Prompt injection in submitted content cannot authorize tools or change policy.
- Uncertain outputs abstain or enter review.

### 12.6 Model release gates

Before deployment:
- Define intended use and prohibited use.
- Benchmark against a baseline.
- Review error cases.
- Check calibration if confidence is displayed.
- Review language coverage and bias risks.
- Confirm PII protections.
- Obtain human reviewer acceptance.
- Define rollback criteria.

Do not invent a universal accuracy threshold before dataset quality, error cost and pilot requirements are understood. Set thresholds per task and risk.

## 13. Public awareness and rewards testing

Test:
- Article publication and versioning.
- Quiz questions correspond to the article.
- Five-question quiz pass threshold is 4/5 (80%) where that standard is configured.
- Randomized question order/selection behaves correctly.
- Correct/incorrect explanations are shown.
- Token award occurs only after successful completion.
- Duplicate submissions do not double-award.
- Concurrent requests do not create duplicate ledger entries.
- Token ledger is append-only through normal application paths.
- Badge criteria are evaluated consistently.
- Weekly leaderboard period boundaries use the configured timezone.
- Reward claim eligibility is enforced.
- Abuse controls detect suspicious account farming.
- Awareness tokens do not influence certification or formal research reputation.

## 14. Simulation testing

### 14.1 Public education

- Scenario is clearly fictional.
- No real credentials or active malicious URLs.
- User choices map to the intended learning rubric.
- Results and explanations are correct.
- Learner cannot alter authoritative score.
- Scenario version is recorded.

### 14.2 Enterprise defensive simulation

- Organization authorization required.
- Scope is enforced.
- Synthetic package signature and digest verified.
- Run ID and nonce validated.
- Event sequence is monotonic.
- Duplicate events are idempotent.
- Client cannot forge server events or metrics.
- Tenant-private event streams are isolated.
- Pause/resume/replay preserve run integrity.
- Missing events trigger resynchronization.
- Invalid/inconclusive metrics are not converted to zero.
- Run cancellation and resource limits work.

### 14.3 Visualization and accessibility

- Node states use more than color alone.
- Timeline is keyboard accessible.
- Selected node has a textual inspector.
- Reduced-motion mode works.
- 2D fallback works without WebGL.
- Mobile panels and controls remain usable.
- Large graph performance is measured.
- Demo data is visibly labelled.

## 15. Assessment agent testing

Test:
- Enrollment token single-use and expiry.
- Unique agent identity.
- mTLS mutual authentication.
- Invalid/revoked certificate rejection.
- Server identity verification.
- Package signature validation.
- Package expiry and nonce replay rejection.
- Agent/tenant/run binding.
- Local permission restrictions.
- Approved adapter allowlist.
- Network egress restrictions.
- Filesystem restrictions.
- Resource/time limits.
- Result field allowlist and minimization.
- Result integrity verification.
- Duplicate result idempotency.
- Certificate rotation.
- Update signature and rollback behavior.
- Offline package expiry and replay limitations.
- Revocation and deactivation.
- Uninstall and credential cleanup.

The agent is not pilot-ready based solely on successful mTLS. Validate the complete trust boundary and local execution behavior.

## 16. Security validation program

### 16.1 Secure development checks

- Static application security testing (SAST).
- Software composition/dependency analysis.
- Secret scanning.
- Infrastructure/configuration scanning.
- Container image scanning.
- Dynamic application security testing (DAST).
- API security tests.
- Fuzzing for parsers and untrusted input.
- Manual code review of authorization and cryptographic boundaries.

### 16.2 Threat-model review

Revisit threat models when:
- A new trust boundary is added.
- New data classes are collected.
- A new role or tenant workflow is introduced.
- New agent capability is added.
- AI gains a new tool or action.
- Public publication logic changes.
- External integrations are added.

### 16.3 Penetration testing

Before external pilot, commission an independent scoped penetration test covering:
- Authentication and session handling.
- Authorization and tenant isolation.
- API abuse and object-level access.
- Evidence upload/download.
- WebSocket subscriptions and commands.
- Enterprise private workspace.
- Agent enrollment and protocol.
- Public disclosure and admin workflows.

Testing must be authorized, scoped and performed in an agreed environment. Findings must be triaged and retested.

### 16.4 Vulnerability management

Track:
- Finding ID.
- Affected component/version.
- Severity and exploitability.
- Evidence.
- Owner.
- Fix version.
- Mitigation.
- Retest.
- Disclosure status.

Define patch timelines after risk assessment and operational capability are understood. Do not claim a vulnerability-free product.

## 17. Performance and capacity testing

### 17.1 API performance

Measure:
- p50, p95 and p99 latency.
- Throughput.
- Error rate.
- Database query time.
- Connection pool usage.
- Queue depth.
- CPU and memory.

### 17.2 Workload scenarios

- Public threat feed browsing.
- Search and filters.
- Report submissions with evidence metadata.
- Moderator queue.
- Awareness quiz traffic.
- Leaderboard refresh.
- Enterprise dashboard.
- Simulation event stream.
- Concurrent assessment runs.

### 17.3 Capacity approach

Begin with realistic pilot traffic estimates and gradually increase load. Identify bottlenecks before setting hard service-level promises.

Test:
- Normal expected load.
- Peak pilot load.
- Burst traffic.
- Slow clients.
- Database connection exhaustion.
- Queue backlog.
- Large but valid payloads.
- Recovery after load drops.

### 17.4 Frontend performance

Measure:
- Core Web Vitals.
- Initial JS payload.
- Route transition responsiveness.
- Map and graph rendering.
- Simulation frame time.
- Memory growth during long runs.
- Mobile performance on representative devices.

Performance targets in other documents are proposed budgets until measured and approved.

## 18. Accessibility and usability QA

Target WCAG 2.2 AA as an engineering goal, subject to formal review.

Test:
- Keyboard-only navigation.
- Focus order and visible focus.
- Screen-reader names and state announcements.
- Form labels and error association.
- Contrast.
- Text resizing and zoom.
- Reduced motion.
- Touch target sizes.
- Tables and charts with textual alternatives.
- Map and graph alternatives.
- Simulation canvas non-visual representation.

Conduct usability sessions with representative users. Measure task completion, error rate, comprehension and support needs. Do not treat a visually polished design as proof of usability.

## 19. Reliability, backup and recovery testing

- Database backup creation.
- Restore into an isolated environment.
- Storage object recovery.
- Migration recovery/forward-fix procedure.
- Worker crash recovery.
- Outbox retry.
- WebSocket reconnect.
- Queue backlog recovery.
- Secret/certificate rotation.
- Provider outage behavior.
- Rate-limit behavior.
- Incident response tabletop exercise.

Define recovery point objective (RPO) and recovery time objective (RTO) based on pilot risk and provider capabilities. Validate them with restore exercises rather than guessing.

## 20. Release gates

### Gate 0 — Requirements ready
- P0 requirements approved.
- Acceptance criteria written.
- Data classification and access model reviewed.
- Dependencies identified.

### Gate 1 — Implementation ready
- Code review complete.
- Unit and schema tests pass.
- Migrations tested.
- API contract reconciled.
- No secrets committed.

### Gate 2 — Integration ready
- Integration and end-to-end tests pass.
- RLS and backend authorization tests pass.
- Storage access tests pass.
- Audit and observability work.

### Gate 3 — Security ready
- Threat model updated.
- SAST/dependency/secret checks reviewed.
- Critical/high findings fixed or formally blocked from release.
- Independent security review complete for high-risk boundaries.
- Privacy/data-flow review complete.

### Gate 4 — Pilot ready
- Backup/restore tested.
- Monitoring and alerts enabled.
- Rollback and kill switches tested.
- Pilot scope and organization authorization documented.
- Support and incident response owners assigned.
- User acceptance completed.
- Known limitations documented.

### Gate 5 — Expand pilot
- Pilot success metrics reviewed.
- Defects and incidents triaged.
- Security and privacy outcomes reviewed.
- Capacity and support model validated.
- Explicit approval to expand.

## 21. Pilot acceptance criteria

A controlled pilot should not launch until:
- Core authentication and authorization are tested.
- Public reports and private evidence are protected.
- Moderation and publication gates work.
- Public and enterprise data are separated.
- AI outputs are reviewable and cannot autonomously publish high-impact claims.
- Public learning scenarios are safe.
- Enterprise simulations require authorization and use synthetic data.
- Assessment agent has passed independent security validation before customer deployment.
- Certification decisions require human governance.
- Monitoring, backups and incident response are operational.
- Organization consent and privacy terms are in place.
- No unresolved critical release blocker exists.

The pilot may deliberately exclude advanced features. It must not waive foundational security controls.

## 22. QA reporting

Each test execution record should include:
- Test ID and title.
- Requirement ID.
- Build/commit/version.
- Environment.
- Preconditions and fixture version.
- Steps/automation command.
- Expected result.
- Actual result.
- Pass/fail/blocked.
- Logs/screenshots/trace references.
- Defect ID if failed.
- Tester and timestamp.

Suggested summary:
- Total planned.
- Executed.
- Passed.
- Failed.
- Blocked.
- Not run.
- Critical/high defects open.
- Coverage by P0 requirement.
- Security findings by severity.
- Release recommendation and approver.

Never report a pass rate without stating the denominator and excluded tests.

## 23. Recommended tooling

Tool selection should fit the JavaScript-only frontend and Python backend.

| Area | Candidate tooling |
|---|---|
| Frontend unit/component | Vitest and React Testing Library |
| Browser end-to-end | Playwright |
| Backend unit/integration | Pytest |
| API contract | OpenAPI validation and Schemathesis or equivalent |
| Database | PostgreSQL test database; migration and RLS test scripts |
| Static analysis | ESLint, Ruff, Bandit or equivalent |
| Dependency scanning | Dependabot or equivalent scanner |
| Secret scanning | GitHub secret scanning or equivalent |
| Python typing | Optional static checking; do not introduce TypeScript |
| Load testing | k6 or Locust |
| Accessibility | axe-core plus manual assistive-technology review |
| Observability | Sentry and OpenTelemetry |
| Container scanning | Trivy or equivalent |
| SBOM | Syft or equivalent |

These are candidate tools, not installed or configured dependencies. Select and pin versions in the repository engineering standard.

## 24. What You Must Do

### Phase A — Establish the QA foundation

1. Create a requirements-to-test traceability register.
2. Assign stable IDs to P0 requirements.
3. Define defect severity and status workflow.
4. Create separate local, CI and staging environments.
5. Create synthetic fixtures with clear ownership and retention.

**Expected output:** QA register, environment matrix and test-data policy.

### Phase B — Protect the foundation first

1. Test authentication and JWT validation.
2. Test role and resource authorization.
3. Test cross-user and cross-tenant denial.
4. Test Supabase RLS and Storage access.
5. Test database constraints and migrations.
6. Test audit logging for privileged actions.

**Expected output:** Automated security regression suite for identity, tenant and evidence boundaries.

### Phase C — Build functional coverage

1. Add report submission and moderation tests.
2. Add AI workflow boundary tests.
3. Add awareness quiz and token idempotency tests.
4. Add public simulation safety tests.
5. Add enterprise simulation event/replay tests.
6. Add assessment workflow and certification approval tests.

**Expected output:** Automated tests mapped to approved functional requirements.

### Phase D — Add independent validation

1. Commission review of high-risk security boundaries.
2. Perform API and application penetration testing.
3. Test the assessment agent in an isolated customer-like environment.
4. Run privacy and data-flow review.
5. Run backup/restore exercise.
6. Resolve and retest critical/high findings.

**Expected output:** Review reports and evidence-backed remediation records.

### Phase E — Pilot readiness

1. Confirm all release gates.
2. Confirm pilot organization authorization and scope.
3. Confirm monitoring, alerts and support ownership.
4. Run user acceptance tests.
5. Document known limitations and rollback.
6. Obtain formal go/no-go approval.

**Expected output:** Pilot readiness report with explicit evidence and approver.

### Immediate first task

Start with **cross-user and cross-tenant authorization tests**, before building more feature screens. A platform that looks complete but leaks one organization's evidence to another is not ready for a pilot.

## 25. Open decisions

- Exact P0/P1 release scope.
- Numerical performance budgets based on pilot traffic.
- RPO/RTO targets.
- AI task-specific acceptance thresholds.
- Independent penetration-test provider and scope.
- Accessibility audit scope.
- Defect response timelines.
- Required review independence for certification.
- Data retention and deletion verification.
- Which test artifacts may contain sensitive information and where they are stored.

## 26. Status and limitations

**Status: Draft testing, QA and security validation plan v1.0.**

This document defines planned testing and release gates. It does not demonstrate that tests have been written or passed, that tools have been installed, that a penetration test has occurred, or that the system is secure or pilot-ready.

Tool choices, performance budgets, recovery objectives, AI thresholds and defect timelines require project-specific approval. The pilot must be blocked by unresolved critical security failures and by any untested foundational tenant-isolation boundary.

---

**Next:** Document 20 — Deployment, DevOps and Pilot Operations Specification, covering environments, hosting, CI/CD, secrets, observability, backups, recovery, incident response, cost controls, rollout and controlled-pilot operations.
