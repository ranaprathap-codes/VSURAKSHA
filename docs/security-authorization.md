# V**SURAKSHA** — Security and Authorization Specification

**Document ID:** VS-SEC-005  
**Version:** 1.0  
**Status:** Proposed baseline — implementation and validation pending  
**Product:** V**SURAKSHA**  
**Architecture:** Next.js (JavaScript only), FastAPI, PostgreSQL/Supabase, Supabase Auth, Supabase Storage  
**Launch model:** Controlled pilot  
**Development model:** Solo developer initially

---

# 1. Purpose

This document defines the security architecture, authorization model, trust boundaries, privacy controls, threat mitigations, and security validation requirements for V**SURAKSHA**.

V**SURAKSHA** handles several categories of sensitive information:

- User identities and account information.
- Cyber incident and scam reports.
- Uploaded evidence and attachments.
- Private vulnerability disclosures.
- Enterprise incident information.
- Confidential assessment results.
- Security assessment agent identities and credentials.
- Certification decisions and audit records.

The platform must protect this information from unauthorized access, tampering, accidental disclosure, abuse, and cross-tenant exposure.

## 1.1 Security objectives

1. Confidentiality — information is accessible only to authorized users and services.
2. Integrity — reports, evidence, assessment results, and decisions cannot be silently modified.
3. Availability — core services remain usable during failures and attacks.
4. Accountability — sensitive operations are attributable to an authenticated identity.
5. Privacy — personal and enterprise information is collected and retained only when necessary.
6. Tenant isolation — one organization cannot access another organization's private information.
7. Assessment integrity — certification decisions are evidence-based and independently reviewed.
8. Transparency — users can understand how reports are reviewed and how certification works.

---

# 2. Security principles

V**SURAKSHA** must follow these principles:

| Principle | Required implementation |
|---|---|
| Least privilege | Give every user, service and agent only the permissions it needs |
| Deny by default | Requests are rejected unless explicitly authorized |
| Zero trust | Verify identity and authorization at every sensitive boundary |
| Defense in depth | Use multiple independent security controls |
| Separation of duties | Separate reporting, moderation, assessment and certification approval |
| Data minimization | Collect and transmit only required information |
| Secure by default | Private information remains private unless explicitly approved for publication |
| Fail securely | Errors must not expose data or grant access |
| Accountability | Record sensitive actions in an audit trail |
| Human oversight | AI recommendations do not replace accountable human decisions |

---

# 3. System trust boundaries

## 3.1 Major trust zones

**Zone A — Public users**

- Visitors.
- Registered users.
- Contributors.
- Security researchers.

Assume all submitted text, URLs, attachments and metadata may be malicious or inaccurate.

**Zone B — V**SURAKSHA** application**

- Next.js frontend.
- FastAPI backend.
- Authentication and authorization middleware.
- Application services.

The backend is responsible for enforcing permissions. The frontend must never be treated as a security boundary.

**Zone C — Data infrastructure**

- Supabase PostgreSQL.
- Supabase Auth.
- Supabase Storage.
- Background workers.
- Audit records.

Sensitive information must be protected by database permissions, row-level security, application authorization and storage policies.

**Zone D — AI processing**

- Classification services.
- Summarization.
- Similarity and duplicate detection.
- Threat correlation.
- Risk assessment.

AI inputs are untrusted. Model output is advisory and must be validated before it influences important decisions.

**Zone E — Enterprise environments**

- Company-hosted assessment agents.
- Organization-controlled detection systems.
- Synthetic assessment scenarios.
- Confidential results.

V**SURAKSHA** must not assume that an enterprise agent has unrestricted access to company systems.

**Zone F — Human governance**

- Moderators.
- Security analysts.
- Assessment reviewers.
- Independent cybersecurity experts.
- Platform administrators.

Administrative privileges must be scoped, reviewed and audited.

## 3.2 Trust-boundary diagram

```mermaid
flowchart TB
    U[Public Users and Researchers]
    F[Next.js Frontend]
    B[FastAPI Backend]
    A[Authentication and Authorization]
    DB[(Supabase PostgreSQL)]
    ST[(Private Supabase Storage)]
    AI[AI and Intelligence Services]
    W[Background Workers]
    E[Enterprise Environment]
    AG[Company-hosted Assessment Agent]
    G[Assessment and Certification Governance]

    U --> F
    F --> B
    B --> A
    A --> DB
    B --> ST
    B --> AI
    AI --> W
    W --> DB
    E --> AG
    AG -->|Authenticated outbound connection| B
    B --> G
    G --> DB
```

All arrows crossing a trust boundary require explicit authentication, authorization, validation and logging appropriate to the operation.

---

# 4. Data classification

Every stored object must have an appropriate classification.

| Classification | Examples | Default access |
|---|---|---|
| Public | Approved awareness articles, published threat alerts | Public |
| Internal | Internal operational notes, non-sensitive configuration | Authorized staff |
| Confidential | User reports, private enterprise incidents, assessment reports | Explicitly authorized users |
| Restricted | Vulnerability evidence, credentials, private keys, sensitive personal data | Very limited authorized access |

## 4.1 Handling rules

**Public data**
- Publish only after required review.
- Remove personal and victim-identifying details.
- Do not expose unverified allegations as facts.

**Internal data**
- Restrict access to authorized staff.
- Avoid embedding secrets in logs or error messages.

**Confidential data**
- Require authentication and resource-level authorization.
- Enforce organization boundaries.
- Use private storage.
- Apply appropriate retention rules.

**Restricted data**
- Avoid collecting it wherever possible.
- Encrypt sensitive material.
- Restrict access to explicitly authorized personnel.
- Record access and modification events.
- Define secure deletion and incident procedures.

## 4.2 Data minimization

The platform must not request:

- Bank passwords.
- UPI PINs.
- OTPs.
- Full payment-card security codes.
- Unnecessary identity documents.
- Unnecessary production customer datasets.

If a user uploads sensitive information accidentally, provide a controlled removal and incident-handling process.

---

# 5. Authentication architecture

## 5.1 Authentication provider

Use **Supabase Auth** as the initial authentication provider.

Responsibilities:

- Account registration.
- Login and logout.
- Session management.
- Email verification.
- Password reset.
- Token issuance.
- Supported multi-factor authentication.

Do not implement a custom password-storage system for the MVP.

## 5.2 Frontend responsibilities

The Next.js frontend must:

1. Use supported Supabase Auth flows.
2. Keep session handling aligned with the selected Next.js architecture.
3. Avoid exposing privileged credentials.
4. Avoid trusting role values received from the browser.
5. Handle session expiration.
6. Avoid storing sensitive authentication tokens in insecure browser storage.
7. Protect authenticated pages as a usability measure.

Frontend route protection is not sufficient authorization. FastAPI must enforce the actual permission checks.

## 5.3 Backend JWT validation

FastAPI must validate incoming access tokens.

Required checks:

- Cryptographic signature.
- Approved signing algorithm.
- Issuer.
- Audience.
- Expiration.
- Not-before time, when present.
- Subject identifier.
- Token structure and required claims.

Use the appropriate Supabase signing-key verification method for the configured project.

Do not:
- Accept unsigned tokens.
- Accept arbitrary signing algorithms.
- Trust a client-supplied user ID as proof of identity.
- Trust a client-supplied role or organization ID.
- Treat a decoded JWT as validated before signature verification.

After token validation, load authoritative role and organization membership information from trusted server-side records.

## 5.4 Session security

- Use reasonable access-token lifetimes.
- Support session revocation where available.
- Protect password-reset flows.
- Apply rate limits to login and recovery endpoints.
- Monitor repeated failed authentication attempts.
- Require stronger authentication for privileged users.
- Require MFA for platform administrators and assessment reviewers before pilot launch.

---

# 6. Authorization architecture

V**SURAKSHA** uses a combination of:

1. Role-based access control (RBAC).
2. Resource-level authorization.
3. Organization or tenant membership checks.
4. Contextual policy checks.
5. Separation-of-duties rules.

A role alone must never grant unrestricted access to every resource.

## 6.1 Roles

| Role | Main responsibility |
|---|---|
| Visitor | View public content |
| Registered user | Submit reports and participate |
| Contributor | Provide useful intelligence |
| Security researcher | Submit and discuss authorized security findings |
| Moderator | Review community content |
| Security analyst | Analyze threat intelligence |
| Fintech analyst | Work within an assigned organization |
| Fintech administrator | Manage organization membership and settings |
| Sponsor | Manage approved sponsorship activities |
| Platform administrator | Manage platform operations |
| Assessment reviewer | Review assessment evidence and results |
| Independent expert | Independently review certification evidence |

Users may have multiple roles. Permissions must be assigned explicitly and scoped to the relevant resources.

## 6.2 Permission matrix

| Action | Public user | Contributor | Moderator | Security analyst | Fintech member | Fintech admin | Assessment reviewer |
|---|---:|---:|---:|---:|---:|---:|---:|
| View public feed | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Submit report | No | Yes | Yes | Yes | Yes | Yes | Yes |
| Review community report | No | No | Yes | Scoped | No | No | No |
| Publish verified intelligence | No | No | Scoped | Scoped | No | No | No |
| View private company incidents | No | No | No | Only if explicitly assigned | Own tenant | Own tenant | Only if assigned |
| Manage company members | No | No | No | No | No | Own tenant | No |
| View assessment evidence | No | No | No | No | Scoped | Scoped | Assigned assessment |
| Recommend certification | No | No | No | No | No | No | Yes |
| Approve certification | No | No | No | No | No | No | Authorized independent approval process |

This is a starting matrix. Exact permission identifiers and endpoint policies must be implemented in code and database policies.

## 6.3 Permission naming

Use explicit permission identifiers such as:

```text
reports.create
reports.read.public
reports.read.own
reports.read.assigned
reports.moderate
reports.publish

threats.read.public
threats.read.internal
threats.publish

disclosure.create
disclosure.read.assigned
disclosure.triage
disclosure.communicate
disclosure.approve_publication

enterprise.incidents.create
enterprise.incidents.read
enterprise.members.manage

assurance.assessments.create
assurance.assessments.read
assurance.results.read
assurance.review
assurance.certification.recommend
assurance.certification.approve

audit.read
audit.export
```

Permission names are examples for the initial design. Final permissions must be reconciled with the API and database schemas.

## 6.4 Resource-level authorization

For every private resource, verify:

1. Is the requester authenticated?
2. Does the requester have the required permission?
3. Is the requester assigned to this resource or organization?
4. Is the resource in the expected lifecycle state?
5. Is the action permitted at this stage?
6. Does a separation-of-duties restriction apply?

Example:

A fintech analyst may view an incident belonging to their organization, but must not view another fintech's incident by changing an ID in the API request.

## 6.5 Separation of duties

The following rules are mandatory:

- A company cannot approve or suppress a public allegation about itself.
- Sponsors cannot change threat verification decisions.
- Contributors cannot approve their own submissions as verified.
- Assessment operators cannot independently approve their own certification recommendation.
- Certification approval must follow the documented independent review process.
- Platform administrators must not silently alter assessment results.
- Sensitive permission changes must be audited.

For a solo developer during early development, use explicit test accounts and simulated governance roles. Before real certification, independent review must be operational rather than merely represented by a database role.

---

# 7. Multi-tenant isolation

## 7.1 Tenant model

Each organization has a unique `organization_id`.

Organization-owned resources must be linked to the correct organization.

Examples:

- Internal incidents.
- Organization settings.
- Members and invitations.
- Private simulation runs.
- Assessment scopes.
- Confidential reports.
- Organization-specific assessment results.

## 7.2 Required access rule

A user can access a tenant-owned resource only when:

- Their identity is valid.
- They have an active membership.
- Their membership grants the requested permission.
- The resource belongs to that organization.
- No additional restriction blocks access.

## 7.3 PostgreSQL Row-Level Security

Enable RLS on tenant-owned tables.

RLS must be designed for:
- Direct tenant-owned tables.
- Child tables linked through parent resources.
- Join tables.
- Storage metadata.
- Assessment-related records.
- Private simulation results.
- Enterprise evidence metadata.

Do not assume that enabling RLS on a parent table automatically protects its child tables.

Each relevant table needs an appropriate policy or a demonstrably safe access path.

## 7.4 Example conceptual policy

The following is illustrative pseudocode, not executable production SQL:

```sql
-- Conceptual example only
USING (
  organization_id IN (
    SELECT organization_id
    FROM organization_members
    WHERE user_id = auth.uid()
      AND status = 'active'
  )
)
```

The real policy must also verify membership permissions and resource ownership. Avoid relying on a simplistic membership lookup for all sensitive operations.

## 7.5 Cross-tenant testing

Create at least two organizations:

- Organization A.
- Organization B.

Test that:
- A cannot read B's incidents.
- A cannot download B's evidence.
- A cannot view B's simulation results.
- A cannot inspect B's assessment reports.
- A cannot modify B's membership.
- A cannot guess another organization's resource ID and access it.
- A revoked member loses access.
- An administrator of A cannot access B unless separately and explicitly authorized.

Run these tests against the real configured RLS and API authorization layers.

---

# 8. Supabase security configuration

## 8.1 Supabase keys

Use the appropriate public client key only in the frontend.

Keep the Supabase service-role key exclusively in trusted backend infrastructure.

Never:
- Commit secrets to Git.
- Put service-role keys in frontend environment variables.
- Return privileged keys in API responses.
- Include secrets in logs.
- Share production credentials in screenshots or documentation.

Use environment-specific secrets and a secure secret-management approach for deployment.

## 8.2 Service-role warning

A Supabase service-role connection can bypass RLS.

Therefore, the FastAPI backend must still enforce:
- Identity.
- Role.
- Permission.
- Tenant membership.
- Resource ownership.
- Lifecycle restrictions.

RLS is defense in depth, not a replacement for backend authorization.

## 8.3 SECURITY DEFINER functions

If PostgreSQL `SECURITY DEFINER` functions are used:

- Set a safe, explicit `search_path`.
- Fully qualify referenced objects where appropriate.
- Restrict execution privileges.
- Avoid dynamic SQL unless safely parameterized.
- Validate all arguments.
- Avoid granting execution to `PUBLIC` unnecessarily.
- Review ownership and privileges.
- Test authorization behavior.

Prefer ordinary functions with invoker permissions unless elevated privileges are necessary.

---

# 9. Evidence and Supabase Storage security

Supabase Storage is the selected evidence storage platform.

## 9.1 Bucket configuration

Use private buckets for evidence and restricted files.

Suggested logical buckets:

```text
report-evidence-private
disclosure-evidence-private
enterprise-evidence-private
assessment-artifacts-private
```

Bucket names are proposed and should be finalized during implementation.

Do not store private evidence in a public bucket.

## 9.2 Upload controls

Every upload must pass:

1. Authentication.
2. Resource-level authorization.
3. Tenant membership validation, where applicable.
4. File size limit.
5. Allowed file type validation.
6. File signature/content inspection where appropriate.
7. Safe filename generation.
8. Malware scanning where operationally available.
9. Storage path validation.
10. Audit logging.

Do not trust the file extension or browser-provided MIME type alone.

## 9.3 Storage path design

Use generated identifiers rather than user-provided filenames.

Example:

```text
report-evidence/{report_id}/{evidence_uuid}
disclosure-evidence/{disclosure_id}/{evidence_uuid}
enterprise-evidence/{organization_id}/{incident_id}/{evidence_uuid}
assessment-artifacts/{assessment_id}/{artifact_uuid}
```

These paths are organizational conventions, not authorization controls.

## 9.4 Download controls

- Verify authorization on every download.
- Use short-lived signed URLs when appropriate.
- Avoid long-lived public links.
- Prevent cross-tenant downloads.
- Record sensitive evidence access.
- Revoke or expire links where supported.
- Avoid embedding private evidence URLs in public pages.

## 9.5 Upload lifecycle

Database transactions and object storage operations are not automatically one atomic transaction.

Implement a controlled lifecycle:

```text
Upload Requested
      |
      v
Authorization Checked
      |
      v
Temporary Upload
      |
      v
File Validated
      |
      v
Metadata Committed
      |
      v
Evidence Available
```

Failures must result in cleanup or reconciliation. Orphaned files and database records must be detected and handled.

## 9.6 Evidence retention

Define retention periods for:
- Ordinary community reports.
- Rejected reports.
- Private vulnerability disclosures.
- Enterprise incidents.
- Assessment artifacts.
- Legal or authority referrals.

Retention periods require legal and operational review before production use.

---

# 10. AI security

AI is a supporting intelligence component, not an authority.

## 10.1 Untrusted input

Treat all of the following as untrusted:

- User report descriptions.
- Uploaded documents.
- External webpages.
- URLs and page content.
- Community comments.
- Extracted text.
- Third-party threat feeds.
- Model-generated summaries.

## 10.2 Prompt injection

Malicious content may contain instructions intended to manipulate an AI model.

Controls:
- Separate system instructions from untrusted content.
- Mark retrieved content as data, not instructions.
- Avoid giving models unnecessary tools or privileges.
- Do not allow arbitrary model-generated SQL.
- Validate structured outputs against schemas.
- Require human approval for consequential actions.
- Test with adversarial and indirect prompt-injection samples.

## 10.3 Poisoned intelligence

Attackers may submit fabricated reports or coordinated false claims.

Controls:
- Track source provenance.
- Track evidence quality.
- Detect duplicates and suspicious coordination.
- Maintain confidence separately from severity.
- Avoid using report volume as proof of truth.
- Require human verification for important public claims.
- Support corrections and appeals.

## 10.4 Hallucination and attribution

AI must not:
- Declare a person guilty.
- Declare a company responsible without evidence.
- Invent incident details.
- Present a prediction as a confirmed fact.
- Independently publish a verified threat.
- Independently approve a certification.

AI outputs must retain their source references and review status.

## 10.5 AI data privacy

- Avoid sending restricted evidence to third-party models without an approved data-processing arrangement.
- Minimize personal data before processing.
- Apply access controls to model prompts and outputs.
- Avoid storing unnecessary sensitive prompts.
- Document model providers, retention settings and processing locations.

---

# 11. Company-hosted assessment agent security

This is one of the highest-risk parts of V**SURAKSHA**.

The assessment agent runs inside a company's environment. Its permissions must be narrowly limited.

## 11.1 Selected communication architecture

**Primary: Option A — authenticated outbound connection.**

- Agent initiates the connection.
- Mutual TLS (mTLS) authenticates the agent and server.
- Assessment packages are digitally signed.
- Results are authenticated and integrity-protected.
- Only explicitly approved outputs are returned.

**Fallback: Option B — offline signed packages.**

Use this where an organization cannot permit outbound connectivity.

## 11.2 Agent security requirements

1. Unique identity for every agent installation.
2. Mutual TLS authentication for the primary connection.
3. Certificate expiry and revocation.
4. Signed assessment packages.
5. Package signature verification before execution.
6. Approved and versioned scenario formats.
7. No arbitrary remote code execution.
8. Least-privilege execution account.
9. Restricted filesystem access.
10. Restricted outbound destinations.
11. CPU, memory and execution-time limits.
12. No uncontrolled access to production databases.
13. No collection of customer credentials.
14. Explicit output allowlist.
15. Integrity-protected result records.
16. Tamper-evident local audit records.
17. Secure updates and rollback protection.
18. Agent deactivation and credential revocation.

## 11.3 Assessment package validation

Before execution, the agent must validate:

- Package signature.
- Approved signer.
- Package version.
- Scenario identifier.
- Scenario type.
- Scenario expiry.
- Scope authorization.
- Package digest.
- Execution policy.
- Required agent compatibility.

Reject unsigned, expired, malformed or unauthorized packages.

## 11.4 Replay protection

Each assessment run should include:
- Unique run identifier.
- Server-issued nonce or challenge.
- Package digest.
- Agent identity.
- Assessment identifier.
- Sequence or execution identifier.
- Creation and expiry times.
- Result integrity protection.

Reject duplicate or stale result submissions unless an explicit, audited recovery procedure permits them.

## 11.5 Result minimization

The agent should return only approved outputs, for example:

```json
{
  "assessment_run_id": "example-run-id",
  "agent_id": "example-agent-id",
  "scenario_id": "example-scenario-id",
  "package_digest": "example-digest",
  "detection_result": "detected",
  "risk_category": "high",
  "response_time_ms": 420,
  "reason_codes": ["SUSPICIOUS_PAYMENT_PATTERN"],
  "result_integrity": "signed-record"
}
```

This is an illustrative payload, not a finalized protocol.

Do not return:
- Source code.
- Production database contents.
- Customer records.
- Credentials.
- Unnecessary internal logs.
- Unapproved configuration secrets.

## 11.6 Important limitation

mTLS proves the identity of the communicating endpoint under the configured trust model. It does not prove that the agent executed a scenario honestly or that a returned result is correct.

Result integrity, agent integrity, execution isolation, replay resistance and independent test validation must all be evaluated.

---

# 12. API security

FastAPI endpoints must implement security controls consistently.

## 12.1 Input validation

- Validate request bodies using Pydantic.
- Validate query parameters and path identifiers.
- Enforce maximum lengths.
- Reject unexpected fields where appropriate.
- Validate enumerated states.
- Validate uploaded content independently.
- Use parameterized database queries.

## 12.2 Common API risks

| Risk | Required mitigation |
|---|---|
| Broken access control | Permission and resource ownership checks |
| Broken authentication | Strict JWT verification and session controls |
| Injection | Parameterized queries and safe parsing |
| Excessive data exposure | Explicit response schemas |
| Rate abuse | Endpoint-specific rate limits |
| Resource exhaustion | Request and file-size limits |
| SSRF | Restrict URL fetching, destinations and redirects |
| Insecure file handling | Validation, private storage and scanning |
| Misconfiguration | Secure deployment defaults |
| Sensitive logging | Redaction and access restrictions |

## 12.3 Rate limiting

Use stricter limits for:
- Login and password recovery.
- Report creation.
- File uploads.
- AI analysis requests.
- Comments and public submissions.
- Quiz submissions.
- Assessment-agent endpoints.
- Invitation and membership operations.

Rate limits should consider user identity, IP address and organization where appropriate.

## 12.4 CORS and browser security

- Allow only approved frontend origins.
- Avoid wildcard origins with credentialed requests.
- Configure secure cookie attributes when using cookies.
- Apply appropriate Content Security Policy.
- Protect against cross-site scripting.
- Use CSRF protection where the selected session architecture requires it.
- Avoid exposing internal stack traces.

## 12.5 Error handling

Return predictable error responses.

Do not expose:
- SQL queries.
- Database credentials.
- Stack traces.
- Internal file paths.
- Secret values.
- Other users' records.

---

# 13. Audit and accountability

Record important security-sensitive events.

Examples:
- Login and authentication failures.
- Role changes.
- Permission changes.
- Organization membership changes.
- Report moderation decisions.
- Evidence upload, access and deletion.
- Vulnerability disclosure access.
- Assessment package issuance.
- Agent registration and revocation.
- Assessment result submission.
- Score generation.
- Certification review and decision.
- Publication consent and withdrawal.
- Administrative actions.

## 13.1 Audit event fields

Proposed fields:

```text
event_id
actor_user_id
actor_type
organization_id
action
resource_type
resource_id
occurred_at
request_id
source_ip_or_network_context
outcome
reason_code
metadata_redacted
```

Do not place passwords, access tokens, private keys or unnecessary sensitive evidence in audit metadata.

## 13.2 Audit integrity

- Restrict audit writes to trusted backend services.
- Prevent ordinary users from modifying audit records.
- Restrict deletion.
- Record administrative access.
- Use append-oriented records.
- Consider external log export or immutable retention for critical production events.

Database permissions alone do not guarantee absolute immutability against a privileged infrastructure compromise.

---

# 14. Vulnerability disclosure security

Private vulnerability reports require special handling.

Workflow:

1. Researcher submits a private disclosure.
2. System validates and stores the submission.
3. Access is restricted to assigned reviewers.
4. Security analyst triages the issue.
5. Authorized communication with the affected organization occurs.
6. Remediation progress is tracked.
7. Retesting is performed when authorized.
8. Publication requires a controlled approval process.

Rules:
- Do not automatically publish unpatched vulnerability details.
- Do not expose exploit instructions or private evidence to the public feed.
- Do not grant a company unrestricted access to unrelated submissions.
- Do not reveal researcher identity unnecessarily.
- Record disclosure access and communications.
- Support responsible corrections and coordinated disclosure.

---

# 15. Sponsor and organizational conflict controls

Sponsors must not influence:
- Threat verification.
- Moderator decisions.
- Security researcher reputation.
- Assessment methodology.
- Score calculations.
- Certification approval.

An organization under assessment must not control the independent approval process.

Publication of assessment scores requires explicit organizational consent.

Non-participation must be represented as **Not assessed**, not a score of zero.

A certification badge may be issued only after the published criteria and independent approval requirements are satisfied.

---

# 16. Incident response

V**SURAKSHA** must establish an incident response procedure before the controlled pilot.

## 16.1 Incident categories

- Unauthorized account access.
- Cross-tenant data exposure.
- Evidence leakage.
- Credential or secret compromise.
- Malicious file upload.
- AI-driven misinformation or manipulation.
- Assessment-agent compromise.
- Unauthorized assessment result changes.
- Audit-log tampering.
- Service disruption.

## 16.2 Response lifecycle

```text
Detection
   |
   v
Triage and Severity Assessment
   |
   v
Containment
   |
   v
Investigation and Evidence Preservation
   |
   v
Eradication
   |
   v
Recovery
   |
   v
Affected-Party Communication
   |
   v
Post-Incident Review
```

## 16.3 Response requirements

- Maintain a security contact.
- Maintain an incident record.
- Preserve relevant logs and evidence.
- Revoke compromised credentials.
- Disable compromised agents.
- Restrict affected accounts or resources.
- Assess affected users and organizations.
- Follow applicable legal and regulatory notification obligations.
- Document lessons learned.

Define severity levels, response owners and notification timelines before onboarding pilot organizations.

---

# 17. Security testing plan

Security must be tested at multiple layers.

## 17.1 Authentication tests

- Invalid JWT signature.
- Expired token.
- Wrong issuer.
- Wrong audience.
- Missing subject.
- Revoked session.
- Unauthorized privileged operation.

## 17.2 Authorization tests

- User reads another user's private report.
- Contributor approves their own report.
- Moderator attempts an unrelated certification action.
- Fintech member accesses another tenant.
- Revoked member accesses a previous resource.
- Sponsor attempts to modify verification outcomes.
- Organization attempts to approve its own certification.

## 17.3 Storage tests

- Unauthorized evidence download.
- Guessed storage path.
- Expired signed URL.
- Invalid MIME type.
- Oversized file.
- Malformed file.
- Cross-tenant storage access.
- Orphaned upload cleanup.

## 17.4 AI security tests

- Prompt injection in report text.
- Prompt injection in uploaded documents.
- Fabricated threat indicators.
- Coordinated duplicate reports.
- False attribution to a real organization.
- Malformed model output.
- Hallucinated source references.
- Unauthorized data in prompts or responses.

## 17.5 Assessment-agent tests

- Invalid package signature.
- Expired package.
- Unauthorized scenario.
- Replayed result.
- Revoked agent certificate.
- Altered result payload.
- Unexpected network destination.
- Filesystem access outside approved scope.
- Excessive resource consumption.
- Agent update rollback attempt.

## 17.6 Tools

Suggested tools:

- Pytest for backend tests.
- Playwright for end-to-end authorization tests.
- OWASP ZAP for web application testing.
- Bandit for Python security checks.
- Dependency vulnerability scanners.
- Secret scanning in GitHub.
- PostgreSQL RLS test fixtures.
- Static analysis and dependency auditing.

Tool execution is not a substitute for security review.

---

# 18. Security release gates

The controlled pilot must not begin until the following minimum requirements are met.

| Gate | Required evidence |
|---|---|
| Authentication | JWT validation tests pass |
| Authorization | Permission and resource ownership tests pass |
| Tenant isolation | Cross-tenant tests pass |
| Storage | Private evidence access tests pass |
| Secrets | No committed production secrets |
| API | Input validation and rate limits implemented |
| AI | Human review and prompt-injection safeguards implemented |
| Audit | Sensitive actions recorded and access restricted |
| Assessment agent | Package validation, agent identity and output restrictions tested |
| Privacy | Data classification and retention rules approved |
| Recovery | Backup and restoration procedure tested |
| Governance | Certification approval and conflict controls documented |

A pilot should begin with limited users, limited data and explicitly authorized organizations.

---

# 19. Security responsibilities

| Component | Primary responsibility |
|---|---|
| Next.js frontend | Safe session handling and secure UI behavior |
| FastAPI backend | Authentication validation, authorization and business rules |
| Supabase Auth | Identity and session issuance |
| PostgreSQL | Data integrity, constraints and RLS |
| Supabase Storage | Private evidence object storage and access policies |
| AI services | Controlled processing of untrusted data |
| Background workers | Authorized asynchronous execution |
| Assessment agent | Restricted local scenario execution |
| Assessment governance | Independent review and certification decisions |
| Platform operator | Deployment, secrets, monitoring and incident response |

As a solo developer, you may initially operate multiple roles, but the system must still encode the required separation-of-duties rules. Independent certification cannot be honestly represented as independent if the same person controls every step without external review.

---

# 20. Implementation sequence

## Phase 1 — Identity and authorization foundation

- Integrate Supabase Auth.
- Implement FastAPI JWT verification.
- Create role and permission records.
- Implement backend authorization dependencies.
- Define organization membership rules.
- Create authorization test fixtures.

## Phase 2 — Database and tenant security

- Enable RLS.
- Write explicit policies for tenant-owned tables.
- Test parent-child resource access.
- Test cross-tenant denial.
- Review service-role usage.
- Review privileged database functions.

## Phase 3 — Evidence protection

- Create private Supabase Storage buckets.
- Implement upload validation.
- Implement authorized download.
- Add evidence access auditing.
- Implement upload reconciliation.

## Phase 4 — AI and public network security

- Validate and sanitize untrusted input.
- Implement prompt-injection defenses.
- Add source provenance.
- Add human-review gates.
- Implement correction and appeal workflows.

## Phase 5 — Enterprise and assessment security

- Implement tenant-scoped enterprise APIs.
- Define agent identity and certificate lifecycle.
- Define signed package format.
- Implement replay protection.
- Enforce approved output schemas.
- Test restricted agent execution.

## Phase 6 — Security readiness

- Run automated tests.
- Perform manual authorization review.
- Perform dependency and secret scanning.
- Conduct penetration testing before broader release.
- Resolve critical and high-severity findings.
- Approve controlled-pilot security gates.

---

# 21. Open decisions before production

These decisions remain open and must be resolved with evidence:

1. Exact JWT signing-key configuration and rotation process.
2. MFA policy for each privileged role.
3. Final permission catalogue.
4. Exact RLS policies for every table.
5. Supabase Storage bucket policies.
6. Evidence retention periods.
7. Malware-scanning service and quarantine process.
8. Encryption and key-management requirements for restricted data.
9. Assessment-agent certificate authority and key storage.
10. Signed package and result format.
11. Agent update and revocation mechanism.
12. Certification approval quorum and conflict policy.
13. Security incident notification timelines.
14. Backup and recovery objectives.
15. Independent security review scope for the pilot.

Do not silently treat these as completed decisions.

---

# 22. Acceptance criteria

This specification is ready to move into implementation only when:

- [ ] Every role has defined permissions.
- [ ] Backend authorization is enforced independently of the frontend.
- [ ] JWT verification is implemented and tested.
- [ ] Tenant ownership is enforced across all relevant resources.
- [ ] RLS policies exist and are tested.
- [ ] Service-role usage is restricted and reviewed.
- [ ] Private Storage access is tested.
- [ ] Sensitive evidence access is audited.
- [ ] AI outputs cannot independently publish verified claims or certify organizations.
- [ ] Company-hosted agent security requirements are documented as an implementable protocol.
- [ ] Certification conflicts and approval rules are enforceable.
- [ ] Incident response procedures are approved.
- [ ] Critical and high-severity security findings are resolved before the pilot.

---

# 23. What You Must Do

You are the initial developer and system owner. Complete the following tasks in order.

## Task 1 — Save the document

Save this complete document as:

`docs/05-security-and-authorization.md`

## Task 2 — Establish the security baseline

Create a checklist covering:
- Authentication.
- Authorization.
- Tenant isolation.
- Evidence storage.
- AI security.
- Assessment agent security.
- Audit.
- Incident response.

## Task 3 — Prepare the development environment

Confirm that you have:
- Git.
- VS Code.
- Node.js LTS.
- Python.
- Podman Desktop.
- WSL 2.
- A Supabase development project.

Do not put real production secrets in the repository.

## Task 4 — Create the security test plan

Create a separate file:

`tests/security/SECURITY-TEST-PLAN.md`

Start with authentication, authorization, cross-tenant access and evidence-download tests.

## Task 5 — Define implementation evidence

For every control, record one of these states:

- Not started.
- Designed.
- Implemented.
- Automated test passed.
- Manually reviewed.
- Independently security-reviewed.

Never mark a control as tested simply because its design is documented.

## Task 6 — Prepare for the next document

Keep these files together:

```text
V-SURAKSHA/
└── docs/
    ├── 01-product-vision.md
    ├── 02-system-requirements.md
    ├── 03-api-contract.md
    ├── 04-database-design-v2.md
    └── 05-security-and-authorization.md
```

The earlier filenames are organizational suggestions. Confirm the actual files exist before treating the folder as complete.

---

# 24. Final status

**Document 05 status: Proposed security and authorization baseline.**

This document defines the required security direction for V**SURAKSHA**. It does not prove that the platform is secure.

No production RLS policies, backend authorization implementation, Storage policies, agent protocol, penetration tests or independent security assessments are claimed to have been completed.

**Next document: Document 06 — Workflow and State-Machine Specification.**