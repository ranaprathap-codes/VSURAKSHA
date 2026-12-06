# V**SURAKSHA**
## Document 09 — Implementation Plan, Milestones and Sprint Breakdown

**Document ID:** VS-DOC-009  
**Version:** 1.0  
**Status:** Proposed delivery plan — pending environment verification, backlog estimation and execution  
**Product:** V**SURAKSHA** — Intelligence. Collaboration. Protection.  
**Development model:** Solo developer initially  
**Launch strategy:** Controlled pilot  
**Initial audience:** Public users and enterprise/fintech organizations  
**Frontend restriction:** JavaScript only; no TypeScript  
**Architecture baseline:** Modular monolith  
**Evidence storage:** Supabase Storage  
**Visual direction:** Premium 3D, light theme, interactive India map, connected visualizations and live synthetic simulation

---

# 1. Purpose

This document converts the V**SURAKSHA** product vision, architecture, database design, functional requirements, API contract, security specification and engineering environment specification into an actionable implementation roadmap.

It defines:

- Delivery phases and milestone gates.
- Sprint-level work packages.
- Dependencies and sequencing.
- Expected engineering outputs.
- Test and security gates.
- Solo-developer capacity assumptions.
- Definition of done.
- Risk controls and scope management.
- A practical first-week execution plan.

This is a proposed plan. Sprint durations are planning estimates, not promises. Actual estimates must be revised after the development environment is verified and the first technical spikes are completed.

# 2. Delivery principles

1. Build security foundations before sensitive features.
2. Build a working vertical slice before expanding every module.
3. Prioritize a reliable public reporting and verification workflow.
4. Keep enterprise information isolated from public information.
5. Use synthetic data for simulations and demos.
6. Treat AI output as assistance, not authoritative verification.
7. Keep the backend modular but deploy as a modular monolith initially.
8. Build the 3D experience progressively; never sacrifice usability or performance.
9. Make every feature traceable to a requirement and acceptance test.
10. Do not call a feature complete until its backend, authorization, tests and documentation are complete.

# 3. Delivery model and planning assumptions

## 3.1 Solo-developer capacity

Plan around a sustainable part-time/academic schedule rather than assuming full-time availability.

Planning assumption:
- One developer.
- Approximately 10–15 focused project hours per week as an initial planning baseline.
- One two-week sprint is a planning container, not a fixed deadline.
- Exam periods and academic workload may reduce capacity.
- Re-estimate work after the first two sprints using actual completion data.

If more hours become available, use them to improve testing, documentation and security rather than expanding scope indiscriminately.

## 3.2 Work sizing

Use a simple relative sizing scale:

| Size | Meaning |
|---|---|
| XS | Small, clearly bounded task |
| S | A few focused hours |
| M | About one to two focused work sessions |
| L | Multiple sessions, integration or uncertainty |
| XL | Too large; split before scheduling |

Do not assign precise hour estimates to uncertain AI, 3D, security or integration work before a technical spike.

## 3.3 Status tracking

Use these task statuses:

- Backlog
- Ready
- In progress
- Blocked
- In review
- Tested
- Done

Use separate evidence labels for deliverable maturity:

- Drafted
- Desk-reviewed
- Schema-validated
- Tests-passed
- Security-reviewed
- Implemented
- Pilot-approved
- Production-approved

A task marked Done must still have the relevant evidence recorded.

# 4. Release strategy

Use staged releases rather than attempting to launch all modules together.

<details>
<summary>Release overview</summary>

| Release | Focus | Outcome |
|---|---|---|
| R0 | Engineering foundation | Reproducible repository and secure starter applications |
| R1 | Core Network MVP | Reports, evidence, moderation, threat records and audit |
| R2 | Intelligence and Awareness | AI-assisted analysis, articles, quizzes and rewards |
| R3 | Controlled Enterprise/Lab pilot | Private organization workspaces and safe simulations |
| R4 | Assurance pilot | Assessment workflow, agent prototype and confidential reports |
| R5 | Public pilot hardening | Operational readiness, monitoring, support and measured rollout |

</details>

## 4.1 R0 — Engineering foundation

**Goal:** Establish a repeatable development environment and application skeleton.

Deliverables:
- Verified Windows/WSL/Podman/VS Code environment.
- Private GitHub repository.
- JavaScript-only Next.js frontend.
- FastAPI backend.
- Environment configuration and secret-handling conventions.
- Automated lint and test commands.
- Supabase development project or documented local workflow.
- Initial CI checks.
- Architecture and requirements traceability register.

Exit gate:
- A new checkout can be initialized using written instructions.
- Frontend and backend start successfully.
- No TypeScript files exist.
- Secrets are not committed.
- CI checks execute successfully.

## 4.2 R1 — Core Network MVP

**Goal:** Deliver the first real end-to-end public reporting and human verification workflow.

Deliverables:
- Authentication.
- User profile.
- Role and permission foundation.
- Report submission.
- Private evidence upload.
- Report lifecycle.
- Moderator review queue.
- Human review decisions.
- Threat records and report-to-threat links.
- Audit events.
- Public feed with clear verification labels.
- Basic search and filters.

Exit gate:
- A user can submit a report and approved evidence.
- Unauthorized users cannot access private evidence.
- A moderator can review and record a decision.
- Public pages distinguish community reports from verified intelligence.
- Tenant and resource authorization tests pass.
- Audit history exists for sensitive actions.

## 4.3 R2 — Intelligence and Awareness

**Goal:** Add useful AI assistance and an evidence-based awareness loop.

Deliverables:
- AI analysis job pipeline.
- Classification and summarization.
- Duplicate/similarity assistance.
- Human review handoff.
- Intelligence provenance.
- Article publishing.
- Quiz authoring and attempts.
- 4/5 passing threshold for a five-question standard quiz.
- Idempotent token ledger.
- Badges and awareness leaderboard.

Exit gate:
- AI results are labelled as machine-generated assistance.
- Human decisions remain explicit.
- Quiz rewards cannot be duplicated by retries.
- Leaderboard data is derived from valid ledger records.
- Awareness activity does not alter formal certification status.

## 4.4 R3 — Enterprise and Lab pilot

**Goal:** Demonstrate private organizational workflows and safe defensive simulations.

Deliverables:
- Organization registration and verification.
- Organization membership and invitations.
- Tenant-isolated enterprise dashboard.
- Private internal incident contributions.
- Synthetic scenario library.
- Simulation orchestration.
- Node and event schemas.
- Live topology visualization.
- Authenticated WebSocket updates.
- Sequence handling and replay.
- Simulation metrics and history.

Exit gate:
- Cross-tenant access tests pass.
- Public users cannot access private organization data.
- Simulation events are server-authoritative.
- Public and enterprise simulation environments are separated.
- WebSocket subscriptions are authenticated and tenant-authorized.
- Simulation replay produces consistent results.

## 4.5 R4 — Assurance pilot

**Goal:** Validate the independent assessment workflow in a controlled, authorized environment.

Deliverables:
- Assessment profiles and methodology versions.
- Assessment registration and scope.
- Company-hosted agent prototype.
- mTLS outbound communication prototype.
- Signed scenario package validation.
- Synthetic test execution.
- Signed/integrity-protected result envelope.
- Replay protection and sequence checks.
- V-SEC score snapshot.
- Confidential report.
- Reviewer workflow and certification decision records.
- Publication consent and public verification page.

Exit gate:
- Company authorization and assessment scope are recorded.
- Agent runs with least privilege in an isolated test environment.
- Production customer data and source code are not transferred by the baseline workflow.
- Only approved outputs leave the company environment.
- Results are integrity-protected and replay-resistant.
- Score methodology version is recorded.
- Certification requires human/independent review.
- No public score is published without explicit consent.
- No badge is issued without passing the published criteria.

## 4.6 R5 — Public pilot hardening

**Goal:** Prepare a small, controlled group of users and organizations.

Deliverables:
- Monitoring and alerting.
- Backup and recovery test.
- Incident response runbook.
- Privacy and retention review.
- Accessibility review.
- Performance testing.
- Security testing and independent review where feasible.
- Pilot support and feedback workflow.
- Release notes and rollback plan.
- Pilot metrics dashboard.

Exit gate:
- All P0 requirements have evidence.
- Critical security findings are resolved or formally block release.
- Backup restoration is demonstrated.
- Operational ownership and escalation paths are defined.
- Pilot scope, limitations and participant consent are clear.

# 5. Sprint plan

The following sprint sequence assumes two-week planning windows. It is deliberately dependency-driven. If a sprint is incomplete, carry unfinished work forward rather than skipping its quality gate.

## Sprint 0 — Environment and project setup

**Objective:** Make the development environment reproducible.

Tasks:
- Verify WSL 2 and Linux distribution.
- Install and verify Podman Desktop.
- Install Git, Node.js LTS, Python and VS Code integration.
- Create private GitHub repository.
- Add initial README and environment version record.
- Add `.gitignore`, `.editorconfig` and formatting configuration.
- Establish branch and commit conventions.

Deliverables:
- Working development environment.
- Repository baseline.
- Setup documentation.

Acceptance:
- Clean checkout and setup instructions work.
- Container test succeeds.
- Actual tool versions are recorded.

## Sprint 1 — Application skeleton and CI

**Objective:** Create the smallest deployable application foundation.

Tasks:
- Create Next.js JavaScript application.
- Confirm `.js`/`.jsx` only.
- Create FastAPI application.
- Add health-check endpoints.
- Configure frontend linting and formatting.
- Configure backend linting and formatting.
- Add Vitest and Pytest.
- Add initial GitHub Actions workflow.
- Add safe environment-variable templates.

Deliverables:
- Frontend and backend starter applications.
- Automated quality checks.
- Initial CI workflow.

Acceptance:
- Frontend starts and builds.
- Backend starts and health check responds.
- Unit test runners execute.
- CI passes on the initial branch.

## Sprint 2 — Identity and authentication

**Objective:** Establish identity and trusted authentication.

Tasks:
- Configure Supabase Auth.
- Implement login, logout and session handling.
- Implement backend JWT validation.
- Validate issuer, audience, signature, expiry and subject.
- Create profile synchronization strategy.
- Define role and permission model.
- Add tests for invalid and expired tokens.

Deliverables:
- Authentication flow.
- Backend identity dependency.
- Initial identity tests.

Acceptance:
- Valid session is accepted.
- Invalid, expired or incorrectly issued token is rejected.
- Client-supplied role is never trusted.

## Sprint 3 — Authorization and database foundation

**Objective:** Establish resource and tenant security before private features.

Tasks:
- Reconcile Database Design V2.0 with physical SQL.
- Define required PostgreSQL types, constraints and foreign keys.
- Create initial migrations for identity and organization foundations.
- Define role-permission mapping.
- Define organization membership model.
- Draft RLS policies.
- Add backend resource authorization.
- Add cross-tenant negative tests.

Deliverables:
- Reviewed initial migrations.
- Authorization service.
- RLS policy baseline.
- Security test cases.

Acceptance:
- Unauthorized role cannot perform restricted action.
- User cannot access another tenant's protected resource.
- Service-role backend operations still enforce application authorization.

## Sprint 4 — Network report submission

**Objective:** Deliver the first public reporting vertical slice.

Tasks:
- Define report API schemas.
- Implement report create/read/update workflow within permitted states.
- Build report submission UI.
- Add category and required-field validation.
- Add report status display.
- Add pagination and filtering.
- Add rate limiting and idempotency where required.
- Add report lifecycle tests.

Deliverables:
- Working report submission and listing.
- API contract updates.
- Tests.

Acceptance:
- Authenticated user can submit a valid report.
- Invalid input is rejected server-side.
- User cannot edit another user's report without permission.
- Report status is explicit and traceable.

## Sprint 5 — Evidence storage and moderation

**Objective:** Protect uploaded evidence and enable human review.

Tasks:
- Configure private Supabase Storage bucket.
- Implement authorized upload flow.
- Validate size, MIME type and allowed file formats.
- Store evidence metadata.
- Add upload lifecycle and incomplete-upload cleanup.
- Build moderator queue.
- Implement review decisions and reason codes.
- Add audit events for sensitive actions.

Deliverables:
- Private evidence workflow.
- Moderator review interface.
- Audit records.

Acceptance:
- Unauthorized user cannot download evidence.
- Storage object access is checked server-side and by storage policies.
- Moderator decision is recorded with actor, timestamp and rationale.
- Unverified reports are not displayed as verified.

## Sprint 6 — Threat records and public intelligence feed

**Objective:** Connect reports to canonical threat intelligence records.

Tasks:
- Implement threat records and stable identifiers.
- Implement report-to-threat relationships.
- Define incident and campaign links separately.
- Build threat detail page.
- Build public feed with status labels.
- Add source and provenance display.
- Add search and category filters.

Deliverables:
- Threat detail pages.
- Public intelligence feed.
- Relationship and provenance support.

Acceptance:
- Multiple reports can link to one threat record.
- A report is not automatically treated as a verified incident.
- Public status labels are accurate.
- Provenance is visible to authorized users.

## Sprint 7 — AI analysis pipeline

**Objective:** Add AI-assisted triage without delegating authority to AI.

Tasks:
- Define analysis job lifecycle.
- Build background-job interface.
- Implement initial category classification.
- Implement structured summarization.
- Add duplicate/similarity candidate generation.
- Store model, prompt/configuration and result metadata as appropriate.
- Add confidence and limitations fields.
- Add human review handoff.
- Test malformed and adversarial input handling.

Deliverables:
- AI analysis workflow.
- Reviewable analysis records.
- AI pipeline tests.

Acceptance:
- AI output is labelled as assistance.
- AI cannot approve a report or certify an organization.
- Failed analysis jobs can be retried safely.
- Untrusted report content is treated as data, not instructions.

## Sprint 8 — Awareness content and quizzes

**Objective:** Build the learning loop.

Tasks:
- Article management and publishing.
- Quiz and question authoring.
- Five-question standard quiz configuration.
- Quiz attempt lifecycle.
- Randomized question selection/order where appropriate.
- Answer evaluation and explanations.
- 4/5 pass threshold.
- Token ledger with idempotency protection.

Deliverables:
- Article and quiz experience.
- Attempt and reward records.

Acceptance:
- Quiz pass threshold is 80% for five questions.
- Repeated submissions cannot duplicate rewards.
- Opening or liking an article alone does not earn learning tokens.
- Explanations are shown after submission.

## Sprint 9 — Badges and awareness leaderboard

**Objective:** Complete the initial awareness reward system.

Tasks:
- Badge definitions and awards.
- Streak calculation with timezone rules.
- Weekly leaderboard periods.
- Leaderboard ranking and tie rules.
- Reward catalogue design, if included in pilot.
- Anti-abuse checks and audit trail.

Deliverables:
- Awareness badges.
- Weekly leaderboard.
- Reward ledger integration.

Acceptance:
- Leaderboard derives from eligible completed learning activity.
- Duplicate accounts and suspicious reward patterns have review controls.
- Awareness tokens remain separate from research reputation and certification.

## Sprint 10 — Design system and application shell

**Objective:** Establish the shared visual language before building complex visualizations.

Tasks:
- Define typography, spacing, color, elevation and component tokens.
- Build responsive navigation and page shell.
- Build accessible buttons, forms, cards, tables, dialogs and status indicators.
- Define light-theme surfaces and contrast rules.
- Add Framer Motion for restrained interface transitions.
- Add reduced-motion behavior.
- Add loading, empty, error and offline states.

Deliverables:
- Reusable design system.
- Responsive application shell.
- UI component documentation.

Acceptance:
- Core workflows work without 3D.
- Keyboard navigation and contrast are reviewed.
- Motion respects reduced-motion settings.

## Sprint 11 — India map prototype

**Objective:** Create the signature geographic intelligence experience.

Tasks:
- Research suitable India map geometry and licensing.
- Decide state-boundary source and geographic granularity.
- Build an accessible 2D fallback first.
- Add state selection and hover/focus behavior.
- Add category and time filters.
- Add sample data with clear demo labels.
- Add state summary panel.
- Add data coverage and source indicators.
- Prototype 3D depth only after the data interaction is reliable.

Deliverables:
- Interactive India map prototype.
- Data provenance and privacy rules.
- Fallback visualization.

Acceptance:
- Map values are traceable to supplied data.
- Demo data is labelled.
- No victim-level location is exposed.
- State comparisons include coverage caveats.
- Map has a non-WebGL fallback.

## Sprint 12 — Threat graph visualization

**Objective:** Visualize intelligence relationships without overstating them.

Tasks:
- Define graph node and edge types.
- Define provenance for every relationship.
- Build graph query API with permission checks.
- Render bounded graph views.
- Add node selection and detail panel.
- Add filters and graph expansion limits.
- Add text/table alternative.
- Test large graph performance.

Deliverables:
- Connected threat graph prototype.
- Relationship semantics and provenance.

Acceptance:
- Edges have explicit meanings.
- Unverified relationships are labelled.
- Graph access follows resource permissions.
- Graph remains usable without 3D.

## Sprint 13 — Simulation contracts and synthetic engine

**Objective:** Establish the server-authoritative simulation foundation.

Tasks:
- Define simulation, scenario, node, edge and event schemas.
- Define event sequence and replay rules.
- Build a synthetic event generator.
- Build deterministic scenario fixtures.
- Implement node-state transition validation.
- Implement detection-result records.
- Persist simulation metadata and event summaries.
- Add tests for duplicate and out-of-order events.

Deliverables:
- Simulation engine prototype.
- Versioned event contract.
- Synthetic scenarios.

Acceptance:
- Events have stable IDs and sequence numbers.
- Invalid node transitions are rejected.
- Replay is deterministic for the same scenario version and seed where designed.
- No real external target is contacted.

## Sprint 14 — Live simulation visualization

**Objective:** Display server-originated simulation events as live node movement and state changes.

Tasks:
- Build React Three Fiber topology canvas.
- Add node-type visual representations.
- Add connection rendering.
- Add event-flow animation.
- Add node inspector and event timeline.
- Add status and alert indicators.
- Add pause/resume and replay controls.
- Add simplified 2D fallback.
- Measure rendering performance.

Deliverables:
- Live simulation canvas prototype.
- Node tracking interface.
- Performance notes.

Acceptance:
- UI state follows server events.
- Browser cannot alter authoritative results.
- Simulated activity is clearly labelled.
- Reduced-motion and fallback modes work.

## Sprint 15 — WebSocket delivery and replay

**Objective:** Deliver live events reliably and securely.

Tasks:
- Implement authenticated WebSocket endpoint.
- Authorize simulation and tenant subscription.
- Validate event schema and message size.
- Implement sequence-gap detection.
- Implement reconnect and replay/snapshot behavior.
- Add rate limits and connection limits.
- Add tenant isolation tests.
- Add observability for connection failures.

Deliverables:
- Live event transport.
- Reconnect and replay behavior.
- Security tests.

Acceptance:
- Cross-tenant subscriptions are rejected.
- Missed events can be recovered.
- Duplicate events do not corrupt displayed state.
- Connection authorization is tested.

## Sprint 16 — Enterprise workspace

**Objective:** Establish private organization workflows.

Tasks:
- Organization registration and verification.
- Organization membership and invitations.
- Role assignment and revocation.
- Private dashboard.
- Internal incident submission.
- Private intelligence views.
- Tenant-aware audit history.
- Organization data export policy.

Deliverables:
- Initial enterprise workspace.
- Organization administration workflow.

Acceptance:
- Organization A cannot access Organization B's data.
- Membership revocation takes effect.
- Private enterprise data is not included in public feeds without explicit approval and sanitization.

## Sprint 17 — Assurance methodology and assessment workflow

**Objective:** Implement the assessment workflow before building a production agent.

Tasks:
- Define assessment profile and methodology versioning.
- Define scope and authorization records.
- Define criteria and required scenario suite.
- Define assessment run lifecycle.
- Define metrics and scoring snapshots.
- Define report access and confidentiality.
- Define reviewer assignments and separation of duties.
- Define certification decision quorum as a governance rule to be approved.

Deliverables:
- Assurance workflow foundation.
- Versioned methodology and criteria.

Acceptance:
- Assessment scope is explicit.
- Score records identify methodology version.
- Non-participation is Not assessed, not zero.
- AI cannot independently certify.
- Public score remains private without explicit consent.

## Sprint 18 — Assessment-agent prototype

**Objective:** Validate the selected secure outbound agent direction in an isolated test environment.

Tasks:
- Define agent threat model and trust boundaries.
- Define agent identity provisioning.
- Prototype mTLS outbound connection.
- Verify signed scenario packages before execution.
- Restrict scenario types and versions.
- Enforce least privilege and resource limits.
- Define approved result envelope.
- Add nonce/challenge and replay protection.
- Add signed or integrity-protected results.
- Add revocation and deactivation procedure.
- Test offline signed-package fallback.

Deliverables:
- Isolated assessment-agent prototype.
- Protocol specification.
- Security test report.

Acceptance:
- Agent does not accept arbitrary remote commands.
- Agent runs only approved, signed, versioned synthetic scenarios.
- Only approved outputs are returned.
- Replay and tampering tests are performed.
- No claim of production security is made before independent review.

## Sprint 19 — Scoring, reports and certification decisions

**Objective:** Produce reproducible confidential assessment results.

Tasks:
- Implement V-SEC scoring calculation using approved methodology version.
- Validate score inputs and missing-data behavior.
- Generate confidential report.
- Implement remediation and retest workflow.
- Implement reviewer decision and approval audit.
- Implement publication consent.
- Implement public certification verification page.
- Add expiry, revocation and renewal states.

Deliverables:
- Assessment report workflow.
- Certification decision workflow.
- Public verification page.

Acceptance:
- Score is reproducible from stored metric snapshots.
- Score limitations and scope are shown.
- Certification requires passing criteria and human approval.
- No public score without consent.
- Badge validity and expiry are verifiable.

## Sprint 20 — Pilot readiness and hardening

**Objective:** Prepare a restricted pilot release.

Tasks:
- Complete P0 requirement traceability.
- Run end-to-end regression suite.
- Run tenant-isolation and authorization tests.
- Run upload and storage policy tests.
- Run dependency and secret scans.
- Perform performance testing.
- Review accessibility.
- Test backup and restore.
- Write incident response and rollback runbooks.
- Confirm privacy, consent and retention language.
- Define pilot participants, support and feedback process.
- Resolve critical and high-severity findings or block release.

Deliverables:
- Pilot readiness report.
- Release checklist.
- Rollback and incident response runbooks.
- Pilot feedback process.

Acceptance:
- Explicit pilot approval is recorded.
- Known limitations are disclosed.
- Critical security findings are resolved.
- Backup restoration has been demonstrated.
- Monitoring and escalation are operational.

# 6. Cross-sprint requirements

These requirements apply throughout implementation, not only in one sprint.

## 6.1 Security

- Server-side authorization for every protected resource.
- Tenant isolation at API, database and storage layers.
- No secrets in source control or browser bundles.
- Audit sensitive administrative and assessment actions.
- Validate all external and user-provided data.
- Use least privilege.
- Keep public, enterprise and assessment environments separated.

## 6.2 Privacy and trust

- Collect only necessary information.
- Keep evidence private by default.
- Do not expose victim identity or precise location.
- Label community reports and AI assessments accurately.
- Require human review for important verification and publication decisions.
- Obtain explicit organization consent before public score disclosure.
- Provide correction and appeal mechanisms.

## 6.3 Accessibility and visual quality

- Responsive behavior across desktop, tablet and mobile.
- Keyboard-accessible controls.
- Accessible contrast and status labels.
- Reduced-motion support.
- Non-WebGL fallback for core visualizations.
- Text alternatives for maps, graphs and charts.
- Avoid using animation as the only way to convey state.

## 6.4 Observability

- Structured logs with sensitive data redacted.
- Correlation IDs across requests and jobs.
- Metrics for API errors and latency.
- Background job failure monitoring.
- WebSocket connection and replay metrics.
- Simulation event processing metrics.
- Audit records for security-sensitive workflows.

# 7. Dependency map

```text
Environment and Repository
          |
          v
Frontend/Backend Skeleton + CI
          |
          v
Identity and JWT Validation
          |
          v
RBAC + Tenant Isolation + Database Migrations
          |
          v
Reports + Evidence + Moderation + Audit
          |
          v
Threat Records + Public Feed
          |
          +-----------------------+
          |                       |
          v                       v
AI Intelligence             Awareness
          |                       |
          +-----------+-----------+
                      |
                      v
          Design System and App Shell
                      |
          +-----------+-----------+
          |                       |
          v                       v
      India Map              Threat Graph
          |
          v
Simulation Contracts and Engine
          |
          v
Live Visualization + WebSocket Replay
          |
          v
Enterprise Workspace
          |
          v
Assurance Methodology
          |
          v
Assessment Agent Prototype
          |
          v
Scoring + Certification
          |
          v
Pilot Hardening and Approval
```

The design system can be developed in parallel with backend work once the initial application shell exists. Do not delay security foundations for visual polish.

# 8. MVP scope control

## 8.1 Must-have for first public MVP

- Authentication and profiles.
- Roles and permissions.
- Report submission.
- Private evidence handling.
- Human moderation and verification.
- Public feed with clear status labels.
- Threat detail and provenance.
- Basic AI-assisted classification and duplicate suggestions, if safe and tested.
- Audit events.
- Privacy and abuse controls.

## 8.2 Controlled-pilot capabilities

- Awareness articles and quizzes.
- Token ledger and badges.
- India map with aggregated, clearly sourced data.
- Threat graph.
- Enterprise workspaces.
- Synthetic live simulations.
- Assurance workflow and isolated agent prototype, only after security gates.

## 8.3 Defer unless capacity and evidence justify them

- Publicly accessible advanced threat graph at national scale.
- Predictive threat forecasting claims.
- Full reward marketplace and automated sponsor fulfilment.
- Multiple AI model orchestration.
- High-volume streaming infrastructure.
- Kubernetes and microservices.
- Fully automated certification.
- Real-world attack replay.
- Unrestricted integrations with external company production environments.

# 9. Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| Solo developer overload | High | Narrow MVP, sprint gates, defer nonessential scope |
| Security work postponed | Critical | Make auth, RLS and tenant tests prerequisites |
| AI produces incorrect classifications | High | Human review, provenance and uncertainty labels |
| Evidence exposure | Critical | Private storage, server authorization and policy tests |
| India map implies false risk ranking | High | Coverage context, aggregation and sample-size safeguards |
| 3D harms usability/performance | Medium/High | Lazy load, fallback and device testing |
| Simulation appears to be real threat activity | High | Persistent simulation labels and synthetic data |
| WebSocket event loss | High | Sequence numbers, replay and snapshot recovery |
| Certification conflict of interest | Critical | Separation of duties and independent review |
| Assessment agent becomes a remote access path | Critical | Outbound-only, signed packages, least privilege and isolation |
| Scope creep | High | Change control and release-specific scope |

# 10. Weekly execution routine

At the start of each week:
1. Select one primary sprint outcome.
2. Confirm dependencies are ready.
3. Break large tasks into testable work items.
4. Identify the security and privacy implications.
5. Define the acceptance evidence before coding.

During the week:
1. Implement one vertical slice at a time.
2. Commit small, understandable changes.
3. Run relevant tests after each meaningful change.
4. Update API, schema and decision documents alongside code.
5. Record blockers rather than silently skipping them.

At the end of the week:
1. Demonstrate the working result.
2. Run tests and record actual outcomes.
3. Review security and accessibility implications.
4. Update task status honestly.
5. Carry unfinished work forward.
6. Re-estimate the next sprint using actual velocity.

# 11. What You Must Do

## First execution week

- [ ] Verify WSL 2, Podman Desktop, VS Code, Git, Node.js and Python.
- [ ] Record exact tool versions.
- [ ] Create the private GitHub repository.
- [ ] Create the repository skeleton.
- [ ] Add README, `.gitignore`, `.editorconfig` and `.env.example`.
- [ ] Create a JavaScript-only Next.js starter.
- [ ] Create a FastAPI starter.
- [ ] Add basic frontend and backend test commands.
- [ ] Add a simple GitHub Actions quality-check workflow.
- [ ] Confirm no `.ts` or `.tsx` files exist.
- [ ] Capture the first successful local run and CI result.

**Expected output:** A reproducible repository with frontend and backend starter applications and passing initial quality checks.

## Before starting feature development

- [ ] Reconcile Documents 01–09.
- [ ] Create a requirements-to-test traceability register.
- [ ] Identify all P0 requirements.
- [ ] Convert Database Design V2.0 into physical SQL migrations.
- [ ] Complete the first RBAC and tenant-isolation policies.
- [ ] Validate the OpenAPI contract.
- [ ] Approve the first vertical slice scope.

**Expected output:** A reviewed implementation baseline with explicit dependencies and measurable acceptance criteria.

# 12. Reporting template

Use this template at the end of each sprint:

```text
SPRINT:
PLANNED OBJECTIVE:

COMPLETED:
- 

NOT COMPLETED:
- 

BLOCKERS:
- 

TESTS EXECUTED:
- Command:
- Result:
- Evidence:

SECURITY CHECKS:
- 

DOCUMENTS UPDATED:
- 

KNOWN LIMITATIONS:
- 

NEXT SPRINT OBJECTIVE:
- 

STATUS:
- Drafted / Implemented / Tests-passed / Security-reviewed
```

Do not mark a test as passed unless it was actually run. Record command, environment, result and relevant evidence.

# 13. Current status and limitations

This is a proposed implementation roadmap, version 1.0.

No sprint is claimed to be completed. No environment installation, repository creation, code implementation, migration execution, test execution, security review or pilot approval is implied by this document.

Sprint durations and sequencing must be reviewed after the first technical work and adjusted to actual capacity, dependencies and risk.

# 14. Next document

**Document 10 — UI/UX Design System and Experience Specification**

It should define the visual identity in implementable detail:
- Brand system, typography, colors, spacing and elevation.
- Navigation and page hierarchy.
- 3D India map behavior and data states.
- Threat graph interactions.
- Live simulation canvas and node visual language.
- Transition and motion principles.
- Component library.
- Responsive and accessibility rules.
- Performance budgets and fallback behavior.
- Screen-by-screen wireframe requirements.

The design specification should be approved before building the full visual experience.
