# V**SURAKSHA** — Document 20
## Deployment, DevOps and Controlled Pilot Operations Specification

**Document ID:** VS-DOC-20  
**Version:** 1.0  
**Status:** Draft deployment and operations specification  
**Prepared:** 7 December 2026  
**Depends on:** Product Vision, Functional Requirements and MVP Scope, System Architecture, Database Design V2.0, Security & Authorization Specification, Documents 08–19  
**Completes:** The 20-document core preparation set

---

## 1. Purpose

This document defines how V**SURAKSHA** will be built, deployed, operated, monitored, recovered and introduced through a controlled pilot.

The objective is not to deploy every planned module at once. The objective is to establish a small, secure, observable and recoverable production foundation, then enable capabilities in controlled stages.

This specification covers:
- Environment strategy.
- Hosting and deployment topology.
- Frontend, API, database, storage and worker deployment.
- CI/CD and release controls.
- Configuration and secret management.
- Database migration operations.
- Domain, TLS and network security.
- Observability, alerting and operational dashboards.
- Backups, restore and disaster recovery.
- Incident response and operational ownership.
- Cost management and capacity planning.
- Feature flags and staged rollout.
- Pilot organization onboarding and support.
- Launch readiness, go/no-go and rollback.
- Post-pilot review and expansion criteria.

**Status discipline:** This is an operational design, not evidence that infrastructure has been provisioned, deployed, tested or approved.

## 2. Operational principles

1. **Secure by default:** private resources, least privilege and explicit authorization.
2. **Small initial footprint:** use a modular monolith and managed services where they reduce solo-operator burden.
3. **Reproducible releases:** every release maps to a commit, build and configuration version.
4. **No manual production drift:** infrastructure and configuration changes must be recorded.
5. **Observable behavior:** important workflows emit structured logs, metrics and traces without exposing secrets or personal data.
6. **Recoverability:** backups are useful only when restore has been tested.
7. **Controlled exposure:** launch with limited organizations, users and feature flags.
8. **Fail safely:** disable risky workflows when integrity, authorization or monitoring is uncertain.
9. **Privacy-aware operations:** production data is not copied casually into development environments.
10. **Honest communication:** distinguish service availability, data freshness, AI confidence and assessment status.

## 3. Recommended deployment strategy

### 3.1 Architecture for the initial pilot

Use a modular monolith with independently deployable supporting processes where necessary.

```text
Users / Browsers
      |
      v
HTTPS / DNS / CDN / WAF
      |
      +----------------------+
      |                      |
      v                      v
Next.js Web App          FastAPI API
                             |
              +--------------+----------------+
              |              |                |
              v              v                v
         Supabase DB    Supabase Storage   Worker / Queue
         PostgreSQL      Private evidence   Async jobs
              |              |                |
              +--------------+----------------+
                             |
                    AI / Intelligence jobs
                             |
                    WebSocket event gateway
                             |
                 Simulation event processing

Company Environment
      |
      v
V**SURAKSHA** Assessment Agent
      |
      +---- outbound authenticated mTLS ----> Agent service/API
```

This is a logical topology. The actual hosting provider, network boundaries and service products must be selected and documented before deployment.

### 3.2 Deployment units

| Unit | Responsibility | Initial deployment approach |
|---|---|---|
| Web frontend | Public and enterprise UI | Managed Next.js hosting |
| API | Authentication context, domain services, authorization | Managed Python application/container hosting |
| Worker | AI jobs, notifications, cleanup and asynchronous tasks | Separate worker process |
| Database | PostgreSQL | Managed Supabase project |
| Evidence storage | Private evidence objects | Supabase Storage private buckets |
| Realtime gateway | Authorized simulation event delivery | API-integrated or separate managed service |
| Agent service | Enrollment, package and result protocol | Restricted backend service |
| Observability | Logs, metrics, traces and error reporting | Managed monitoring plus application instrumentation |

Avoid splitting every domain module into microservices during the pilot. That would increase deployment, networking, observability and operational complexity without proving product value.

## 4. Environment strategy

Maintain strict separation between environments.

### 4.1 Local development

Purpose:
- Daily feature development.
- Unit and integration tests.
- Synthetic data.
- Local service orchestration.

Controls:
- No production secrets.
- No production customer evidence.
- Local-only or development Supabase project.
- Test accounts and fictional organizations.
- Documented setup and teardown.

### 4.2 Continuous integration

Purpose:
- Automated quality and security checks.
- Build reproducibility.
- Migration and contract validation.

Controls:
- Ephemeral or isolated test resources.
- Short-lived credentials where supported.
- No production database access.
- No deployment permissions in ordinary pull-request jobs.
- Artifacts retained according to policy.

### 4.3 Staging

Purpose:
- Production-like release validation.
- User acceptance testing.
- Integration and operational rehearsal.

Controls:
- Separate Supabase project.
- Separate Storage buckets.
- Separate OAuth/API credentials.
- Separate signing and agent identities.
- Synthetic or explicitly authorized test data.
- Restricted access.
- Monitoring and backup configuration representative of production.

### 4.4 Production / pilot

Purpose:
- Controlled access by approved pilot users and organizations.

Controls:
- Strong authentication and MFA for privileged accounts.
- Private evidence buckets.
- RLS and backend authorization.
- Restricted administrative access.
- Production secrets held in managed secret storage.
- Audit and security monitoring.
- Backup and restore plan.
- Incident response contacts.
- Feature flags and rollback capability.

### 4.5 Environment matrix

| Resource | Local | CI | Staging | Pilot production |
|---|---|---|---|---|
| Database | Local/test | Ephemeral | Separate project | Dedicated project |
| Storage | Local/test bucket | Test bucket | Staging private bucket | Production private bucket |
| Auth | Test config | Test config | Staging auth | Production auth |
| Secrets | Local ignored file | CI secret store | Secret store | Production secret store |
| Data | Synthetic | Synthetic | Synthetic/approved | Authorized pilot data |
| Agent identity | Test only | Test only | Staging identity | Per-customer identity |
| Monitoring | Local logs | CI artifacts | Full test telemetry | Operational telemetry |

Never reuse production agent certificates, signing keys, service-role keys or storage credentials in lower environments.

## 5. Hosting and provider selection

### 5.1 Selection criteria

Evaluate providers using:
- Region and data residency requirements.
- Security certifications and contractual terms.
- Availability and support commitments.
- Backup and restore capabilities.
- Network and private connectivity options.
- Secret management.
- Logs and metrics export.
- Deployment and rollback support.
- Pricing and usage limits.
- Exit and data-export strategy.

Do not choose a provider only because its free tier is attractive. Verify current limits, terms and production suitability before committing.

### 5.2 Suggested pilot hosting pattern

A reasonable initial pattern is:
- Next.js frontend on a managed frontend platform.
- FastAPI API and worker on a managed container/application platform.
- Supabase PostgreSQL, Auth and private Storage.
- Managed secrets for production credentials.
- Sentry/OpenTelemetry-compatible monitoring.
- GitHub repository and Actions for CI/CD.

This is a candidate pattern, not a final vendor contract or approved production architecture.

### 5.3 Region and data residency

Before production:
1. Identify the legal entity operating the platform.
2. Identify user and organization data categories.
3. Determine applicable privacy, cybersecurity and contractual obligations.
4. Confirm hosting and backup regions.
5. Review cross-border transfers and subprocessors.
6. Publish appropriate privacy notices and agreements.
7. Obtain legal review where required.

Do not claim a particular regulatory compliance status without a formal assessment.

## 6. Domain, TLS and network controls

### 6.1 Domain setup

- Register and control the primary domain through an organization-controlled account.
- Enable registrar MFA and domain lock where available.
- Keep recovery contacts current.
- Document DNS ownership and change approval.
- Separate staging and production hostnames.
- Avoid exposing internal service hostnames.

Example naming pattern (illustrative only):
- `www.example-domain`
- `app.example-domain`
- `api.example-domain`
- `staging.example-domain`

Replace examples with the domain actually registered by the project.

### 6.2 TLS

- Enforce HTTPS.
- Redirect HTTP to HTTPS.
- Use valid certificates and automated renewal.
- Set secure cookie attributes.
- Use appropriate HSTS policy after validating subdomain and deployment requirements.
- Avoid mixed content.
- Restrict TLS versions and ciphers according to hosting provider guidance.
- Monitor certificate expiry.

### 6.3 Network exposure

- Expose only required public entry points.
- Keep databases and internal worker interfaces non-public where supported.
- Restrict administrative endpoints.
- Use provider firewall/security-group controls.
- Restrict assessment-agent destinations.
- Do not create inbound access from V**SURAKSHA** into customer environments for the initial agent design.
- Validate WebSocket origin, authentication and tenant authorization.

Outbound-only agent connectivity is a design requirement, but its security depends on the complete agent protocol and local isolation controls.

## 7. CI/CD pipeline

### 7.1 Branch strategy

A simple solo-developer model:
- `main`: releasable code.
- Short-lived feature branches.
- Pull request or equivalent review checkpoint before merge.
- Release tags for deployable versions.

Avoid long-lived unintegrated branches.

### 7.2 Pull request pipeline

Recommended sequence:
1. Formatting and linting.
2. JavaScript frontend tests.
3. Python unit tests.
4. Schema and contract validation.
5. Database migration tests.
6. RLS and authorization regression tests.
7. Dependency and secret scanning.
8. Build frontend and backend images/artifacts.
9. Container/configuration scanning where applicable.
10. Publish test and build evidence.

A failed required check blocks merge.

### 7.3 Staging deployment

- Trigger from approved commit or release candidate.
- Deploy immutable build artifacts.
- Apply reviewed migrations.
- Run smoke tests.
- Run critical end-to-end flows.
- Confirm telemetry and error reporting.
- Obtain pilot owner acceptance before production promotion.

### 7.4 Production promotion

- Promote the same artifact tested in staging.
- Record release tag, commit and artifact digest.
- Require explicit approval.
- Confirm backup and rollback readiness.
- Apply migrations using a controlled process.
- Deploy application services.
- Run post-deploy smoke tests.
- Enable features gradually.

Do not rebuild different artifacts for production if the tested artifact can be promoted.

### 7.5 CI/CD permissions

- Use least-privilege workflow permissions.
- Separate test and deployment credentials.
- Protect production environments with approval gates.
- Pin third-party actions to reviewed versions/commit SHAs where appropriate.
- Avoid printing secrets in logs.
- Restrict deployment workflows to trusted branches/tags.
- Rotate credentials if exposed.

### 7.6 Example pipeline stages

```text
Commit / Pull Request
        |
        v
Lint + Format + Unit Tests
        |
        v
Contract + Migration + RLS Tests
        |
        v
Security / Dependency / Secret Scans
        |
        v
Build Immutable Artifacts
        |
        v
Deploy to Staging
        |
        v
Smoke + E2E + Operational Checks
        |
        v
Approval
        |
        v
Promote Same Artifact to Pilot
        |
        v
Post-deploy Verification
```

## 8. Configuration and secret management

### 8.1 Configuration categories

Separate:
- Public frontend configuration.
- Backend non-secret configuration.
- Environment-specific configuration.
- Credentials and secrets.
- Cryptographic keys and certificates.
- Customer-specific agent identities.

### 8.2 Secret handling

- Never commit secrets to Git.
- Never expose service-role keys to browser code.
- Never place private keys in frontend environment variables.
- Store production secrets in a managed secret store.
- Restrict access by environment and service identity.
- Rotate credentials on a defined schedule and after suspected exposure.
- Record secret ownership and rotation procedure.
- Mask secrets in logs and build output.
- Use separate credentials for staging and production.

### 8.3 Key and certificate lifecycle

For assessment agent and signing infrastructure:
- Define key owners and custodians.
- Separate signing keys from transport certificates.
- Store private keys in a protected key-management environment.
- Use per-agent identities.
- Support issuance, rotation, expiry, revocation and deactivation.
- Audit administrative key operations.
- Document emergency revocation.
- Test revocation propagation.
- Never reuse a global shared agent private key across customers.

Cryptographic protocol and key-management design require specialist review before production use.

### 8.4 Environment variable policy

Maintain a documented variable register:
- Name.
- Purpose.
- Environment.
- Secret/non-secret classification.
- Owner.
- Required/optional.
- Rotation requirement.
- Consumer service.

Do not place actual secret values in the documentation or repository.

## 9. Database and storage operations

### 9.1 Database deployment

- Use separate projects for staging and production.
- Restrict database administration.
- Use reviewed migration files.
- Back up before high-risk schema changes.
- Avoid manual schema edits that are not captured in migrations.
- Monitor connection count, query latency, storage and errors.
- Review slow queries and index use.
- Apply least privilege to service accounts.

### 9.2 Migration release procedure

1. Review migration and data impact.
2. Run against a clean database.
3. Run against a representative prior schema.
4. Validate RLS and constraints.
5. Back up production.
6. Apply during an approved window if required.
7. Verify schema version.
8. Run smoke tests.
9. Monitor errors and query behavior.
10. Use forward-fix or documented rollback strategy if failure occurs.

Use expand-and-contract migrations for changes that need compatibility between old and new application versions.

### 9.3 Storage operations

- Keep evidence buckets private.
- Use server-side authorization for object access.
- Use short-lived signed URLs only when needed.
- Enforce file type, size and content validation.
- Avoid public object paths for private evidence.
- Monitor storage growth and failed uploads.
- Reconcile orphaned objects and metadata.
- Apply retention and deletion policies.
- Test restore and deletion behavior.

Storage object operations and database metadata changes are not one atomic transaction. Use explicit upload states and reconciliation jobs.

## 10. Application deployment

### 10.1 Frontend

- Build with the approved JavaScript-only stack.
- Use production build mode.
- Keep private credentials out of client bundles.
- Configure security headers through hosting/platform configuration.
- Validate canonical URLs and redirect behavior.
- Use error boundaries and fallback UI.
- Deploy immutable releases where possible.
- Monitor Core Web Vitals and client errors.

### 10.2 FastAPI backend

- Run with production server configuration.
- Validate environment at startup.
- Fail closed if required security configuration is missing.
- Configure trusted proxy behavior correctly.
- Set request size and timeout limits.
- Use structured logs.
- Apply rate limits.
- Ensure health endpoints do not disclose secrets or internal details.
- Gracefully handle shutdown and worker draining.

### 10.3 Background workers

- Separate queue consumers from web request handling.
- Make jobs idempotent where possible.
- Use bounded retries and dead-letter handling.
- Record job attempts and failure reasons.
- Avoid logging private payloads.
- Provide a safe replay procedure.
- Monitor queue depth and oldest job age.

### 10.4 WebSocket and simulation services

- Authenticate connection establishment.
- Authorize each subscription against run and tenant ownership.
- Validate origin.
- Enforce connection and message limits.
- Handle reconnect and sequence replay.
- Avoid trusting client-supplied event state.
- Monitor active connections, dropped events and resync frequency.
- Ensure a compromised browser cannot forge authoritative results.

## 11. Observability

### 11.1 Three pillars

**Logs**
- Structured events.
- Timestamp and severity.
- Request/correlation ID.
- Service and release version.
- Actor/resource identifiers only where appropriate.
- No secrets or unnecessary personal content.

**Metrics**
- Request rate, latency and error rate.
- Database performance.
- Queue depth and job failures.
- Storage upload/download failures.
- WebSocket connection and event delivery.
- Authentication and authorization denials.
- AI job latency and abstention rate.
- Simulation run outcomes.
- Agent connectivity and result validation failures.

**Traces**
- Trace API requests across application and worker boundaries.
- Use correlation IDs for asynchronous workflows.
- Avoid placing evidence text, credentials or personal data in span attributes.

### 11.2 Operational dashboards

Recommended dashboards:
1. Platform health.
2. API and frontend performance.
3. Database and storage.
4. Worker/AI job health.
5. Security and authorization events.
6. Simulation event delivery.
7. Assessment agent connectivity and protocol health.
8. Pilot usage and support.

### 11.3 Alerting

Alert on actionable conditions:
- Sustained elevated 5xx rate.
- Critical endpoint latency degradation.
- Database availability or connection exhaustion.
- Storage failures.
- Queue backlog beyond agreed threshold.
- Repeated authentication abuse.
- Suspected cross-tenant access attempt patterns.
- Unexpected admin privilege changes.
- Certificate expiry or revocation failure.
- Agent result signature/nonce validation failures.
- Backup failure.
- Monitoring pipeline failure.

Every alert needs an owner, severity, runbook and escalation path. Avoid noisy alerts that nobody acts on.

### 11.4 Health checks

Provide separate checks:
- Liveness: process is running.
- Readiness: service can accept work safely.
- Dependency status: required dependencies available.

Do not expose detailed dependency credentials, internal addresses or stack traces through public health endpoints.

## 12. Backup and disaster recovery

### 12.1 Data inventory

Identify:
- PostgreSQL data.
- Supabase Storage evidence.
- User-uploaded content.
- Assessment reports.
- Audit events.
- Configuration and infrastructure definitions.
- Cryptographic key backups/escrow where appropriate.
- Source code and release artifacts.

Back up each category according to its recovery needs. A database backup alone does not restore the entire platform.

### 12.2 Backup policy

Define:
- Backup frequency.
- Retention period.
- Encryption.
- Storage region.
- Access controls.
- Integrity verification.
- Restore testing frequency.
- Deletion and expiry.
- Responsible owner.

Use provider-supported backups and independent exports where risk and cost justify them. Verify current provider capabilities and plan limits.

### 12.3 RPO and RTO

- **RPO:** maximum acceptable data loss measured in time.
- **RTO:** maximum acceptable time to restore service.

Set targets after assessing pilot impact, data volume, provider capabilities and cost. Do not invent targets and present them as achieved.

### 12.4 Restore exercise

At minimum:
1. Select a documented backup.
2. Restore into an isolated environment.
3. Verify schema and migration state.
4. Verify representative records.
5. Verify evidence object availability and metadata linkage.
6. Verify access controls.
7. Run critical smoke tests.
8. Record elapsed recovery time and data-loss window.
9. Document gaps and corrective actions.

A backup that has never been restored is an unverified recovery assumption.

### 12.5 Disaster scenarios

Prepare for:
- Accidental data deletion.
- Faulty migration.
- Credential compromise.
- Storage outage.
- Database outage.
- Hosting provider outage.
- Malicious deployment.
- Lost signing key.
- Compromised assessment agent.
- Ransomware or destructive account takeover.

## 13. Incident response operations

### 13.1 Incident categories

- Security incident.
- Privacy/data exposure incident.
- Availability incident.
- Data integrity incident.
- AI/ML quality incident.
- Assessment agent compromise.
- Certification or scoring integrity incident.
- Third-party/provider incident.

### 13.2 Response lifecycle

`Detect → Triage → Contain → Preserve Evidence → Eradicate → Recover → Notify as Required → Review`

### 13.3 Initial response checklist

1. Record incident time and reporter.
2. Identify affected services, tenants and data classes.
3. Assign severity and incident lead.
4. Preserve relevant logs and evidence.
5. Contain the issue without destroying forensic evidence.
6. Disable affected feature or credential if necessary.
7. Determine whether customer or authority notification is required.
8. Restore service safely.
9. Verify integrity and access boundaries.
10. Complete post-incident review and corrective actions.

### 13.4 Kill switches

Provide controlled ability to disable:
- Public report publication.
- Evidence downloads.
- AI processing.
- Public simulations.
- Enterprise simulation execution.
- Assessment package issuance.
- Agent enrollment.
- Agent result acceptance.
- Certification publication.
- Reward claims.

Kill switches must be access-controlled, audited and tested. They must not silently delete evidence or erase audit history.

### 13.5 Incident communications

Communications must be factual:
- What is known.
- What is not yet known.
- Which services/data may be affected.
- What actions have been taken.
- What users or organizations should do.
- When the next update will be provided.

Do not speculate about impact before evidence supports it.

## 14. Security operations

- Review privileged access regularly.
- Review organization memberships and invitations.
- Monitor unusual export/download activity.
- Monitor repeated authorization failures.
- Rotate exposed credentials immediately.
- Maintain dependency and patch inventory.
- Review security alerts and findings.
- Verify audit coverage for sensitive actions.
- Keep incident response contacts current.
- Conduct periodic tabletop exercises.
- Review agent identities and certificates.
- Revoke inactive or compromised agents.
- Review publication and certification permissions.

## 15. Cost management and capacity planning

### 15.1 Cost categories

Track:
- Frontend hosting and bandwidth.
- Backend compute.
- Database plan and storage.
- Evidence object storage and egress.
- AI inference and embedding costs.
- Worker/queue services.
- Monitoring and log retention.
- Domain and certificates if paid.
- Security testing and independent review.
- Backup/export storage.
- Support and operational time.

### 15.2 Cost controls

- Set provider budget alerts.
- Monitor daily and monthly spend.
- Apply upload size limits.
- Apply rate limits.
- Cache safe public read models.
- Use background processing for expensive work.
- Avoid unnecessary model calls.
- Retain logs according to policy.
- Expire temporary artifacts.
- Limit simulation concurrency.
- Set per-tenant usage quotas.
- Review cost per active user, report and simulation run.

### 15.3 AI cost controls

- Use rules and smaller baseline models where adequate.
- Route only appropriate tasks to larger models.
- Cache deterministic analysis where safe.
- Bound input size and output tokens.
- Set retry limits.
- Track cost per analysis job.
- Do not send private enterprise content to external AI providers without explicit authorization, approved contracts and privacy review.

### 15.4 Capacity planning

Use pilot telemetry to establish:
- Concurrent active users.
- Reports per day.
- Evidence volume.
- AI jobs per hour.
- Simulation concurrency.
- WebSocket connections.
- Database query load.
- Storage growth.

Scale based on measured bottlenecks, not speculative user counts.

## 16. Feature flags and staged rollout

Use feature flags for risky or incomplete modules:
- AI analysis.
- Public publication.
- Awareness rewards.
- Public simulation catalogue.
- Enterprise workspace.
- Live enterprise simulations.
- Agent enrollment.
- Assessment execution.
- Score visibility.
- Certification publication.

Flag rules:
- Server-side authorization remains authoritative.
- A hidden UI is not a security control.
- Flag changes are audited.
- Default sensitive features to off.
- Support tenant-specific pilot enablement.
- Include emergency disable behavior.
- Remove obsolete flags after stable rollout.

## 17. Controlled pilot strategy

### 17.1 Pilot philosophy

The initial pilot is intentionally limited. It validates workflows, trust, safety, support and operational assumptions before broad public launch.

Start with a small number of explicitly approved participants. Do not recruit organizations into security testing without clear authorization and scope.

### 17.2 Pilot stages

**Stage 0 — Internal readiness**
- Internal test users.
- Synthetic data.
- Security and recovery checks.
- No public claims of certification.

**Stage 1 — Closed public-platform pilot**
- Small invited user group.
- Report submission and moderation.
- Limited awareness content.
- Human-reviewed publication.
- No open-ended public allegation feed.

**Stage 2 — Enterprise workflow pilot**
- One or a small number of authorized organizations.
- Private workspace.
- Synthetic defensive simulations.
- Tenant isolation and support validation.
- No public score disclosure without consent.

**Stage 3 — Assurance methodology pilot**
- Only after agent and assessment methodology review.
- Explicit organization authorization.
- Narrow assessment scope.
- Synthetic scenarios.
- Confidential reports.
- Independent expert oversight.
- No certification badge until formal criteria and governance are approved and passed.

**Stage 4 — Expansion decision**
- Review pilot evidence.
- Resolve major defects.
- Reassess operational capacity.
- Approve or defer broader rollout.

### 17.3 Pilot onboarding

For each organization:
1. Verify legal identity and authorized representative.
2. Document pilot purpose.
3. Define product and tenant scope.
4. Agree data categories and permitted processing.
5. Agree support and incident contacts.
6. Configure tenant and user roles.
7. Explain privacy and publication defaults.
8. Test access boundaries.
9. Obtain written authorization for any security assessment.
10. Record acceptance and exit conditions.

### 17.4 Pilot support

Define:
- Support channel.
- Support hours.
- Severity definitions.
- Expected response windows.
- Escalation contact.
- Security incident contact.
- Maintenance communication.
- Feedback process.

Do not promise 24/7 support unless it is staffed and operational.

## 18. Launch readiness checklist

### Product
- [ ] P0 requirements approved.
- [ ] Critical user journeys pass.
- [ ] Public and enterprise experiences are clearly separated.
- [ ] Demo and verified intelligence are visibly distinguished.
- [ ] Publication and consent rules work.

### Security and privacy
- [ ] Authentication and authorization reviewed.
- [ ] Cross-tenant tests pass.
- [ ] Evidence storage is private.
- [ ] Secrets are not exposed.
- [ ] Audit events cover sensitive actions.
- [ ] Privacy and data-flow review complete.
- [ ] Critical/high release-blocking findings resolved or release blocked.
- [ ] Agent security review complete before customer deployment.

### Engineering
- [ ] CI pipeline passes.
- [ ] Release artifact is versioned.
- [ ] Migrations tested.
- [ ] Staging smoke tests pass.
- [ ] Rollback/forward-fix procedure documented.
- [ ] Monitoring and alerts work.

### Operations
- [ ] Backup configured.
- [ ] Restore test completed.
- [ ] Incident response plan available.
- [ ] Kill switches tested.
- [ ] Support owner assigned.
- [ ] Provider and domain ownership secured.
- [ ] Cost alerts configured.

### Pilot governance
- [ ] Pilot organization approved.
- [ ] Scope and authorization documented.
- [ ] Consent and confidentiality terms agreed.
- [ ] User onboarding material prepared.
- [ ] Pilot exit criteria defined.
- [ ] Go/no-go decision recorded.

## 19. Go/no-go decision

A go decision requires:
- Evidence that all mandatory gates are satisfied.
- No unresolved critical security issue.
- No unresolved cross-tenant isolation failure.
- Recovery capability appropriate to pilot scope.
- Clear ownership for incidents and support.
- Explicit approval by the accountable project owner and required independent reviewers.

A no-go decision is appropriate when:
- Authorization boundaries are uncertain.
- Sensitive evidence may be exposed.
- Audit or recovery is unavailable.
- Agent protocol integrity is unvalidated.
- Certification governance is incomplete.
- The team cannot support the pilot safely.

Schedule pressure is not a reason to waive foundational security controls.

## 20. Post-deployment verification

After every production release:
1. Confirm deployed commit and artifact digest.
2. Confirm service health and readiness.
3. Run authentication smoke test.
4. Run authorized and denied access smoke tests.
5. Verify evidence remains private.
6. Verify background jobs.
7. Verify audit events.
8. Verify monitoring and alerts.
9. Review error rates and latency.
10. Confirm feature flags match approved rollout.
11. Record deployment result and approver.

## 21. Pilot metrics and review

Measure:
- Active users and organizations.
- Report completion and abandonment.
- Time to first moderation review.
- Percentage of reports needing clarification.
- Verification correction/appeal rate.
- AI recommendation acceptance and override rates.
- Awareness quiz completion and learning outcomes.
- Simulation completion and event delivery reliability.
- Enterprise user task success.
- Support requests and resolution time.
- Security incidents and access-control failures.
- Infrastructure and AI cost per workflow.

Do not optimize for raw report volume or leaderboard activity alone. Quality, accuracy, safety and trust are more important.

### 21.1 Pilot review cadence

Suggested:
- Daily operational review during first rollout days.
- Weekly product, defect and support review.
- Monthly security/privacy/cost review.
- Formal stage-gate review before adding organizations or sensitive capabilities.

Cadence should match actual staffing; do not create a schedule that cannot be maintained.

## 22. Solo-operator operating model

Because the initial team is one developer, keep operations manageable:

- Prefer managed database, storage and hosting.
- Avoid unnecessary microservices.
- Automate routine tests and deployments.
- Keep a short, maintained runbook.
- Limit pilot scope and support hours.
- Do not operate high-risk assessment workflows without independent review.
- Use feature flags to stage capability.
- Schedule maintenance and recovery exercises.
- Maintain a known-issues register.
- Bring in independent specialists for penetration testing, cryptographic review, legal/privacy review and certification governance.

A solo developer can build a credible pilot, but cannot personally provide every independent assurance function.

## 23. Runbook inventory

Create and maintain runbooks for:
1. Production deployment.
2. Application rollback.
3. Database migration failure.
4. Database restore.
5. Storage object recovery.
6. Credential rotation.
7. Suspected account compromise.
8. Suspected cross-tenant access.
9. Evidence exposure.
10. AI pipeline disable/re-enable.
11. Simulation service outage.
12. WebSocket event replay failure.
13. Agent certificate revocation.
14. Agent compromise.
15. Assessment result integrity failure.
16. Certification publication withdrawal.
17. Provider outage.
18. Cost anomaly.
19. Security incident communication.
20. Pilot organization offboarding.

Each runbook must include prerequisites, authorization, exact steps, verification, rollback and escalation.

## 24. What You Must Do

### Phase A — Select and provision environments

1. Confirm hosting providers against region, security, support and cost criteria.
2. Create separate staging and production projects.
3. Secure the domain and registrar account.
4. Configure TLS and network exposure.
5. Set up production secret management.
6. Record provider ownership and recovery contacts.

**Expected output:** Environment inventory, provider decision record and infrastructure diagram.

### Phase B — Build CI/CD

1. Configure GitHub branch protections.
2. Add lint, unit, integration and security checks.
3. Add migration and RLS regression tests.
4. Build immutable frontend/backend artifacts.
5. Deploy to staging automatically after approved merge.
6. Require explicit production promotion approval.

**Expected output:** Working CI pipeline and staging deployment evidence.

### Phase C — Operational readiness

1. Configure structured logs, metrics and traces.
2. Create operational dashboards.
3. Configure actionable alerts.
4. Configure database and storage backups.
5. Perform a restore exercise.
6. Write incident response and rollback runbooks.
7. Test emergency kill switches.

**Expected output:** Monitoring, backup/restore report and operational runbook set.

### Phase D — Controlled pilot

1. Select a small, suitable pilot cohort.
2. Verify organization identity and authorization.
3. Agree scope, privacy and support terms.
4. Enable only approved modules.
5. Monitor daily during initial rollout.
6. Record defects, incidents and feedback.
7. Hold a formal expansion review.

**Expected output:** Pilot plan, onboarding records, weekly reports and stage-gate decision.

### Immediate first task

Create a **deployment environment inventory** before provisioning anything. List every environment, service, provider, region, owner, secret category, data type, access policy and backup responsibility. This prevents accidental mixing of staging and production resources.

## 25. Open decisions

- Final frontend and backend hosting providers.
- Hosting and backup regions.
- Applicable legal/privacy obligations and review owner.
- Production support hours and escalation commitments.
- Pilot cohort size and duration.
- RPO and RTO.
- Backup frequency and retention.
- Monitoring/log retention and cost.
- Agent PKI and signing-key custody.
- Independent penetration-testing provider.
- Certification governance and reviewer independence.
- Public launch criteria after the controlled pilot.

## 26. Status and limitations

**Status: Draft deployment, DevOps and pilot operations specification v1.0.**

This document completes the recommended 20-document core preparation set. It does not mean the platform is implemented, deployed, secure, compliant, independently certified or pilot-ready.

No hosting provider has been provisioned by this document. No CI/CD pipeline, production secret store, domain, monitoring stack, backup schedule, restore exercise or incident response drill is claimed as completed.

Provider capabilities, pricing, region availability, contractual terms, legal obligations and recovery targets must be verified before production selection. High-risk agent and certification workflows require independent security and governance review.

---

## 27. Completion of the core preparation set

The 20-document preparation set now provides a coordinated baseline across:

1. Product vision and scope.
2. Database design and data governance.
3. API contracts and implementation.
4. Security and authorization.
5. Workflows and state machines.
6. System architecture.
7. Functional requirements and MVP scope.
8. Technical stack and repository engineering.
9. Implementation plan and sprint breakdown.
10. UI/UX design system and experience.
11. Screen inventory and interaction blueprints.
12. Frontend component architecture.
13. Database physical schema and SQL migration specification — planned follow-up refinement.
14. API implementation specification.
15. AI/ML intelligence architecture and evaluation.
16. Threat intelligence data model and provenance.
17. Simulation engine and live event tracking.
18. Assessment agent technical specification.
19. Testing, QA and security validation.
20. Deployment, DevOps and pilot operations.

**Important reconciliation note:** The earlier preparation sequence has a numbering gap at Document 13. The database physical schema and SQL migration specification remains an identified engineering follow-up; it is not silently represented as completed by this document. The core set is complete as a preparation baseline, but implementation-ready artifacts still need reconciliation, detailed SQL/OpenAPI validation, and security review.

## 28. Recommended next phase: engineering execution

Do not create more planning documents indefinitely. Start implementation with a controlled foundation milestone:

1. Reconcile requirements, architecture, API and database documents.
2. Create the GitHub repository and JavaScript-only frontend skeleton.
3. Create the FastAPI backend skeleton.
4. Provision isolated development Supabase resources.
5. Implement authentication context and authorization.
6. Implement and test tenant isolation before feature expansion.
7. Establish migrations, RLS and private evidence storage.
8. Add CI checks and staging deployment.
9. Build the first end-to-end report-to-moderation workflow.
10. Review progress against acceptance evidence, not document count.

**Definition of transition:** Planning is complete enough to begin a small implementation milestone. It is not proof that every technical detail is final. Reconcile contradictions and validate high-risk assumptions as part of engineering, rather than treating the documents as unquestionable specifications.
