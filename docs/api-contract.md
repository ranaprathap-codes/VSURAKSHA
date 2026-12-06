# V**SURAKSHA** — API Contract Specification

**Document ID:** VS-API-001  
**Version:** 1.0  
**Status:** Proposed API baseline  
**Related documents:** VS-PRD-001, VS-ARCH-001  
**Backend:** Python + FastAPI  
**Frontend:** Next.js + React + JavaScript  
**API style:** REST  
**API version:** v1

---

# 1. Purpose

This document defines the communication contract between the V**SURAKSHA** frontend, backend, AI services, enterprise modules, assessment agents and external integrations.

It specifies:

- API conventions.
- Authentication.
- Authorization.
- Request and response formats.
- Endpoint responsibilities.
- Validation rules.
- Error handling.
- Pagination.
- Rate limiting.
- Tenant isolation.
- Evidence handling.
- Assessment-agent communication.
- Security requirements.

The API is the authoritative interface for business operations. The frontend must not bypass backend authorization or directly modify protected domain records.

# 2. API Architecture

Base path:

`/api/v1`

Example local development URL:

`http://localhost:8000/api/v1`

The actual production domain will be configured during deployment.

```mermaid
flowchart TD
    FE[Next.js Frontend]
    API[FastAPI REST API]
    AUTH[Supabase Auth]
    RBAC[Authorization Layer]
    DB[(PostgreSQL)]
    AI[AI Services]
    WORKER[Background Workers]
    STORAGE[Supabase Storage]
    AGENT[Company Assessment Agent]

    FE --> API
    API --> AUTH
    API --> RBAC
    RBAC --> DB
    API --> DB
    API --> AI
    API --> WORKER
    API --> STORAGE
    AGENT --> API
```

# 3. API Design Principles

1. Use REST conventions.
2. Use plural resource names.
3. Use lowercase paths.
4. Use JSON for normal request and response bodies.
5. Use ISO 8601 UTC timestamps.
6. Use UUIDs for internal resource identifiers.
7. Use cursor pagination for growing collections.
8. Validate every request on the backend.
9. Apply authorization to every protected operation.
10. Use consistent error structures.
11. Use idempotency for retryable sensitive operations.
12. Avoid exposing internal database implementation details.
13. Keep sensitive evidence out of ordinary API responses.
14. Version APIs explicitly.
15. Document every implemented endpoint in OpenAPI.

# 4. HTTP Methods

| Method | Purpose |
|---|---|
| GET | Retrieve a resource |
| POST | Create a resource or execute an action |
| PATCH | Partially update a resource |
| PUT | Replace a resource representation |
| DELETE | Delete or request deletion of a resource |

Deletion of important security records should normally use controlled archival or retention workflows rather than unrestricted physical deletion.

# 5. Authentication

## 5.1 Authentication provider

Supabase Auth is the selected identity provider.

The client authenticates through Supabase Auth and receives an access token.

The frontend sends that token in the HTTP Authorization header.

Example:

```http
Authorization: Bearer ACCESS_TOKEN
```

The placeholder must be replaced by the real token obtained through the authentication flow. Never hardcode an actual token into source code.

## 5.2 Backend validation

FastAPI must validate:

- Token signature.
- Issuer.
- Audience.
- Expiration.
- Subject.
- Expected token type and relevant claims.

The backend then loads authoritative user roles and organization memberships.

Do not trust a role, organization ID, or permission supplied by the browser.

## 5.3 Public endpoints

Some endpoints may be accessible without authentication, including:

- Published public threat feed.
- Published awareness articles.
- Public educational scenarios.
- Public certification verification.

Public access still requires input validation, abuse controls and rate limits.

# 6. Authorization Model

Authorization combines:

1. Role-based access control.
2. Resource-level authorization.
3. Organization membership checks.
4. Tenant isolation.
5. Workflow-state permissions.

Example roles:

- Visitor.
- Registered User.
- Contributor.
- Security Researcher.
- Moderator.
- Security Analyst.
- Fintech Analyst.
- Fintech Administrator.
- Platform Administrator.
- Assessment Reviewer.
- Independent Certification Expert.

## 6.1 Authorization rules

- Users can access their own permitted resources.
- Moderators can review only assigned or authorized cases.
- Organization members can access only permitted records within their tenant.
- Organization administrators can manage membership only within their organization.
- Enterprise users cannot access another tenant's private records.
- Assessment reviewers can access only assigned or otherwise authorized assessments.
- Independent experts must have explicit review permissions.
- Sponsors cannot alter verification decisions.
- Organization representatives cannot approve or suppress allegations about their organization.
- Certification decisions require appropriate reviewer authorization.

## 6.2 Denied requests

Return a consistent response:

- `401 Unauthorized` when authentication is missing or invalid.
- `403 Forbidden` when the authenticated user lacks permission.
- `404 Not Found` may be used where revealing the existence of a protected resource would leak information.

# 7. Standard Request and Response Formats

## 7.1 Standard successful response

```json
{
  "success": true,
  "data": {
    "id": "UUID",
    "status": "created"
  },
  "meta": {
    "request_id": "UUID",
    "timestamp": "2026-12-07T00:00:00Z"
  }
}
```

## 7.2 Standard error response

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid fields.",
    "details": [
      {
        "field": "description",
        "reason": "Field is required."
      }
    ]
  },
  "meta": {
    "request_id": "UUID",
    "timestamp": "2026-12-07T00:00:00Z"
  }
}
```

Do not return stack traces, database credentials, internal paths, secrets or sensitive evidence in error responses.

## 7.3 Pagination response

```json
{
  "success": true,
  "data": [],
  "meta": {
    "next_cursor": "OPAQUE_CURSOR",
    "has_more": true
  }
}
```

The cursor should be opaque to the client and tied to a stable ordering strategy.

# 8. HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 202 | Accepted for asynchronous processing |
| 204 | Successful request with no response body |
| 400 | Invalid request |
| 401 | Authentication required |
| 403 | Permission denied |
| 404 | Resource unavailable or not found |
| 409 | Conflict or invalid state transition |
| 413 | Payload too large |
| 415 | Unsupported media type |
| 422 | Request validation failed |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 503 | Service temporarily unavailable |

# 9. API Endpoint Catalogue

The following endpoints define the proposed v1 contract. Some operations will be implemented in later phases. Their inclusion does not mean they already exist.

## 9.1 Authentication and identity

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/auth/me` | Current authenticated profile | Authenticated |
| PATCH | `/auth/me` | Update permitted profile fields | Authenticated |
| GET | `/users/{user_id}` | View public user profile | Public, field-filtered |
| GET | `/users/{user_id}/contributions` | Public contribution summary | Public, field-filtered |
| GET | `/users/me/permissions` | Current user's effective permissions | Authenticated |

The application must not expose privileged identity information through public profiles.

## 9.2 Reports and Suraksha Network

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/reports` | Submit a threat report | Authenticated |
| GET | `/reports` | List permitted reports | Public or authorized |
| GET | `/reports/{report_id}` | Retrieve report details | Resource-dependent |
| PATCH | `/reports/{report_id}` | Update permitted report fields | Owner or authorized reviewer |
| POST | `/reports/{report_id}/evidence` | Initiate evidence upload | Authorized |
| GET | `/reports/{report_id}/evidence` | List permitted evidence metadata | Authorized |
| POST | `/reports/{report_id}/comments` | Add a comment | Authenticated |
| GET | `/reports/{report_id}/comments` | Retrieve permitted comments | Resource-dependent |
| POST | `/reports/{report_id}/corroborations` | Submit corroboration | Authenticated |
| POST | `/reports/{report_id}/appeals` | Request review of a decision | Eligible user |

### Report creation request

```json
{
  "title": "Suspicious payment request",
  "description": "A message requested an unexpected payment.",
  "category": "financial_fraud",
  "incident_date": "2026-12-06T10:00:00Z",
  "channel": "messaging_application",
  "evidence_references": []
}
```

### Important validation rules

- Title is required.
- Description is required.
- Category must be an approved value.
- Evidence references must belong to the authenticated user or an authorized upload session.
- Do not accept arbitrary storage paths as authorization.
- Do not expose sensitive victim details in public responses.
- User-provided accusations remain unverified until the review process is completed.

### Example report response

```json
{
  "success": true,
  "data": {
    "id": "REPORT_UUID",
    "status": "submitted",
    "title": "Suspicious payment request",
    "category": "financial_fraud",
    "created_at": "2026-12-07T00:00:00Z"
  }
}
```

## 9.3 Threats, incidents and campaigns

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/threats` | Search published threats | Public |
| GET | `/threats/{threat_id}` | Retrieve threat details | Publication-dependent |
| GET | `/incidents/{incident_id}` | Retrieve incident details | Publication-dependent |
| GET | `/campaigns` | Search permitted campaigns | Publication-dependent |
| GET | `/campaigns/{campaign_id}` | Retrieve campaign details | Publication-dependent |
| GET | `/threats/{threat_id}/reports` | List permitted related reports | Authorized/public filtered |

Threat, incident and campaign are distinct domain entities.

A threat pattern can have multiple incidents. Multiple incidents can belong to a campaign. A report is a submission and is not automatically a verified incident.

Public responses must include appropriate status and provenance information without exposing private evidence.

## 9.4 Intelligence APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/intelligence/analysis-jobs` | Request authorized analysis | Authenticated/authorized |
| GET | `/intelligence/analysis-jobs/{job_id}` | Check job status | Job owner or authorized reviewer |
| GET | `/intelligence/threats/{threat_id}/analysis` | Retrieve permitted analysis | Authorized |
| GET | `/intelligence/indicators` | Search permitted indicators | Authorized |
| GET | `/intelligence/relationships/{threat_id}` | Retrieve permitted threat relationships | Authorized |

### Analysis job request

```json
{
  "resource_type": "report",
  "resource_id": "REPORT_UUID",
  "analysis_profile": "standard_report_analysis"
}
```

The backend must verify access to the referenced resource.

### Analysis job response

```json
{
  "success": true,
  "data": {
    "job_id": "JOB_UUID",
    "status": "queued"
  }
}
```

Possible job statuses:

- queued
- running
- completed
- failed
- cancelled

AI results must identify the relevant model or analysis version where applicable.

## 9.5 Verification APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/verification/queue` | Retrieve assigned review cases | Moderator or analyst |
| GET | `/verification/cases/{case_id}` | View review case | Assigned/authorized |
| POST | `/verification/cases/{case_id}/decisions` | Record review decision | Authorized reviewer |
| POST | `/verification/cases/{case_id}/clarification-requests` | Request additional information | Authorized reviewer |
| GET | `/verification/cases/{case_id}/history` | Review history | Authorized |
| POST | `/verification/appeals/{appeal_id}/decisions` | Resolve an appeal | Authorized reviewer |
| POST | `/verification/cases/{case_id}/publication` | Approve publication | Authorized reviewer |

### Review decision request

```json
{
  "decision": "request_more_information",
  "reason_code": "INSUFFICIENT_EVIDENCE",
  "review_notes": "Additional supporting evidence is required."
}
```

Allowed decisions must be defined by the workflow state machine.

The backend must enforce:
- Reviewer permissions.
- Case assignment or authorized access.
- Valid state transitions.
- Separation of duties.
- Required decision rationale.
- Audit event creation.

AI analysis alone cannot create a verified status.

## 9.6 Vulnerability disclosure APIs

These endpoints handle private vulnerability disclosure, not ordinary public scam reports.

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/disclosures` | Submit private disclosure | Authenticated researcher |
| GET | `/disclosures/{disclosure_id}` | View permitted disclosure | Assigned/authorized |
| POST | `/disclosures/{disclosure_id}/evidence` | Upload disclosure evidence | Authorized |
| POST | `/disclosures/{disclosure_id}/triage` | Record triage | Authorized analyst |
| POST | `/disclosures/{disclosure_id}/communications` | Record approved communication | Authorized |
| POST | `/disclosures/{disclosure_id}/remediation` | Record remediation status | Authorized |
| POST | `/disclosures/{disclosure_id}/retests` | Record retest | Authorized reviewer |
| POST | `/disclosures/{disclosure_id}/publication-decisions` | Approve safe disclosure | Authorized reviewer |

Private disclosure records must never become public through ordinary report-listing endpoints.

## 9.7 Awareness APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/awareness/articles` | List published articles | Public |
| GET | `/awareness/articles/{article_id}` | Retrieve article | Public |
| GET | `/awareness/articles/{article_id}/quiz` | Start eligible quiz | Authenticated |
| POST | `/awareness/quizzes/{quiz_id}/attempts` | Create quiz attempt | Authenticated |
| POST | `/awareness/attempts/{attempt_id}/submit` | Submit answers | Attempt owner |
| GET | `/awareness/attempts/{attempt_id}` | Retrieve result | Attempt owner |
| GET | `/awareness/tokens/me` | Retrieve token balance and history | Authenticated |
| GET | `/awareness/badges` | List available badges | Public |
| GET | `/awareness/users/me/badges` | Retrieve earned badges | Authenticated |
| GET | `/awareness/leaderboards/weekly` | Retrieve awareness leaderboard | Public, privacy-filtered |

### Quiz submission request

```json
{
  "answers": [
    {
      "question_id": "QUESTION_UUID",
      "option_id": "OPTION_UUID"
    }
  ]
}
```

### Quiz rules

- Standard quizzes contain five questions.
- A pass requires at least four correct answers.
- The passing threshold is 80%.
- Correct answers are evaluated server-side.
- Correct-answer information is not sent before submission.
- Each attempt is associated with an authenticated user.
- Token awards must be recorded in a transaction with an idempotency safeguard.
- Repeated submissions cannot repeatedly award tokens.
- Attempt limits and retry rules must be configured.
- Leaderboard calculations must use server-authoritative records.

### Example quiz result

```json
{
  "success": true,
  "data": {
    "attempt_id": "ATTEMPT_UUID",
    "correct_answers": 4,
    "total_questions": 5,
    "percentage": 80,
    "passed": true,
    "tokens_awarded": 10
  }
}
```

The example token amount is illustrative, not a final reward policy.

## 9.8 Public educational simulation APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/lab/public/scenarios` | List published educational scenarios | Public |
| GET | `/lab/public/scenarios/{scenario_id}` | Retrieve scenario | Public |
| POST | `/lab/public/scenarios/{scenario_id}/runs` | Start simulation | Authenticated |
| POST | `/lab/public/runs/{run_id}/submit` | Submit choices | Run owner |
| GET | `/lab/public/runs/{run_id}` | Retrieve learning feedback | Run owner |

These scenarios must be safe and fictional or appropriately sanitized.

## 9.9 Enterprise simulation APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/enterprise/scenarios` | List authorized enterprise scenarios | Organization member |
| POST | `/enterprise/simulation-runs` | Start authorized simulation | Authorized organization member |
| GET | `/enterprise/simulation-runs/{run_id}` | Retrieve private run | Tenant-authorized |
| GET | `/enterprise/simulation-runs/{run_id}/results` | Retrieve private metrics | Tenant-authorized |
| POST | `/enterprise/simulation-runs/{run_id}/complete` | Finalize a run | Authorized system/agent flow |

All enterprise simulation records must be tenant-isolated.

## 9.10 Organization APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/organizations` | Register an organization | Authenticated |
| GET | `/organizations/me` | List current memberships | Authenticated |
| GET | `/organizations/{organization_id}` | View authorized organization details | Member |
| PATCH | `/organizations/{organization_id}` | Update permitted details | Organization administrator |
| GET | `/organizations/{organization_id}/members` | List members | Organization administrator |
| POST | `/organizations/{organization_id}/invitations` | Invite member | Organization administrator |
| POST | `/organizations/invitations/{invite_id}/accept` | Accept invitation | Invite recipient |
| PATCH | `/organizations/{organization_id}/members/{user_id}` | Update membership role | Organization administrator |
| DELETE | `/organizations/{organization_id}/members/{user_id}` | Revoke membership | Authorized administrator |

Organization ownership, membership and role changes must be recorded in the audit log.

## 9.11 Enterprise incident APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/enterprise/incidents` | Submit private incident | Organization member |
| GET | `/enterprise/incidents` | List tenant incidents | Tenant-authorized |
| GET | `/enterprise/incidents/{incident_id}` | Retrieve private incident | Tenant-authorized |
| PATCH | `/enterprise/incidents/{incident_id}` | Update permitted incident fields | Tenant-authorized |
| POST | `/enterprise/incidents/{incident_id}/intelligence-sharing` | Request approved sanitized sharing | Authorized |

Private enterprise incidents must not automatically become public intelligence.

Sharing requires a defined authorization and sanitization process.

## 9.12 Assurance APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/assurance/assessments` | Register an assessment request | Verified organization |
| GET | `/assurance/assessments` | List authorized assessments | Organization/reviewer |
| GET | `/assurance/assessments/{assessment_id}` | Retrieve assessment details | Authorized |
| PATCH | `/assurance/assessments/{assessment_id}/scope` | Update approved scope | Authorized |
| GET | `/assurance/assessments/{assessment_id}/scenarios` | Retrieve permitted scenarios | Authorized |
| POST | `/assurance/assessments/{assessment_id}/agent-enrollment` | Enroll an agent | Authorized |
| GET | `/assurance/agents/{agent_id}/status` | Retrieve agent status | Authorized |
| POST | `/assurance/agents/{agent_id}/results` | Submit authenticated results | Agent identity |
| GET | `/assurance/assessments/{assessment_id}/metrics` | Retrieve private metrics | Authorized |
| GET | `/assurance/assessments/{assessment_id}/score` | Retrieve confidential score | Authorized |
| GET | `/assurance/assessments/{assessment_id}/report` | Retrieve confidential report | Authorized |
| POST | `/assurance/assessments/{assessment_id}/reviews` | Submit assessment review | Authorized reviewer |
| POST | `/assurance/assessments/{assessment_id}/certification-decisions` | Record formal decision | Authorized decision-maker |
| POST | `/assurance/assessments/{assessment_id}/publication-consents` | Record publication consent | Authorized organization representative |
| GET | `/certifications/{certification_id}/verify` | Public certificate verification | Public |

### Agent result request

This endpoint is not a normal browser endpoint.

It requires an authenticated agent identity and the approved agent protocol.

Illustrative payload:

```json
{
  "assessment_id": "ASSESSMENT_UUID",
  "agent_id": "AGENT_UUID",
  "run_id": "RUN_UUID",
  "package_digest": "SHA256_DIGEST",
  "nonce": "SERVER_ISSUED_NONCE",
  "agent_version": "1.0.0",
  "scenario_version": "1.0",
  "results": [
    {
      "scenario_id": "SCENARIO_UUID",
      "detection_status": "detected",
      "latency_ms": 120,
      "reason_code": "SUSPICIOUS_PATTERN"
    }
  ]
}
```

This is an illustrative data contract, not a complete secure transport protocol.

The production protocol must define:
- mTLS identity and certificate validation.
- Request signature or authenticated envelope.
- Nonce generation and expiry.
- Replay prevention.
- Package digest validation.
- Run sequencing.
- Agent revocation.
- Result schema validation.
- Rate and payload limits.
- Idempotency behavior.
- Audit logging.

Never trust a result merely because it arrived through an authenticated connection.

## 9.13 Certification verification API

Example:

`GET /api/v1/certifications/{certification_id}/verify`

Example public response:

```json
{
  "success": true,
  "data": {
    "certification_id": "CERTIFICATE_UUID",
    "organization_name": "Example Organization",
    "product_name": "Example Product",
    "scope_summary": "Approved assessment scope",
    "status": "active",
    "issued_at": "2026-12-07T00:00:00Z",
    "expires_at": "2027-12-07T00:00:00Z"
  }
}
```

The example dates and organization are illustrative.

Only information approved for publication may be returned.

A public certificate must not expose:
- Private assessment scores without consent.
- Vulnerability details.
- Internal test datasets.
- Company source code.
- Customer data.
- Confidential reviewer notes.

## 9.14 Audit APIs

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| GET | `/audit/events` | Retrieve authorized audit events | Authorized auditor |
| GET | `/audit/events/{event_id}` | Retrieve event detail | Authorized auditor |
| GET | `/audit/exports` | Request approved audit export | Authorized administrator/auditor |

Audit access must itself be auditable.

# 10. Query Parameters and Filtering

Common query parameters:

| Parameter | Purpose |
|---|---|
| `cursor` | Pagination position |
| `limit` | Maximum result count |
| `category` | Filter by category |
| `status` | Filter by status |
| `from` | Start timestamp |
| `to` | End timestamp |
| `sort` | Approved sorting option |
| `q` | Search text |

The backend must validate allowed filters and maximum page sizes.

Do not accept arbitrary SQL column names or raw query fragments from clients.

# 11. Idempotency

Sensitive operations may be retried due to network failures.

Examples:

- Report submission.
- Quiz reward allocation.
- Assessment result submission.
- Certification decision creation.
- Reward claims.

For applicable endpoints, support an idempotency key:

```http
Idempotency-Key: UNIQUE_OPERATION_KEY
```

The backend must associate the key with the authenticated actor, operation and result.

Repeated identical requests should not create duplicate financial or reward effects.

Idempotency records must have an explicit retention policy.

# 12. File Upload API Design

Evidence upload must use a controlled workflow.

Recommended sequence:

1. Client requests upload authorization.
2. Backend checks ownership and resource authorization.
3. Backend creates an upload session.
4. Client uploads to the private Supabase Storage bucket using the approved mechanism.
5. Backend verifies upload metadata and object location.
6. File scanning and validation occur.
7. Evidence record is finalized.
8. Authorized reviewers can access it.

Rules:

- Enforce maximum file size.
- Allow only approved file types.
- Verify actual file content, not just filename or MIME declaration.
- Generate safe storage object names.
- Prevent path traversal.
- Scan untrusted files.
- Restrict download permissions.
- Use short-lived signed URLs where appropriate.
- Log sensitive evidence access.
- Apply retention and deletion policies.

Never make the evidence bucket public.

# 13. Error Catalogue

| Error code | Meaning |
|---|---|
| `AUTHENTICATION_REQUIRED` | Missing authentication |
| `INVALID_TOKEN` | Token invalid |
| `PERMISSION_DENIED` | Operation not authorized |
| `RESOURCE_NOT_FOUND` | Resource unavailable |
| `VALIDATION_ERROR` | Input invalid |
| `INVALID_STATE_TRANSITION` | Workflow transition prohibited |
| `TENANT_ACCESS_DENIED` | Cross-tenant access rejected |
| `DUPLICATE_REQUEST` | Duplicate operation |
| `RATE_LIMIT_EXCEEDED` | Too many requests |
| `FILE_TYPE_NOT_ALLOWED` | Unsupported evidence type |
| `FILE_TOO_LARGE` | File exceeds limit |
| `ANALYSIS_UNAVAILABLE` | AI service unavailable |
| `AGENT_REVOKED` | Assessment agent no longer authorized |
| `INVALID_ASSESSMENT_RESULT` | Result failed validation |
| `INTERNAL_ERROR` | Unexpected server failure |

# 14. Rate Limiting

Apply rate limits to:

- Authentication attempts.
- Report submissions.
- Comments.
- Upload authorization.
- Quiz attempts.
- Public search.
- AI analysis requests.
- Enterprise simulation requests.
- Agent result submission.
- Public certificate verification.

Rate limits must consider the authenticated user, tenant, IP address and endpoint risk as appropriate.

Avoid exposing private rate-limit information that would help abuse detection.

# 15. API Security Requirements

1. HTTPS in deployed environments.
2. Strict CORS configuration.
3. Authentication token validation.
4. Server-side authorization.
5. Tenant isolation.
6. Request size limits.
7. Input validation.
8. Output filtering.
9. Rate limiting.
10. Idempotency where appropriate.
11. Secure file upload.
12. Audit logging.
13. Secret management.
14. Safe error handling.
15. Protection against injection attacks.
16. Protection against mass assignment.
17. Protection against insecure direct object references.
18. Protection against replay.
19. Explicit API versioning.
20. Automated security testing.

## 15.1 Mass assignment protection

Never pass an entire client JSON object directly into a database update.

Define explicit writable fields for each operation.

## 15.2 Object-level authorization

Every endpoint that accepts a resource ID must verify that the actor is authorized to access that specific resource.

Checking only whether a user is logged in is insufficient.

## 15.3 Enterprise tenant protection

The backend must derive the user's permitted organization memberships from authoritative server-side records.

Do not rely on a client-provided `organization_id`.

# 16. API Testing Requirements

Use:
- Pytest.
- FastAPI TestClient or HTTPX.
- Test PostgreSQL database.
- Mocked AI provider for deterministic tests.
- Dedicated test identities and organizations.

Required tests:

### Authentication
- Missing token.
- Invalid token.
- Expired token.
- Wrong audience.
- Valid token.

### Authorization
- User accessing own report.
- User accessing another user's private report.
- Moderator accessing assigned case.
- Unauthorized user attempting reviewer decision.
- Enterprise member accessing own tenant.
- Enterprise member attempting cross-tenant access.

### Reports
- Valid report creation.
- Missing title.
- Invalid category.
- Unauthorized evidence reference.
- Duplicate submission retry.

### Awareness
- Correct quiz scoring.
- Incorrect quiz scoring.
- Passing at 4/5.
- Failing at 3/5.
- Duplicate submission.
- Duplicate token allocation.

### Enterprise
- Organization membership validation.
- Private incident access.
- Cross-tenant isolation.
- Invitation expiry and acceptance.

### Assurance
- Agent authentication failure.
- Revoked agent rejection.
- Invalid package digest.
- Replayed nonce.
- Duplicate result submission.
- Invalid assessment scope.
- Unauthorized score access.
- Publication without consent.
- Certification decision without sufficient reviewer authorization.

### Evidence
- Invalid file type.
- Oversized file.
- Unauthorized upload.
- Unauthorized download.
- Storage object path manipulation.
- Incomplete upload cleanup.

# 17. OpenAPI Requirements

FastAPI should generate an OpenAPI specification.

The implementation must:

- Define concrete request models.
- Define concrete response models.
- Document authentication requirements.
- Document permissions.
- Document status codes.
- Document pagination.
- Document error responses.
- Document field constraints.
- Document examples.
- Avoid generic response objects where precise schemas are possible.

The OpenAPI document must be validated using a compatible OpenAPI 3.1 parser or linter before being treated as valid.

The OpenAPI document and actual FastAPI implementation must remain synchronized.

# 18. Implementation Phases

## Phase 1 — Core platform APIs

- Authentication.
- Profiles.
- Reports.
- Threats.
- Evidence metadata.
- Comments.
- Basic search.

## Phase 2 — Intelligence and verification

- Analysis jobs.
- Indicators.
- Similarity.
- Review queue.
- Review decisions.
- Appeals.

## Phase 3 — Awareness

- Articles.
- Quizzes.
- Attempts.
- Tokens.
- Badges.
- Leaderboards.

## Phase 4 — Enterprise and lab

- Organizations.
- Membership.
- Private incidents.
- Public simulations.
- Enterprise simulations.

## Phase 5 — Assurance

- Assessment registration.
- Scope management.
- Agent enrollment.
- Secure result submission.
- Metrics.
- Scores.
- Reports.
- Reviewer decisions.
- Certification.
- Public verification.

## Phase 6 — Hardening

- Security tests.
- Performance tests.
- Rate limiting.
- Audit exports.
- Monitoring.
- Recovery testing.
- API compatibility checks.

# 19. Definition of Done

An endpoint is considered implemented only when:

- Request schema is defined.
- Response schema is defined.
- Authentication is enforced where required.
- Authorization is enforced.
- Tenant isolation is enforced where applicable.
- Validation rules are implemented.
- Errors are handled consistently.
- Audit requirements are implemented.
- Automated tests pass.
- OpenAPI documentation matches the implementation.

A documented endpoint is not automatically an implemented endpoint.

# 20. What You Must Do

## Actions

1. Open the `V-SURAKSHA` folder in VS Code.
2. Open the `docs` folder.
3. Create `03-api-contract.md`.
4. Paste this entire document.
5. Save using `Ctrl + S`.

## Expected folder structure

```text
V-SURAKSHA/
└── docs/
    ├── 01-product-requirements.md
    ├── 02-system-architecture.md
    └── 03-api-contract.md
```

## Completion checklist

- [ ] API document created.
- [ ] Complete content pasted.
- [ ] Endpoint catalogue retained.
- [ ] Request and response examples retained.
- [ ] Security requirements retained.
- [ ] File saved.

# 21. Document Control

**Document:** API Contract Specification  
**ID:** VS-API-001  
**Version:** 1.0  
**Status:** Proposed API baseline  
**Next document:** Database Design Specification V2.0

This is a proposed API contract. It is not a complete executable OpenAPI specification, and no endpoint implementation or automated API validation is claimed.