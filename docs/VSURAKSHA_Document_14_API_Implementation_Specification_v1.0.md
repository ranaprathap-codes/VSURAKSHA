# V**SURAKSHA** — Document 14
## API Implementation Specification

**Document ID:** VS-DOC-14  
**Version:** 1.0  
**Status:** Draft implementation specification  
**Prepared:** 7 December 2026  
**Owner:** V**SURAKSHA**  
**Depends on:** API Contract Document, OpenAPI 3.1 baseline, Database Design V2.0, Physical Schema Specification (Document 13), Security & Authorization Specification, Workflow and State-Machine Specification  
**Next document:** Document 15 — AI/ML Intelligence Architecture and Evaluation Specification

---

## 1. Purpose

This document defines how V**SURAKSHA**'s API should be implemented as a secure, versioned, testable FastAPI service. It converts the existing API outline into a consistent implementation standard covering:

- API boundaries and versioning.
- Authentication, authorization and tenant isolation.
- Request/response conventions and validation.
- Error handling and pagination.
- Idempotency, concurrency and rate limiting.
- Domain endpoint contracts for the public network, intelligence, verification, awareness, Lab, Enterprise and Assurance.
- Evidence upload and secure agent communication.
- WebSocket event delivery for live simulations.
- Audit, observability, testing and implementation order.

The endpoint contracts below are a proposed implementation baseline. They must be reconciled with the final physical schema and generated OpenAPI document. This specification is not evidence that endpoints have been implemented, tested or deployed.

## 2. API design principles

1. **One authoritative backend:** the browser is an untrusted client. FastAPI performs authorization and all consequential business validation.
2. **Identity is not authorization:** a valid JWT identifies the caller but does not grant access to every resource.
3. **Tenant context is server-derived:** the backend confirms current organization membership and role.
4. **Explicit public projections:** public endpoints return sanitized DTOs, not raw database rows.
5. **AI is advisory:** AI results do not independently verify allegations, submit authority referrals or issue certification.
6. **Private by default:** evidence, disclosure records, enterprise incidents and assessment scores are private unless a specific publication rule allows access.
7. **Idempotent consequential operations:** retries must not duplicate rewards, reports, assessment results or external actions.
8. **Stable contracts:** version changes and breaking changes are deliberate and documented.
9. **Observable operations:** each request and background job has correlation identifiers and safe audit metadata.
10. **Fail closed:** if authorization, tenant membership, signature or state validation cannot be established, deny the operation.

## 3. API architecture

### 3.1 Recommended stack

- Python 3.12+ (confirm supported runtime version during implementation).
- FastAPI.
- Pydantic v2 for request/response validation.
- SQLAlchemy 2.x or a clearly selected database access strategy.
- Alembic only if the team chooses it alongside Supabase migration management; avoid two competing schema authorities.
- Supabase Auth as JWT issuer.
- PostgreSQL through Supabase.
- Supabase Storage for private evidence.
- Redis/worker queue when asynchronous workload requires it.
- Pytest and HTTPX for API tests.
- OpenAPI 3.1 generated from FastAPI and reviewed against this contract.

**Decision:** Supabase SQL migrations remain the source of truth for database schema. Do not independently let Alembic and Supabase migrations make conflicting schema changes. If Alembic is introduced for a specific reason, define a strict ownership and reconciliation process first.

### 3.2 Layered request flow

```text
Browser / Enterprise Client / Assessment Agent
                    |
             HTTPS / WSS
                    |
              API Gateway
                    |
        FastAPI middleware layer
   (request ID, CORS, rate limit, logging)
                    |
       JWT authentication dependency
                    |
      Authorization + tenant resolver
                    |
          Router / DTO validation
                    |
          Application service layer
                    |
       Domain rules + state machines
                    |
    Repository / PostgreSQL / Storage
                    |
       Outbox + background workers
                    |
          Audit / Observability
```

Routers should be thin. Business rules belong in application/domain services, not in route functions or frontend code.

### 3.3 Base URL and versioning

Use `/api/v1` for the first stable public API.

Examples:
- `/api/v1/reports`
- `/api/v1/threats`
- `/api/v1/organizations`
- `/api/v1/assessments`

Versioning rules:
- Add optional, backward-compatible fields without changing existing field meaning.
- Do not silently change enum semantics.
- Breaking changes require a new API version or a formally managed deprecation plan.
- Publish deprecation and sunset dates.
- Keep internal agent protocol version separate from public REST API version.

## 4. Common request and response conventions

### 4.1 JSON

- Request and response bodies use UTF-8 JSON unless a route explicitly handles file bytes.
- Use ISO 8601 timestamps with timezone offsets; responses should normally serialize UTC with `Z`.
- Use UUID strings for internal identifiers.
- Use decimal strings or JSON numbers with defined precision for scores and monetary-like values. Avoid binary floating-point rounding for currency.
- Reject unknown fields on sensitive write requests unless the schema explicitly allows extension metadata.
- Enforce maximum body size and field length.

### 4.2 Success response

For ordinary resource operations:

```json
{
  "data": {
    "id": "8e0f4b8a-0b3a-4c40-8ef0-40c44e8e2f0a",
    "status": "submitted"
  },
  "meta": {
    "request_id": "req_01JEXAMPLE"
  }
}
```

The example identifier is illustrative only.

### 4.3 Paginated response

```json
{
  "data": [],
  "pagination": {
    "next_cursor": null,
    "has_more": false
  },
  "meta": {
    "request_id": "req_01JEXAMPLE"
  }
}
```

Use cursor pagination for feeds and high-volume lists. Avoid offset pagination for rapidly changing feeds. Cursor values should be opaque, validated and bound to the filter/sort context where appropriate.

### 4.4 Error response

Use one consistent error structure:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid fields.",
    "details": [
      {
        "field": "title",
        "reason": "must contain at least 5 characters"
      }
    ]
  },
  "meta": {
    "request_id": "req_01JEXAMPLE"
  }
}
```

Do not return stack traces, SQL messages, internal paths, secret names, raw JWT claims or sensitive moderation notes.

### 4.5 HTTP status codes

| Status | Meaning | Typical use |
|---|---|---|
| 200 | OK | Successful read/update/action |
| 201 | Created | Resource created |
| 202 | Accepted | Background job queued |
| 204 | No Content | Successful delete/revoke with no body |
| 400 | Bad Request | Invalid request structure or cursor |
| 401 | Unauthorized | Missing/invalid/expired authentication |
| 403 | Forbidden | Authenticated but not permitted |
| 404 | Not Found | Missing resource or intentionally concealed private resource |
| 409 | Conflict | Invalid state transition, duplicate operation |
| 413 | Content Too Large | Upload/body exceeds limit |
| 415 | Unsupported Media Type | Unsupported upload content |
| 422 | Unprocessable Entity | Schema or domain validation failure |
| 429 | Too Many Requests | Rate limit |
| 500 | Internal Server Error | Unexpected failure |
| 502/503 | Upstream/Unavailable | Required dependency unavailable |

Choose consistently between 403 and 404 for private resources to avoid leaking their existence. Document the policy and apply it uniformly.

## 5. Authentication and authorization

### 5.1 Supabase JWT validation

For user routes, validate:
- Signature using the issuer's published key set or configured verification method.
- Issuer.
- Audience.
- Expiry and not-before claims where present.
- Subject (`sub`) as a valid user UUID.
- Expected token type/claims for the configured Supabase Auth setup.

Key rotation and key-cache refresh must be supported. Do not accept a JWT merely because it can be decoded.

### 5.2 Actor context

After validating the JWT, load authoritative account status, global roles and organization memberships. Build an immutable request actor context:

```python
class ActorContext:
    user_id: UUID
    account_status: str
    global_permissions: frozenset[str]
    organization_memberships: tuple
    request_id: str
```

This is a conceptual example. The implementation should use validated Pydantic/dataclass types and should not accept actor context from the request body.

### 5.3 Authorization model

Every protected operation checks:
1. Authentication.
2. Account status.
3. Permission for the action.
4. Resource-level relationship.
5. Tenant membership and tenant status if relevant.
6. Resource state and allowed transition.
7. Additional separation-of-duties requirements.

Use permission keys, e.g.:
- `network.report.create`
- `network.report.read_own`
- `network.report.moderate`
- `intelligence.analysis.read`
- `verification.case.review`
- `awareness.content.manage`
- `enterprise.incident.read`
- `enterprise.incident.manage`
- `assurance.assessment.read`
- `assurance.assessment.review`
- `assurance.certification.decide`
- `audit.read`

Do not rely on frontend route hiding. Every API operation independently enforces permission checks.

### 5.4 Tenant resolver

For organization-scoped routes:
- Read the organization ID from the route.
- Confirm the organization exists and is active/eligible.
- Confirm the actor has active membership.
- Check the membership role/permission for this operation.
- Bind the organization ID into every database query and mutation.
- Verify the target resource belongs to that organization.

A client-supplied `organization_id` in JSON is never sufficient authorization.

### 5.5 Separation of duties

- A company cannot approve or suppress a public verification decision about itself.
- A company user cannot independently issue V**SURAKSHA** certification.
- An assessment reviewer must declare conflicts of interest.
- Certification approval follows the defined reviewer quorum/governance policy.
- Platform administrators should not casually override immutable decision history; overrides require reason and audit.

## 6. Validation and DTO rules

Use separate request and response models. Never serialize ORM objects directly as public API responses.

### 6.1 Request validation

- Validate UUIDs, enums, timestamps, lengths, numeric bounds and list limits.
- Normalize safe values consistently.
- Reject unexpected fields on sensitive endpoints.
- Validate URLs and domains without fetching them.
- Treat uploaded file names, MIME types and file contents as untrusted.
- Avoid accepting arbitrary SQL filters, sort expressions or storage paths.
- Apply request size limits before parsing large bodies.

### 6.2 Response DTOs

Public DTOs must exclude:
- Reporter email and private identity.
- Private evidence paths.
- Internal reviewer notes.
- Unredacted victim details.
- Enterprise-only data.
- AI prompts and internal model traces.
- Private assessment scores and findings.
- Agent credentials and security-sensitive configuration.

### 6.3 Example Pydantic request model

```python
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

class ReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal[
        "upi_fraud",
        "phishing",
        "impersonation",
        "account_takeover",
        "malware",
        "data_exposure",
        "social_engineering",
        "other",
    ]
    title: str = Field(min_length=5, max_length=180)
    description: str = Field(min_length=20, max_length=20000)
    occurred_at: str | None = None
```

This is an illustrative request model. Production code should use a timezone-aware datetime type rather than a free-form string, add content-safety validation, and align all enums with the database.

## 7. Idempotency, concurrency and rate limits

### 7.1 Idempotency

Require an `Idempotency-Key` header for operations where a retry could create duplicate effects, including:
- Quiz submission/reward issuance.
- Assessment result ingestion.
- Agent result submission.
- Reward claim creation.
- External referral submission request.
- Other payment-like or irreversible workflows.

Server behavior:
1. Scope key to actor/tenant and operation.
2. Store request digest and result reference.
3. If same key and same request digest recur, return the original outcome.
4. If same key with a different digest is used, return `409 IDEMPOTENCY_KEY_REUSED`.
5. Define retention period for idempotency records.
6. Ensure the idempotency record and domain mutation commit atomically where possible.

### 7.2 Concurrency

Use database constraints and transactional updates for:
- One reward per qualifying quiz attempt.
- Unique threat display number.
- Unique simulation event sequence per run.
- Assessment state transitions.
- Certification decision quorum.
- Agent result replay prevention.

Do not implement uniqueness solely as a prior `SELECT` followed by `INSERT`.

### 7.3 Rate limiting

Apply rate limits by actor, IP, organization and route risk. Example policy bands (initial values require load testing):
- Authentication-sensitive routes: strict.
- Report creation: moderate, with abuse controls.
- Public read/search: higher but bounded.
- Evidence upload: strict count and byte limits.
- Quiz submissions: per-user and per-quiz limits.
- Agent result endpoints: per-agent policy.
- Admin and certification decisions: low-volume, strongly audited.

Return `429` with `Retry-After` where appropriate. Do not expose internal rate-limit keys.

## 8. API endpoint catalogue

The following is the proposed V1 route catalogue. Exact schemas and query parameters must be represented in the final OpenAPI file.

### 8.1 Account and identity

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/me` | Authenticated | Current profile and safe permissions summary |
| PATCH | `/api/v1/me` | Authenticated | Update permitted profile fields |
| GET | `/api/v1/me/organizations` | Authenticated | List current memberships |
| POST | `/api/v1/organizations/{organization_id}/invites` | Org admin | Invite a member |
| POST | `/api/v1/invitations/{token}/accept` | Authenticated | Accept valid invitation |
| DELETE | `/api/v1/organizations/{organization_id}/members/{user_id}` | Org owner/admin | Remove membership, subject to policy |

Do not expose raw role-management endpoints to ordinary clients. Privileged role changes require dedicated authorization and audit.

### 8.2 Reports and community network

| Method | Route | Access | Purpose |
|---|---|---|---|
| POST | `/api/v1/reports` | Authenticated | Submit a report |
| GET | `/api/v1/reports/mine` | Authenticated | List own reports |
| GET | `/api/v1/reports/{report_id}` | Owner/reviewer | Read permitted report |
| PATCH | `/api/v1/reports/{report_id}` | Owner, limited states | Edit permitted fields |
| POST | `/api/v1/reports/{report_id}/evidence-intents` | Owner | Create authorized upload intent |
| POST | `/api/v1/reports/{report_id}/evidence/{evidence_id}/complete` | Owner | Complete/verify upload |
| DELETE | `/api/v1/reports/{report_id}/evidence/{evidence_id}` | Owner/reviewer | Request evidence removal under policy |
| GET | `/api/v1/threats` | Public/authenticated | List approved public threats |
| GET | `/api/v1/threats/{threat_id}` | Public/authenticated | Read public sanitized threat |
| GET | `/api/v1/incidents` | Public/authenticated | List approved public incidents |
| GET | `/api/v1/campaigns` | Public/authenticated | List approved public campaigns |
| POST | `/api/v1/reports/{report_id}/comments` | Authenticated | Add allowed comment |
| GET | `/api/v1/reports/{report_id}/comments` | Authorized | List sanitized comments |

Do not expose a public endpoint that returns private reports by simply accepting a report UUID.

### 8.3 Intelligence

| Method | Route | Access | Purpose |
|---|---|---|---|
| POST | `/api/v1/reports/{report_id}/analysis-jobs` | Authorized analyst/system | Queue AI analysis |
| GET | `/api/v1/analysis-jobs/{job_id}` | Requester/analyst | Read job status |
| GET | `/api/v1/analysis-jobs/{job_id}/result` | Authorized analyst/reviewer | Read structured result |
| GET | `/api/v1/intelligence/search` | Public or analyst, scoped DTO | Search approved intelligence |
| GET | `/api/v1/threats/{threat_id}/relationships` | Public/analyst, filtered | Read permitted graph links |

AI job creation must be idempotent. Do not expose internal prompts, secrets, raw model traces or restricted indicators.

### 8.4 Verification and moderation

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/reviewer/queue` | Reviewer | List assigned/eligible review cases |
| GET | `/api/v1/reviewer/cases/{case_id}` | Assigned reviewer | Read review case |
| POST | `/api/v1/reviewer/cases/{case_id}/decisions` | Authorized reviewer | Record a decision |
| POST | `/api/v1/reviewer/cases/{case_id}/request-information` | Authorized reviewer | Request clarification |
| POST | `/api/v1/reports/{report_id}/appeals` | Eligible reporter | Submit appeal |
| GET | `/api/v1/reviewer/appeals` | Appeal reviewer | List appeals |
| POST | `/api/v1/reviewer/appeals/{appeal_id}/decisions` | Appeal reviewer | Decide appeal |
| POST | `/api/v1/reviewer/referrals` | Authorized reviewer | Create proposed authority referral |
| POST | `/api/v1/reviewer/referrals/{referral_id}/approve` | Separate authorized approver | Approve referral |

A referral is not transmitted externally merely because it has been drafted. External submission requires a separately controlled and audited operation.

### 8.5 Private vulnerability disclosure

| Method | Route | Access | Purpose |
|---|---|---|---|
| POST | `/api/v1/disclosures` | Authenticated researcher | Submit private disclosure |
| GET | `/api/v1/disclosures/{disclosure_id}` | Submitter/assigned reviewer/authorized recipient | Read permitted disclosure |
| POST | `/api/v1/disclosures/{disclosure_id}/evidence-intents` | Authorized participant | Create private upload intent |
| POST | `/api/v1/disclosures/{disclosure_id}/communications` | Authorized participant | Add private communication |
| POST | `/api/v1/disclosures/{disclosure_id}/triage` | Assigned reviewer | Record triage action |
| POST | `/api/v1/disclosures/{disclosure_id}/remediation-events` | Authorized party | Record remediation status |
| POST | `/api/v1/disclosures/{disclosure_id}/retests` | Assigned reviewer | Record retest |
| POST | `/api/v1/disclosures/{disclosure_id}/publication-approvals` | Authorized approver | Approve coordinated disclosure |

All disclosure routes require restrictive authorization. Do not reuse public report DTOs.

### 8.6 Awareness

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/awareness/articles` | Public | List published articles |
| GET | `/api/v1/awareness/articles/{slug}` | Public | Read published article |
| GET | `/api/v1/awareness/articles/{slug}/quiz` | Authenticated | Get quiz without answer key |
| POST | `/api/v1/awareness/quizzes/{quiz_id}/attempts` | Authenticated | Start attempt |
| POST | `/api/v1/awareness/attempts/{attempt_id}/submit` | Attempt owner | Submit answers |
| GET | `/api/v1/awareness/attempts/{attempt_id}/result` | Attempt owner | Read result and explanations |
| GET | `/api/v1/awareness/leaderboards/weekly` | Public | Read published leaderboard |
| GET | `/api/v1/awareness/me/tokens` | Authenticated | Read token balance and ledger summary |
| GET | `/api/v1/awareness/badges` | Public/authenticated | List badge definitions |
| GET | `/api/v1/awareness/me/badges` | Authenticated | List earned badges |

The server chooses or validates the question set and calculates the score. For the standard five-question quiz, passing requires at least 4 correct answers (80%). The client never submits a claimed score or token amount.

### 8.7 Public educational Lab

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/lab/public/scenarios` | Public/authenticated | List safe educational scenarios |
| POST | `/api/v1/lab/public/runs` | Authenticated | Start an educational simulation |
| GET | `/api/v1/lab/public/runs/{run_id}` | Run owner | Read run state |
| POST | `/api/v1/lab/public/runs/{run_id}/responses` | Run owner | Submit learner response |
| POST | `/api/v1/lab/public/runs/{run_id}/complete` | Run owner | Complete and score learning exercise |

Public educational simulations use fictional content. They must not send real payment requests, execute malware, collect credentials or expose active malicious infrastructure.

### 8.8 Enterprise workspace

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/organizations/{organization_id}/overview` | Active org member | Private overview |
| GET | `/api/v1/organizations/{organization_id}/incidents` | Permitted org member | List internal incidents |
| POST | `/api/v1/organizations/{organization_id}/incidents` | Incident manager | Create internal incident |
| GET | `/api/v1/organizations/{organization_id}/incidents/{incident_id}` | Permitted org member | Read incident |
| PATCH | `/api/v1/organizations/{organization_id}/incidents/{incident_id}` | Incident manager | Update allowed fields |
| GET | `/api/v1/organizations/{organization_id}/simulations` | Permitted org member | List private simulation runs |
| GET | `/api/v1/organizations/{organization_id}/reports` | Authorized org member | List private assessment reports |

Every route must verify the resource's organization matches the route organization. Do not rely on the path alone.

### 8.9 Enterprise defensive simulations

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/organizations/{organization_id}/lab/scenarios` | Authorized org member | List approved scenarios |
| POST | `/api/v1/organizations/{organization_id}/lab/runs` | Authorized org admin/analyst | Start approved run |
| GET | `/api/v1/organizations/{organization_id}/lab/runs/{run_id}` | Authorized org member | Read run summary |
| GET | `/api/v1/organizations/{organization_id}/lab/runs/{run_id}/events` | Authorized org member | Replay permitted events |
| POST | `/api/v1/organizations/{organization_id}/lab/runs/{run_id}/cancel` | Authorized operator | Cancel run |

The simulation engine creates authoritative events. Browser clients can request pause/resume/cancel only if the state machine permits those actions; they cannot submit fabricated node results.

### 8.10 Assurance

| Method | Route | Access | Purpose |
|---|---|---|---|
| POST | `/api/v1/assurance/organizations` | Organization representative | Request assurance onboarding |
| POST | `/api/v1/assurance/assessments` | Verified org representative | Request assessment |
| GET | `/api/v1/assurance/assessments/{assessment_id}` | Org members/reviewers per policy | Read permitted assessment |
| POST | `/api/v1/assurance/assessments/{assessment_id}/scope-approval` | Authorized org representative | Approve scope |
| GET | `/api/v1/assurance/assessments/{assessment_id}/agent-instructions` | Authorized org agent operator | Retrieve safe deployment instructions |
| POST | `/api/v1/assurance/agent/heartbeat` | mTLS agent identity | Agent heartbeat |
| POST | `/api/v1/assurance/agent/results` | mTLS agent identity | Submit signed result envelope |
| GET | `/api/v1/assurance/assessments/{assessment_id}/report` | Authorized org/reviewer | Retrieve confidential report |
| POST | `/api/v1/assurance/assessments/{assessment_id}/review-decisions` | Authorized reviewer | Record review decision |
| POST | `/api/v1/assurance/certifications/{certification_id}/decisions` | Authorized certification reviewer | Record formal decision |
| GET | `/api/v1/certifications/{certification_reference}/verify` | Public | Verify approved public certificate details |

Public certification verification returns only approved fields and only when publication consent and current certification status allow it.

### 8.11 Administration and audit

Administrative routes must be explicitly scoped and not exposed as a generic unrestricted CRUD API. Examples:
- `GET /api/v1/admin/audit-events`
- `GET /api/v1/admin/trusted-sources`
- `POST /api/v1/admin/trusted-sources`
- `PATCH /api/v1/admin/trusted-sources/{source_id}`
- `GET /api/v1/admin/system-health`

Access is permission-based, audited and preferably restricted to operational network/security controls. Do not expose secrets through health endpoints.

## 9. Representative endpoint contracts

### 9.1 Create report

`POST /api/v1/reports`

Headers:
- `Authorization: Bearer <access-token>`
- `Content-Type: application/json`
- Optional `Idempotency-Key` (recommended for client retry safety)

Request:

```json
{
  "category": "phishing",
  "title": "Impersonation message claiming to be bank support",
  "description": "A fictionalized or redacted description of the observed message.",
  "occurred_at": "2026-12-06T10:15:00Z"
}
```

Response: `201 Created`

```json
{
  "data": {
    "id": "8e0f4b8a-0b3a-4c40-8ef0-40c44e8e2f0a",
    "submission_status": "submitted",
    "visibility": "private",
    "submitted_at": "2026-12-06T10:20:00Z"
  },
  "meta": {
    "request_id": "req_01JEXAMPLE"
  }
}
```

Rules:
- Reporter identity is derived from the JWT.
- Client cannot set `submission_status`, `visibility`, reviewer fields or verification state.
- Server validates content and applies abuse controls.
- Evidence is uploaded separately through an authorized upload intent.
- Creation writes an audit event and outbox event in the same transaction where possible.

### 9.2 Queue AI analysis

`POST /api/v1/reports/{report_id}/analysis-jobs`

Request:

```json
{
  "analysis_profile": "report_triage_v1"
}
```

Response: `202 Accepted`

```json
{
  "data": {
    "job_id": "a6e4e5f8-b9c5-4aab-97b1-0b8e5a2c0c11",
    "status": "queued"
  },
  "meta": {
    "request_id": "req_01JEXAMPLE"
  }
}
```

Rules:
- Verify the caller may request analysis for this report.
- Use an idempotency key or job deduplication strategy.
- AI output is not a verification decision.
- Do not expose raw prompts, private evidence or model chain-of-thought.

### 9.3 Submit quiz attempt

`POST /api/v1/awareness/attempts/{attempt_id}/submit`

Request:

```json
{
  "answers": [
    {
      "question_id": "3b8c4a61-ff45-47db-92e1-f16d98e8a1e0",
      "selected_option_id": "f2f34df4-bfc4-4c83-9a88-84e1e1cc73b1"
    }
  ]
}
```

Response: `200 OK`

```json
{
  "data": {
    "attempt_id": "d4d3e1aa-1c53-4d38-ae28-7e3c8d75cdd7",
    "correct_count": 4,
    "question_count": 5,
    "passed": true,
    "tokens_awarded": 10
  },
  "meta": {
    "request_id": "req_01JEXAMPLE"
  }
}
```

Rules:
- Token value is determined by server policy; the example value is illustrative.
- Verify attempt ownership, expiry and one-time submission state.
- Score answers server-side.
- Insert token ledger entry exactly once in the same transaction or via an idempotent outbox workflow.
- Do not accept `correct_count`, `passed` or `tokens_awarded` from the client.

### 9.4 Agent result envelope

`POST /api/v1/assurance/agent/results`

Transport:
- HTTPS.
- mTLS client certificate authentication.
- Agent identity mapped to an active registered agent record.
- Request signature or signed envelope verification according to the approved agent protocol.

Illustrative body:

```json
{
  "protocol_version": "1.0",
  "agent_id": "b8bd3c60-2d66-49a5-bd6e-52bca2e2c9c0",
  "assessment_run_id": "5e7c53c8-6d83-49a4-a8e1-3a5c6cb0c10d",
  "challenge_nonce": "base64url-random-challenge",
  "sequence_number": 7,
  "package_digest": "sha256:...",
  "result_digest": "sha256:...",
  "result_signature": "base64url-signature",
  "metrics": [
    {
      "metric_key": "detection_latency_ms",
      "value": 125
    }
  ]
}
```

Rules:
- This is a protocol sketch, not a final cryptographic wire format.
- Verify mTLS certificate chain, agent status, assessment scope and organization binding.
- Verify package digest and approved package signature.
- Verify challenge nonce, result signature, sequence and replay state.
- Enforce strict metric schema and numeric ranges.
- Reject unknown metric keys unless protocol version explicitly permits them.
- Record result digest and validation outcome.
- Do not accept source code, production database exports or customer data as a default result payload.
- A valid transport signature does not prove the detection result is correct; independent assessment review remains necessary.

## 10. Evidence upload API

Recommended flow:
1. Client asks FastAPI for an upload intent.
2. Backend authenticates user and authorizes report/disclosure access.
3. Backend creates a pending evidence metadata record and unique object path.
4. Backend returns a short-lived upload authorization mechanism supported by the chosen Supabase Storage flow.
5. Client uploads directly to private Storage.
6. Client calls completion endpoint.
7. Backend verifies object existence, size and expected metadata, computes/validates digest and initiates scanning.
8. Evidence becomes available only after the required scan and review policy passes.

Never accept arbitrary bucket names or object paths from the browser. The backend selects the bucket and path. Signed URLs must be short-lived and issued only after access checks.

## 11. Live simulation WebSocket API

### 11.1 Connection

Example route:

`wss://<host>/api/v1/organizations/{organization_id}/lab/runs/{run_id}/stream`

Authentication must be supported securely for the selected browser/client model. Avoid placing long-lived bearer tokens in query strings because URLs may be logged. Consider short-lived, single-use stream tickets created over authenticated HTTPS.

### 11.2 Event envelope

```json
{
  "event_id": "3e8a9b8c-6a37-45c6-88ef-c80e5df6a1b2",
  "simulation_run_id": "5e7c53c8-6d83-49a4-a8e1-3a5c6cb0c10d",
  "sequence_number": 42,
  "occurred_at": "2026-12-06T10:20:30Z",
  "event_type": "node_state_changed",
  "scenario_step_id": "step_04",
  "correlation_id": "corr_001",
  "related_node_ids": ["node_gateway", "node_detector"],
  "payload": {
    "node_id": "node_detector",
    "previous_state": "observing",
    "current_state": "alerted",
    "risk_level": "high"
  },
  "schema_version": "1.0"
}
```

All content is synthetic for a simulation. Do not expose real customer infrastructure topology unless explicitly authorized and required.

### 11.3 Replay and gap handling

- Client reconnects with `last_received_sequence`.
- Server verifies run access and returns/replays events from an authorized sequence.
- Client detects missing or out-of-order events.
- Client requests replay or a fresh state snapshot.
- Server sequence is authoritative.
- Duplicate event IDs are ignored safely by the client.
- Reconnection and replay are tested under interruption.
- Do not claim real-time delivery guarantees without measured service-level objectives.

## 12. Background jobs and outbox processing

Use asynchronous jobs for:
- AI analysis.
- Evidence scanning.
- Indicator extraction.
- Threat correlation.
- Notification delivery.
- Report export generation.
- Simulation execution.
- Assessment scoring calculation.
- Retention and reconciliation jobs.

Every job should include:
- Job ID.
- Job type and schema version.
- Actor/system origin.
- Tenant context if applicable.
- Correlation ID.
- Idempotency key.
- Attempt count.
- Creation/start/completion timestamps.
- Safe failure code.
- Retry policy and terminal/dead-letter state.

Do not retry permanent validation or authorization failures indefinitely. Avoid including secrets or full evidence payloads in queue messages; pass authorized references.

## 13. Audit and logging

Audit business events separately from diagnostic logs.

Audit examples:
- Report submitted or edited.
- Evidence uploaded, viewed, restricted or removed.
- Review decision made or appealed.
- Organization membership granted/revoked.
- Enterprise incident accessed or changed.
- Assessment scope approved.
- Agent enrolled, revoked or submitted results.
- Score/report generated.
- Publication consent granted or withdrawn.
- Certification approved, suspended or revoked.

Diagnostic logs:
- Request ID.
- Route and method.
- Response status.
- Duration.
- Safe actor identifier.
- Tenant identifier where permitted.
- Dependency latency.
- Error category.

Never log:
- Passwords, OTPs, access/refresh tokens.
- Supabase service-role keys.
- Private signing keys.
- Raw evidence.
- Full vulnerability details.
- Unredacted customer or financial data.
- Sensitive agent package contents.

## 14. Security requirements

- Enforce HTTPS in production.
- Configure CORS with explicit allowed origins; do not use wildcard origins with credentials.
- Use secure cookie/session strategy appropriate to deployment.
- Protect state-changing browser requests against CSRF where cookies are used.
- Validate request sizes and content types.
- Apply rate limits and abuse detection.
- Prevent mass assignment by using explicit DTOs.
- Prevent insecure direct object references with resource-level checks.
- Validate all tenant/resource relationships.
- Protect against SSRF: never fetch arbitrary user-provided URLs from backend workers without allowlists, egress controls and safe resolution.
- Protect against injection and unsafe deserialization.
- Use parameterized SQL.
- Verify signatures and replay protection for agent protocols.
- Keep secrets in managed secret storage.
- Use dependency scanning and pinned/reviewed dependencies.
- Keep administrative operations strongly authenticated and audited.
- Do not return internal exception details to clients.

## 15. OpenAPI contract governance

FastAPI-generated OpenAPI should be treated as a build artifact that is reviewed and version-controlled.

Required:
- Every endpoint has summary, description, tags and operation ID.
- Every request body has a named schema.
- Every response status has an explicit schema.
- Authentication requirements are accurate.
- Public and private DTOs are separate.
- Pagination and error schemas are reusable.
- Enums match database constraints and workflow states.
- Examples use fictional data.
- Agent protocol schemas are versioned separately.
- Breaking changes are detected in CI where feasible.

The earlier OpenAPI 3.1 baseline is incomplete. It must be expanded to cover all endpoints and fully typed schemas before being treated as the authoritative contract.

## 16. Testing strategy

### 16.1 Unit tests

Test:
- Domain state transitions.
- Permission evaluation.
- Tenant resolver.
- Report sanitization.
- Quiz scoring.
- Token award idempotency.
- Assessment metric validation.
- Score calculation snapshots.
- Certification eligibility.
- Agent signature/replay verification.
- Cursor encoding/validation.

### 16.2 API integration tests

Use a disposable test database and test identities. Verify:
- Authentication failures.
- Role and permission boundaries.
- Cross-user resource denial.
- Cross-tenant resource denial.
- State transition conflicts.
- Validation errors.
- Pagination correctness.
- Idempotency behavior.
- Rate-limit responses.
- Storage upload lifecycle.
- Outbox retry and duplicate delivery handling.

### 16.3 End-to-end tests

Critical journeys:
1. Register/login and create a profile.
2. Submit report and upload private evidence.
3. Reviewer inspects evidence and records a decision.
4. Approved sanitized threat appears publicly.
5. User reads awareness article, passes quiz and receives one token award.
6. User completes a public educational simulation.
7. Organization admin invites a member and grants scoped role.
8. Organization A cannot access Organization B's incident.
9. Enterprise simulation streams and replays events after reconnect.
10. Company requests assessment and receives private report.
11. Assessment that fails required criteria cannot be certified.
12. Organization without publication consent has no public score.
13. Public certification verification exposes only approved fields.
14. Agent replayed result is rejected.

### 16.4 Security tests

- Broken object-level authorization (BOLA/IDOR).
- Broken function-level authorization.
- Cross-tenant access.
- JWT issuer/audience/signature/expiry validation.
- CSRF where applicable.
- CORS misconfiguration.
- SSRF.
- Injection.
- Mass assignment.
- Upload content spoofing and oversized files.
- WebSocket authorization.
- Replay and duplicate submission.
- Secret leakage and log redaction.
- Rate-limit bypass.
- Privilege escalation and reviewer conflict-of-interest.

### 16.5 Performance tests

Set proposed targets only after defining pilot traffic. Measure p50/p95/p99 latency, throughput, error rates, DB pool saturation, worker queue delay and WebSocket fan-out. Do not label targets as achieved until tested.

## 17. API implementation repository layout

```text
backend/
  app/
    main.py
    core/
      config.py
      security.py
      errors.py
      logging.py
      rate_limits.py
    api/
      dependencies/
        authentication.py
        authorization.py
        tenant.py
      v1/
        router.py
        routes/
          me.py
          reports.py
          threats.py
          intelligence.py
          verification.py
          disclosures.py
          awareness.py
          lab.py
          organizations.py
          enterprise.py
          assurance.py
          certifications.py
          admin.py
    schemas/
      common.py
      reports.py
      threats.py
      awareness.py
      enterprise.py
      assurance.py
    domain/
      reports/
      intelligence/
      verification/
      awareness/
      lab/
      assurance/
    services/
    repositories/
    workers/
    integrations/
      supabase_storage.py
      ai_provider.py
      agent_protocol.py
    tests/
      unit/
      integration/
      security/
      e2e/
```

Keep frontend code JavaScript-only as already decided. The backend is Python; this does not change the frontend restriction.

## 18. Implementation milestones

### API-0 — Foundation
- Create FastAPI app.
- Configuration and secret loading.
- Request ID middleware.
- Structured error handling.
- Health/readiness endpoints.
- CI lint/test baseline.

### API-1 — Authentication and authorization
- JWT verification.
- Actor context.
- Permission catalogue.
- Organization membership resolver.
- Resource authorization tests.

### API-2 — Network MVP
- Report create/read.
- Evidence upload intent/completion.
- Public threat DTOs.
- Moderation routes.
- Audit and outbox.

### API-3 — Intelligence and Awareness
- Analysis jobs and result DTOs.
- Article and quiz endpoints.
- Server-side scoring and token ledger.
- Idempotency and abuse controls.

### API-4 — Lab and Enterprise
- Scenario/run APIs.
- Event replay and WebSocket stream.
- Organization incidents.
- Tenant isolation tests.

### API-5 — Assurance
- Assessment registration and scope approval.
- Agent identity/heartbeat/results protocol.
- Private reports and score snapshots.
- Human review and certification decisions.
- Public verification with consent.

### API-6 — Pilot hardening
- OpenAPI reconciliation.
- Rate limits and observability.
- Security review and penetration testing.
- Backup/recovery and incident runbooks.
- Pilot release gates.

## 19. Definition of done

An endpoint is not complete until:
- [ ] Request and response schemas are documented.
- [ ] Authentication behavior is explicit.
- [ ] Authorization and tenant scope are enforced server-side.
- [ ] State transitions are validated.
- [ ] Sensitive fields are excluded from responses.
- [ ] Error codes and status codes are consistent.
- [ ] Idempotency/concurrency behavior is defined where needed.
- [ ] Audit behavior is implemented for sensitive actions.
- [ ] Unit and integration tests pass.
- [ ] Negative authorization tests pass.
- [ ] OpenAPI output matches implementation.
- [ ] Logs and metrics do not leak secrets.
- [ ] Operational failure behavior is documented.

## 20. What You Must Do

### Phase A — Establish backend workspace
1. Create the `backend/` structure shown in this document.
2. Create and activate a Python virtual environment.
3. Install FastAPI, Uvicorn, Pydantic v2, HTTPX and Pytest using pinned, reviewed versions.
4. Add `.env.example` with variable names only.
5. Add linting, formatting and test commands to project documentation.
6. Do not commit `.env`, service-role keys, signing keys or real tokens.

**Expected output:** A minimal FastAPI application that starts locally and has a passing health endpoint test.

### Phase B — Build authentication before features
1. Configure Supabase Auth for the development environment.
2. Implement JWT verification using the configured issuer and key rotation strategy.
3. Build the actor context.
4. Load current account status and memberships from the database.
5. Implement permission and tenant dependencies.
6. Write tests for anonymous, expired, invalid and valid tokens.
7. Write cross-user and cross-tenant denial tests.

**Expected output:** An authenticated API foundation with proven authorization boundaries.

### Phase C — Implement one vertical slice
Start with report creation:
1. Define `ReportCreate` and `ReportRead` schemas.
2. Implement `POST /api/v1/reports`.
3. Derive reporter identity from the verified actor context.
4. Apply validation and rate limiting.
5. Persist the report.
6. Write audit and outbox records.
7. Add tests for valid submission, invalid fields, duplicate retry and unauthorized access.
8. Confirm the endpoint's OpenAPI schema.

**Expected output:** One end-to-end report flow, not a collection of empty route stubs.

### Phase D — Evidence and moderation
1. Implement upload intent and completion.
2. Enforce private Storage access.
3. Add scanning/quarantine state.
4. Implement reviewer queue and decision routes.
5. Add separation-of-duties checks.
6. Test private evidence and cross-user access denial.

**Expected output:** A report-to-review workflow with controlled evidence access.

### Phase E — Expand by module
Implement Awareness, Intelligence, Lab, Enterprise and Assurance in dependency order. For each endpoint, finish DTOs, authorization, state validation, audit, tests and OpenAPI before moving to the next slice.

**Expected output:** Traceable, tested vertical slices instead of disconnected API placeholders.

### Phase F — Release readiness
1. Generate and review complete OpenAPI.
2. Run the full test suite.
3. Run security tests and dependency scans.
4. Load-test the pilot workload.
5. Verify logs and monitoring.
6. Test database and Storage recovery.
7. Complete independent security review.
8. Record unresolved risks and obtain explicit pilot approval.

**Expected output:** A documented pilot release candidate with evidence for each gate.

### Immediate first task

Build the FastAPI skeleton and JWT/actor-context layer first. Do not begin with all business endpoints. Prove authentication, permission checks and cross-tenant denial before exposing private data.

## 21. Open decisions

- Final database access library and repository pattern.
- Exact Supabase JWT verification/key-rotation configuration for the selected project.
- Browser authentication/session transport and CSRF strategy.
- API gateway and rate-limiting infrastructure.
- Upload intent implementation details for Supabase Storage.
- Agent cryptographic envelope format, canonicalization and signature algorithm.
- Agent certificate authority and revocation integration.
- WebSocket stream-ticket mechanism.
- Exact API pagination cursor format.
- Public threat and incident response DTOs.
- Formal API deprecation policy.
- Pilot traffic and latency objectives.
- Whether a dedicated job broker is required at first pilot.

## 22. Status and limitations

**Status: Draft API implementation specification v1.0.**

This document has not been implemented in FastAPI. No endpoint, JWT validation flow, tenant authorization, OpenAPI completeness check, integration test, load test, penetration test or agent protocol has been executed or validated. JSON and Python examples are illustrative and must be aligned with the actual schema and selected library versions.

Do not treat the route catalogue as a complete executable OpenAPI contract. Do not claim production security or readiness until the implementation and tests provide evidence.

---

**Next:** Document 15 — AI/ML Intelligence Architecture and Evaluation Specification, covering ingestion, normalization, classification, deduplication, correlation, model evaluation, human review, safety boundaries and deployment.
