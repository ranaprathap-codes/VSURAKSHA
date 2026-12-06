# V**SURAKSHA** — Document 18
## Assessment Agent Technical Specification

**Document ID:** VS-DOC-18  
**Version:** 1.0  
**Status:** Draft security and engineering specification  
**Prepared:** 7 December 2026  
**Depends on:** Product Vision, Security & Authorization Specification, System Architecture, Database Design V2.0, Document 07 — Functional Requirements, Document 08 — Technical Stack, Document 14 — API Implementation, Document 15 — AI/ML Intelligence Architecture, Document 17 — Simulation Engine Architecture  
**Selected transport:** Authenticated outbound connection using mutual TLS (mTLS)  
**Fallback:** Offline signed assessment packages  
**Next document:** Document 19 — Testing, QA and Security Validation Plan

---

## 1. Purpose

This document specifies the V**SURAKSHA** company-hosted assessment agent: a narrowly scoped software component deployed inside an organization's controlled environment to run authorized defensive assessments and return approved results.

The agent is intended to evaluate an explicitly designated detection component against synthetic, versioned scenarios. It must not become a remote administration tool, a general-purpose endpoint agent, a production data collector or an uncontrolled network scanner.

The company retains control of its environment. The agent must run with least privilege, enforce an approved assessment scope, and return only the minimum outputs agreed for the assessment.

**Core principle:** V**SURAKSHA** sends approved assessment work to the company's agent; it does not receive a general-purpose remote shell or unrestricted access to company systems.

This is a design specification. It does not mean an agent has been built, independently reviewed, deployed or proven secure.

## 2. Confirmed product decisions

| Decision | Selected direction |
|---|---|
| Execution location | Inside the organization's controlled environment |
| Primary transport | Authenticated outbound connection |
| Transport authentication | Mutual TLS |
| Scenario integrity | Digitally signed, versioned packages |
| Result integrity | Authenticated and integrity-protected result envelopes |
| Data | Synthetic data by default |
| Source code | Remains in the company's environment |
| Production data | Not required for the standard assessment |
| Returned information | Explicitly approved minimal outputs |
| Fallback | Offline signed packages |
| Certification | Human assessment team and independent expert oversight |
| Score visibility | Private by default; public only with explicit organization consent |

These decisions establish a design direction, not a complete protocol or security proof.

## 3. Goals and non-goals

### 3.1 Goals

- Authenticate each enrolled agent with a unique identity.
- Authenticate the V**SURAKSHA** service to the agent.
- Deliver only signed and approved assessment packages.
- Enforce local scope and policy before execution.
- Run synthetic scenarios against a specifically authorized detection component.
- Prevent arbitrary command execution and uncontrolled network access.
- Return a minimal, schema-validated, integrity-protected result.
- Support revocation, expiry, audit and safe update.
- Support offline signed-package execution where outbound connectivity is not permitted.
- Make the agent's behavior observable to the customer administrator.

### 3.2 Non-goals

The initial agent must not:
- Provide a remote shell.
- Execute arbitrary scripts, binaries or commands supplied by the service.
- Collect source code or upload it.
- Dump production databases.
- Collect customer credentials, OTPs, payment secrets or personal records.
- Scan arbitrary internal or public network ranges.
- Install persistence mechanisms.
- Disable endpoint security.
- Change production security settings without explicit, separately authorized controls.
- Act as a general-purpose monitoring or endpoint detection agent.
- Independently certify an organization.
- Guarantee that the company has no security weaknesses.

## 4. Trust boundaries

```text
        V**SURAKSHA** CONTROLLED SERVICE
  +-----------------------------------------+
  | Assessment API / Package Signer         |
  | Agent Registry / Revocation             |
  | Assessment Orchestrator / Audit         |
  +-------------------+---------------------+
                      |
             Outbound mTLS connection
                      |
  +-------------------v---------------------+
  | COMPANY-CONTROLLED ENVIRONMENT           |
  |                                         |
  |  +-------------------------------+      |
  |  | V**SURAKSHA** Assessment Agent |      |
  |  | - identity and policy         |      |
  |  | - package verifier            |      |
  |  | - local execution controller  |      |
  |  | - result minimizer            |      |
  |  | - audit and update manager    |      |
  |  +---------------+---------------+      |
  |                  |                      |
  |       Explicitly approved local API     |
  |                  |                      |
  |  +---------------v---------------+      |
  |  | Company-owned detection target |      |
  |  +-------------------------------+      |
  +-----------------------------------------+
```

Trust boundaries:
1. V**SURAKSHA** control plane.
2. Network and transport.
3. Customer-managed agent host.
4. Agent process and local policy.
5. Authorized detection component.
6. Result validation and assessment service.
7. Human reviewer and certification decision.

A secure transport does not make the local host trustworthy. A compromised customer host may falsify results; the protocol must state what can and cannot be independently verified.

## 5. Agent deployment model

### 5.1 Customer-controlled installation

The organization:
- Reviews the agent's permissions and software bill of materials.
- Selects a supported host and deployment method.
- Approves the assessment scope.
- Installs and enrolls the agent.
- Controls start, stop, update and uninstall.
- Can revoke or disable the agent.
- Can inspect local logs and resource use.

Deployment should support a signed installer or signed container image. The first pilot should use a small number of supported operating-system configurations rather than claiming universal compatibility.

### 5.2 Deployment options

Possible deployment forms:
- Signed native service.
- Company-managed container.
- Company-managed virtual machine.

Choose one supported pilot target first. Container deployment is not automatically a security boundary; host mounts, capabilities, namespaces, network policy and runtime configuration must be reviewed.

### 5.3 Installation requirements

- Verify installer/image signature before installation.
- Verify version and digest.
- Create a dedicated low-privilege OS identity.
- Store private credentials in an OS-protected secret store or approved hardware-backed store.
- Restrict filesystem access.
- Restrict network destinations.
- Do not run as administrator/root unless a narrowly documented operation requires it.
- Provide a clear uninstall and credential-revocation path.
- Record installation and enrollment events.

## 6. Least-privilege execution model

The agent must have the minimum permissions required to:
- Read its own configuration.
- Read approved scenario packages.
- Communicate with the approved V**SURAKSHA** endpoint.
- Invoke the explicitly configured detection adapter.
- Write its own bounded logs and temporary files.
- Protect its own identity material.

The agent must not have general access to:
- Company source repositories.
- Employee home directories.
- Browser profiles.
- Password stores.
- Production databases.
- Unrelated cloud credentials.
- Unscoped internal networks.
- Other tenants or organizations.

### 6.1 Detection adapter

The preferred integration is a narrow adapter to a company-owned detection API or test interface.

Adapter contract should specify:
- Allowed operation names.
- Input schema.
- Output schema.
- Authentication method.
- Timeout and resource limits.
- Error codes.
- Version compatibility.
- Data classification.
- No arbitrary command parameters.

Avoid generic command execution such as passing a string to a shell. Use fixed operation identifiers and strongly validated structured inputs.

### 6.2 Local policy

Before every run, the agent verifies:
- Agent is enrolled and active.
- Assessment is authorized and not expired.
- Scenario package is valid and approved.
- Package digest and signature are valid.
- Scenario version is supported.
- Run ID and nonce are valid.
- Local organization policy permits execution.
- Target adapter is explicitly configured.
- Runtime and resource limits are acceptable.

Any failed check blocks execution and records a safe reason code.

## 7. Agent identity and mTLS

### 7.1 Unique identity

Each agent receives an individual identity bound to:
- Agent UUID.
- Organization/tenant UUID.
- Enrollment record.
- Certificate identity.
- Allowed environment.
- Supported capabilities.
- Status and expiry.

Never share one certificate across all customer agents.

### 7.2 Mutual TLS

mTLS should provide:
- Server authentication to the agent.
- Agent certificate authentication to the service.
- Encrypted transport.
- Certificate validity and trust-chain checking.
- Certificate rotation and revocation procedures.

The agent must validate the service certificate and expected service identity. The server must validate the agent certificate and map it to an active enrolled agent and tenant.

Do not disable certificate verification or use “accept any certificate” modes in development code that can leak into production.

### 7.3 Certificate lifecycle

Lifecycle:
1. Organization administrator initiates enrollment.
2. A one-time enrollment challenge is issued.
3. Agent generates or securely receives its private key using an approved process.
4. Service validates enrollment authorization.
5. Certificate is issued or registered.
6. Agent proves possession during mTLS connection.
7. Certificate is rotated before expiry.
8. Lost, compromised or decommissioned agents are revoked.
9. Revocation is enforced by the service and, where applicable, by the agent's local trust policy.

Prefer non-exportable private keys when supported. If keys must be stored as files, restrict access and encrypt at rest using OS-protected mechanisms.

### 7.4 Enrollment secret

Enrollment tokens must:
- Be single-use.
- Be short-lived.
- Be scoped to one organization and agent enrollment.
- Be stored hashed server-side where feasible.
- Be redacted from logs.
- Be invalidated after successful enrollment or expiry.

Do not embed long-lived shared secrets in installer packages.

## 8. Outbound connection protocol

### 8.1 Connection direction

The agent initiates outbound connections to a fixed, approved service endpoint. The service does not open inbound connections to the customer's network.

Outbound-only connectivity reduces inbound exposure but does not eliminate risk. The agent still needs strict local permissions, destination allowlisting, package validation, replay protection and safe execution.

### 8.2 Connection policy

- HTTPS/WSS over TLS with mTLS.
- Fixed service hostnames and ports.
- Certificate validation.
- No arbitrary proxy or destination supplied by a scenario.
- Explicit proxy support only when configured by the customer.
- DNS and redirect behavior constrained to approved endpoints.
- Connection timeout and retry backoff.
- Rate limits and bounded message sizes.

The exact protocol, TLS versions, cipher suites and endpoint names must be selected and security-reviewed before implementation.

### 8.3 Polling versus streaming

For the initial pilot, prefer a simple authenticated outbound control channel with bounded polling or a long-lived mutually authenticated stream if operationally justified.

The protocol should support:
- Agent heartbeat.
- Capability/version report.
- Pending assessment notification.
- Package metadata retrieval.
- Result upload.
- Revocation/update notice.

Do not allow the server to issue arbitrary actions. It may request an approved operation by immutable identifier; the agent validates it against local policy.

## 9. Signed assessment packages

### 9.1 Package contents

A package should contain:
- Package UUID.
- Assessment UUID.
- Run UUID.
- Organization/agent binding or permitted enrollment scope.
- Scenario ID and version.
- Schema version.
- Creation and expiry times.
- Unique nonce/challenge.
- Approved detection adapter operation.
- Synthetic test fixtures or references.
- Expected ground-truth labels where needed for scoring.
- Resource/time limits.
- Result schema version.
- Package digest.
- Signature metadata.

Do not include executable scripts or arbitrary binaries in the initial package format.

### 9.2 Signature verification

Before execution:
1. Parse package using a strict schema.
2. Reject unknown or disallowed fields where appropriate.
3. Verify signature against a trusted, pinned signing key.
4. Verify digest.
5. Check key status and package expiry.
6. Check assessment/run/agent binding.
7. Check nonce uniqueness and replay state.
8. Check scenario version and allowlist.
9. Check local policy.
10. Record package acceptance or rejection.

Use a well-reviewed standard signature implementation and managed signing keys. Do not invent cryptographic algorithms or write custom cryptography.

### 9.3 Key management

- Keep package signing private keys outside application source code.
- Use a managed KMS/HSM or equivalent protected signing service where feasible.
- Separate production and test signing keys.
- Restrict signing permission to the package release service.
- Rotate keys under a documented plan.
- Support key revocation and trusted-key updates.
- Preserve key ID and signature metadata for audit.

A valid signature proves that a trusted key signed the package; it does not prove that the package is safe unless the signer, schema and release process are trustworthy.

## 10. Execution lifecycle

Suggested run states:
- `received`
- `validating`
- `rejected`
- `accepted`
- `queued`
- `running`
- `collecting_results`
- `completed`
- `failed`
- `cancelled`
- `expired`

Workflow:
1. Receive package metadata.
2. Retrieve package over authenticated channel.
3. Verify signature, digest, nonce, scope and expiry.
4. Validate local policy and adapter capability.
5. Record accepted run.
6. Execute approved synthetic test cases within limits.
7. Capture only permitted outputs.
8. Normalize results to the result schema.
9. Remove prohibited fields and sensitive payloads.
10. Create signed/integrity-protected result envelope.
11. Upload result.
12. Receive server acknowledgment.
13. Mark local run delivery state.
14. Retain or delete local artifacts according to policy.

Execution must be resumable or safely restartable. A retry must not silently create a second assessment run or double-count results.

## 11. Result envelope and integrity

### 11.1 Result fields

A result envelope may include:
- Schema version.
- Agent ID.
- Organization ID.
- Assessment ID.
- Run ID.
- Package ID and digest.
- Nonce/challenge.
- Agent version.
- Detection adapter identity/version.
- Start/end time.
- Sequence number.
- Synthetic test case IDs.
- Detection outcomes.
- Approved reason codes.
- Latency measurements.
- Error/inconclusive states.
- Result digest.
- Signature or authenticated integrity metadata.

Only fields approved in the assessment scope may leave the company environment.

### 11.2 Result integrity

Use a standard digital signature or authenticated message protection appropriate to the threat model. Bind the result to:
- Agent identity.
- Assessment/run ID.
- Package digest.
- Unique nonce.
- Result sequence.
- Timestamp/validity window.

The server must reject:
- Unknown agent.
- Revoked certificate.
- Wrong tenant or assessment.
- Reused nonce.
- Duplicate or unexpected sequence.
- Package digest mismatch.
- Expired result.
- Invalid signature/MAC.
- Unsupported schema.
- Disallowed result fields.

mTLS protects the connection; it does not by itself provide durable proof of which package produced a stored result. Bind result records to package identity and preserve integrity metadata.

### 11.3 Limits of trust

A compromised host or detection adapter may fabricate results. The service should label the assurance level honestly:
- Agent authenticated.
- Package verified.
- Result integrity verified.
- Execution environment customer-managed.
- Independent observation available or unavailable.

Do not claim tamper-proof execution merely because the result is signed by an agent key stored on the same host.

## 12. Data minimization and privacy

### 12.1 Default data policy

- Synthetic test fixtures only.
- No source code upload.
- No production database export.
- No customer records.
- No credentials, tokens, secrets or OTPs.
- No unrestricted filesystem collection.
- No raw packet capture in the standard assessment.
- No automatic upload of local logs beyond approved diagnostic fields.

### 12.2 Result minimization

Return only:
- Test case identifier.
- Detection outcome.
- Approved classification/reason code.
- Defined latency measurement.
- Error/inconclusive state.
- Required agent/protocol metadata.

If a richer result is required, document why, obtain explicit organization approval and add field-level controls.

### 12.3 Redaction and local review

Where feasible:
- Validate outputs against a strict allowlist schema.
- Reject unexpected fields.
- Apply local redaction before upload.
- Provide an administrator-visible preview of fields being transmitted.
- Record the approved result schema and data-sharing consent.

The agent must not rely solely on a prompt or natural-language instruction to decide what is safe to upload.

## 13. Resource and execution controls

Enforce:
- Maximum package size.
- Maximum test-case count.
- Maximum run duration.
- CPU and memory limits.
- Maximum temporary storage.
- Maximum output size.
- Maximum network destinations.
- Adapter timeout.
- Bounded retries.
- Cancellation and watchdog behavior.

The agent must stop safely when limits are exceeded. It must not silently continue with partial results labelled as complete.

## 14. Updates and software supply chain

### 14.1 Update requirements

- Signed update metadata and artifacts.
- Version and digest verification.
- Trusted release keys.
- Rollback protection with a documented recovery path.
- Staged rollout.
- Compatibility checks.
- Update audit records.
- Customer-controlled maintenance windows where practical.
- Emergency revocation process.

### 14.2 Software supply chain

Maintain:
- Software bill of materials (SBOM).
- Dependency inventory.
- Dependency vulnerability scanning.
- Reproducible or controlled build process where feasible.
- Build provenance.
- Code signing.
- Release approval.
- Security advisory process.

Never let an assessment package update the agent executable. Agent software updates and scenario packages are separate trust domains.

## 15. Audit and local transparency

The agent should maintain bounded, tamper-evident local logs for:
- Installation/enrollment.
- Certificate status changes.
- Connection attempts.
- Package receipt and verification.
- Scope/policy decisions.
- Run start/stop.
- Adapter invocation metadata.
- Result minimization.
- Result upload/acknowledgment.
- Update activity.
- Revocation and uninstall.

Logs must not contain private keys, enrollment tokens, credentials, raw sensitive evidence or unrestricted company data.

Provide a local status view or documented command for:
- Agent version.
- Enrollment status.
- Certificate expiry.
- Last successful connection.
- Current policy.
- Last run and outcome.
- Pending update.
- Revocation state.

## 16. Offline signed-package fallback

### 16.1 Use cases

Offline mode is for organizations that prohibit outbound connectivity or require manual approval of every transfer.

### 16.2 Workflow

1. V**SURAKSHA** generates a package bound to an organization and assessment.
2. Package is signed and includes expiry and nonce.
3. Customer administrator downloads it through an approved channel.
4. Package is transferred into the controlled environment.
5. Agent verifies signature, binding, expiry and local policy.
6. Agent executes the approved synthetic scenario.
7. Agent produces a signed result bundle.
8. Customer administrator transfers the bundle back through an approved channel.
9. V**SURAKSHA** validates identity, signature, nonce, package digest and sequence.
10. Assessment service records the result and any limitations.

### 16.3 Offline limitations

- Revocation status may be stale.
- Time validity depends on trustworthy local time or an approved timestamp mechanism.
- A package can be copied; one-time nonce tracking and local replay records are required.
- Result delivery may be delayed.
- The service cannot provide real-time progress.
- Offline operation must not be described as having the same revocation responsiveness as online operation.

## 17. Revocation and incident response

Revoke or suspend an agent when:
- Organization requests deactivation.
- Certificate is suspected compromised.
- Agent host is compromised.
- Agent software has a critical vulnerability.
- Agent violates policy.
- Organization membership/authorization ends.
- Assessment scope expires.
- Unexpected data transfer is detected.

Revocation procedure:
1. Mark agent revoked/suspended server-side.
2. Reject future mTLS sessions and result submissions.
3. Publish revocation status to online agents where possible.
4. Notify authorized organization contacts.
5. Revoke certificates/keys according to PKI policy.
6. Stop active runs where safe and required.
7. Preserve relevant audit evidence.
8. Provide re-enrollment or secure uninstall guidance.

An offline agent may not learn of revocation immediately. Offline packages must therefore have short, policy-defined validity and must be checked again on result ingestion.

## 18. Threat model

| Threat | Mitigation |
|---|---|
| Agent impersonation | Unique mTLS identity and certificate lifecycle |
| Server impersonation | Strict server certificate and identity validation |
| Package tampering | Digital signature and digest verification |
| Replay of package | Unique nonce, expiry and run binding |
| Forged result | Result signature/integrity binding and server validation |
| Compromised agent host | Least privilege, local transparency, cautious assurance claims |
| Malicious package content | Declarative schema, allowlist, no arbitrary code |
| Data exfiltration | Result allowlist, egress restriction, local preview |
| Privilege escalation | Dedicated low-privilege identity and narrow adapter |
| Update compromise | Signed updates, separate keys, staged release |
| Tenant confusion | Agent-to-tenant binding and server-side authorization |
| Offline stale revocation | Short validity, nonce tracking, explicit offline limitations |
| Resource exhaustion | Package/run/output limits and watchdog |
| Insider misuse | Separation of duties, audit, organization authorization |

## 19. API and protocol surface

Illustrative service operations:
- Agent enrollment initiation and completion.
- Agent heartbeat.
- Agent capability/version registration.
- Pending run notification.
- Package metadata retrieval.
- Signed package retrieval.
- Result submission.
- Result acknowledgment.
- Certificate renewal.
- Revocation/status retrieval.
- Signed update metadata retrieval.

The exact endpoint paths, mTLS identity mapping and request/response schemas must be reconciled with Document 14 and the OpenAPI contract. Do not implement an endpoint that accepts an agent ID from the request body as proof of identity; derive identity from the validated certificate and enrollment record.

## 20. Testing and security validation

### 20.1 Protocol tests

- Valid mTLS enrollment and connection.
- Invalid/expired/revoked certificate rejected.
- Wrong tenant certificate rejected.
- Package signature mismatch rejected.
- Expired package rejected.
- Reused nonce rejected.
- Wrong run/agent binding rejected.
- Result package digest mismatch rejected.
- Duplicate result submission idempotently handled.
- Invalid result signature rejected.

### 20.2 Agent behavior tests

- Runs without administrator/root privileges where supported.
- Cannot read unrelated directories.
- Cannot invoke unapproved adapter operations.
- Cannot connect to arbitrary destinations.
- Stops on scope expiry.
- Stops on resource limit breach.
- Does not upload unexpected fields.
- Handles service outage and retry safely.
- Handles certificate rotation.
- Handles revocation.
- Uninstalls and removes credentials according to policy.

### 20.3 Security testing

Before any external pilot:
- Threat model review by independent security engineers.
- Code review of privileged and cryptographic boundaries.
- Dependency and SBOM review.
- Static analysis.
- Dynamic analysis in an isolated test environment.
- Fuzzing of package and result parsers.
- Certificate and key lifecycle testing.
- Egress and filesystem access testing.
- Container/host hardening review if applicable.
- Penetration test of control plane and agent protocol.
- Data-flow review confirming no unintended company data transfer.

### 20.4 Release gates

Do not pilot if:
- Arbitrary command execution exists.
- Agent identity can be shared or forged.
- Package signature verification can be bypassed.
- Result validation can be bypassed.
- Cross-tenant access is possible.
- Unapproved data can be uploaded.
- Revocation does not block online access.
- Critical/high security findings remain unresolved without formally accepted mitigation.

## 21. Implementation phases

### AGENT-0 — Protocol and threat model
- Freeze agent identity model.
- Define package/result schemas.
- Define signing and certificate authority model.
- Approve local permissions and data allowlist.
- Define online and offline lifecycle.

### AGENT-1 — Local proof of concept
- Build a local agent skeleton.
- Use a mock detection adapter.
- Parse a static synthetic package.
- Enforce schema and local policy.
- Produce a local result file only.

### AGENT-2 — Identity and package trust
- Implement enrollment.
- Implement unique agent certificate identity.
- Implement mTLS.
- Implement signed package verification.
- Add nonce and expiry enforcement.

### AGENT-3 — Controlled execution
- Implement narrow detection adapter.
- Add runtime/resource limits.
- Add result minimization.
- Add local audit and status reporting.

### AGENT-4 — Result integrity and transport
- Implement result envelope.
- Add signature/integrity protection.
- Upload over authenticated channel.
- Add idempotent acknowledgment and recovery.

### AGENT-5 — Updates, revocation and offline mode
- Implement signed updates.
- Implement certificate rotation/revocation.
- Implement offline package/result bundles.
- Test stale revocation limitations.

### AGENT-6 — Independent validation and pilot
- Complete security testing.
- Review privacy/data flows.
- Run a controlled customer pilot.
- Obtain explicit authorization and document scope.
- Review findings before broader rollout.

## 22. What You Must Do

### Phase A — Freeze the trust model

1. Identify exactly which company-owned detection component is assessed first.
2. Decide the first supported operating system and deployment method.
3. Approve the agent's local permissions.
4. Define the data that may leave the company environment.
5. Define the organization administrator's controls and uninstall process.

**Expected output:** Approved agent trust-boundary diagram and permission matrix.

### Phase B — Freeze the protocol

1. Define agent enrollment and certificate identity.
2. Select the certificate authority/KMS/HSM approach.
3. Define the signed scenario package schema.
4. Define nonce, expiry and replay behavior.
5. Define result envelope and integrity mechanism.
6. Define online and offline revocation semantics.

**Expected output:** Versioned protocol specification and security review checklist.

### Phase C — Build a local-only proof of concept

1. Create an agent process that runs as a low-privilege user.
2. Load a static synthetic package.
3. Validate package schema and signature.
4. Invoke only a mock detection adapter.
5. Generate a minimized local result.
6. Confirm no network transfer or unrelated filesystem access occurs.

**Expected output:** Local demonstration with test logs; not a deployable product.

### Phase D — Add identity and controlled transport

1. Implement one-time enrollment.
2. Issue a unique agent certificate.
3. Implement mTLS in both directions.
4. Validate agent-to-tenant mapping server-side.
5. Add package retrieval and result upload.
6. Add revocation and certificate rotation tests.

**Expected output:** Authenticated agent communication with negative security tests.

### Phase E — Validate before customer pilot

1. Complete independent threat-model review.
2. Test package/result parser robustness.
3. Verify least-privilege filesystem and network boundaries.
4. Verify no unapproved fields are transmitted.
5. Test compromised/revoked agent handling.
6. Complete the security release gates.
7. Obtain explicit organization authorization for the pilot.

**Expected output:** Evidence-backed pilot readiness decision.

### Immediate first task

Write the **agent permission matrix and data-egress allowlist** before coding the agent. These two artifacts define what the agent is allowed to touch and what it is allowed to send. They are more important than the first working connection.

## 23. Open decisions

- First supported operating system and deployment mode.
- Agent certificate authority and key storage mechanism.
- Whether agent keys can be hardware-backed in the first pilot.
- Exact mTLS protocol and TLS policy.
- Signing algorithm and key-rotation schedule, selected from established standards.
- Agent heartbeat and polling/streaming interval.
- Package/result size limits.
- Offline package expiry and trusted-time strategy.
- Supported detection adapter contract.
- Customer administrator approval and local result-preview UX.
- Agent update channel and emergency rollback.
- Independent assessor access to result evidence.

## 24. Status and limitations

**Status: Draft assessment-agent technical and security specification v1.0.**

This document records the selected design direction: outbound authenticated connectivity using mTLS, signed scenario packages, integrity-protected minimal results and offline signed-package fallback. It does not mean the protocol, PKI, agent, installer, local sandbox, detection adapter, update system or offline mode has been implemented.

No cryptographic design has been independently approved, no agent code has been tested, no penetration test has been performed and no customer deployment has occurred. Exact algorithms, key custody, certificate authority, OS support, permissions and result semantics must be finalized with qualified security review before implementation or pilot.

---

**Next:** Document 19 — Testing, QA and Security Validation Plan, covering test strategy, requirements traceability, automated test layers, tenant-isolation verification, AI evaluation, simulation and agent testing, security gates, performance, accessibility and pilot acceptance.
