# V**SURAKSHA** — System Architecture Document

**Document ID:** VS-ARCH-001  
**Version:** 1.0  
**Status:** Proposed architecture baseline  
**Related document:** VS-PRD-001  
**Architecture style:** Modular monolith with supporting services  
**Initial deployment:** Controlled pilot  
**Development team:** Solo developer  
**Frontend language:** JavaScript only — no TypeScript

---

# 1. Executive Summary

V**SURAKSHA** will use a modular monolithic architecture for its initial implementation.

The architecture separates product responsibilities into clearly defined modules while keeping deployment and operational complexity manageable for a solo developer.

The platform consists of:

1. Web frontend.
2. API and application backend.
3. Authentication and authorization.
4. Threat intelligence services.
5. Verification and moderation.
6. Awareness and rewards.
7. Educational and enterprise simulation.
8. Enterprise workspace.
9. Independent assessment and certification.
10. Data storage and infrastructure.
11. Company-hosted assessment agent.

The backend is the authoritative location for business rules, authorization and data validation. The frontend is responsible for presentation and user interaction.

The platform will use PostgreSQL as its primary relational database and Supabase Storage for evidence files.

# 2. Architecture Objectives

The architecture must:

- Support all seven product modules.
- Preserve clear module boundaries.
- Protect public, private and enterprise information.
- Support AI-assisted processing.
- Support human review and approval.
- Provide reliable audit trails.
- Support a controlled pilot.
- Remain manageable by one developer.
- Allow future scaling without premature microservices.
- Support a separately deployed company-hosted assessment agent.

# 3. Architecture Principles

## 3.1 Modular monolith first

A modular monolith is the preferred initial design.

Reasons:

- Simpler deployment.
- Lower infrastructure overhead.
- Easier debugging.
- Fewer network boundaries.
- Easier transaction management.
- More practical for a solo developer.

Each module must still have defined responsibilities and controlled dependencies.

Do not create a separate microservice for every feature.

## 3.2 Backend is authoritative

FastAPI is responsible for:

- Business rules.
- Input validation.
- Authorization.
- Tenant isolation checks.
- Workflow transitions.
- Database operations.
- AI orchestration.
- Audit recording.
- Reward calculations.
- Assessment calculations.
- Certification workflow enforcement.

The frontend must never be trusted to enforce security or eligibility rules.

## 3.3 Explicit trust boundaries

Public users, enterprise organizations, platform administrators, AI services and assessment agents have different trust levels.

Every boundary must have authentication, authorization and data validation appropriate to its risk.

## 3.4 Evidence and provenance

Important intelligence findings must retain references to their sources, analysis and review history.

## 3.5 Privacy by default

Enterprise results, private vulnerability disclosures and evidence files remain private unless an authorized publication process explicitly permits disclosure.

# 4. High-Level System Architecture

```mermaid
flowchart TB
    U[Public Users]
    E[Enterprise Users]
    M[Moderators and Analysts]
    A[Assessment Reviewers]

    FE[Next.js Frontend - JavaScript]
    API[FastAPI Application Backend]

    AUTH[Supabase Auth]
    RBAC[Authorization and Tenant Isolation]

    NETWORK[Suraksha Network]
    INTEL[Suraksha Intelligence]
    VERIFY[Suraksha Verification]
    AWARE[Suraksha Awareness]
    LAB[Suraksha Lab]
    ENT[Suraksha Enterprise]
    ASSURE[Suraksha Assurance]

    AI[AI and ML Services]
    WORKER[Background Workers]
    DB[(PostgreSQL)]
    STORAGE[(Supabase Storage)]
    AUDIT[Audit and Outbox]

    AGENT[Company-Hosted Assessment Agent]
    SCENARIO[Signed Synthetic Scenario Packages]

    U --> FE
    E --> FE
    M --> FE
    A --> FE

    FE --> API
    API --> AUTH
    API --> RBAC

    API --> NETWORK
    API --> INTEL
    API --> VERIFY
    API --> AWARE
    API --> LAB
    API --> ENT
    API --> ASSURE

    INTEL --> AI
    INTEL --> WORKER
    VERIFY --> WORKER
    AWARE --> WORKER

    NETWORK --> DB
    INTEL --> DB
    VERIFY --> DB
    AWARE --> DB
    LAB --> DB
    ENT --> DB
    ASSURE --> DB

    NETWORK --> STORAGE
    VERIFY --> STORAGE

    API --> AUDIT
    AUDIT --> DB

    ASSURE --> SCENARIO
    SCENARIO --> AGENT
    AGENT --> ASSURE
```

This is a logical architecture diagram. It does not represent a deployed or tested system.

# 5. Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js | Web application |
| UI | React | Components and interactions |
| Language | JavaScript ES6+ | Frontend development |
| Styling | Tailwind CSS | Responsive interface |
| Backend | Python + FastAPI | APIs and business logic |
| Database | PostgreSQL | Persistent relational data |
| Authentication | Supabase Auth | User authentication |
| Evidence | Supabase Storage | Private evidence objects |
| Validation | Pydantic | Backend request validation |
| Frontend validation | Zod | JavaScript runtime schemas |
| AI | Python ML libraries and approved LLM APIs | Classification and analysis |
| Background tasks | Worker process | Asynchronous operations |
| Cache/queue | Redis when justified | Temporary coordination and queues |
| Charts | Recharts | Analytics and dashboards |
| Version control | Git and GitHub | Source management |
| Containers | Podman Desktop | Local container environment |
| Testing | Pytest, Vitest/Jest, Playwright | Automated testing |
| Monitoring | Sentry and OpenTelemetry | Errors and observability |

**Frontend restriction:** All frontend application files must use `.js` or `.jsx`. Do not use `.ts` or `.tsx`.

# 6. Frontend Architecture

## 6.1 Responsibilities

The frontend handles:

- Rendering pages.
- Forms and user input.
- Navigation.
- Responsive layouts.
- Charts and dashboards.
- Authentication interface.
- User feedback.
- API communication.

It does not own authoritative business logic.

## 6.2 Proposed structure

```text
frontend/
├── app/
│   ├── page.js
│   ├── layout.js
│   ├── login/
│   ├── register/
│   ├── network/
│   ├── report/
│   ├── intelligence/
│   ├── awareness/
│   ├── lab/
│   ├── enterprise/
│   ├── assurance/
│   └── dashboard/
│
├── components/
│   ├── common/
│   ├── navigation/
│   ├── forms/
│   ├── charts/
│   ├── threat/
│   ├── awareness/
│   └── enterprise/
│
├── features/
│   ├── authentication/
│   ├── reports/
│   ├── intelligence/
│   ├── verification/
│   ├── awareness/
│   ├── lab/
│   ├── enterprise/
│   └── assurance/
│
├── services/
│   └── api.js
│
├── hooks/
├── lib/
├── styles/
└── public/
```

The exact Next.js routing structure can be refined when implementation begins.

## 6.3 Frontend rules

1. Use reusable components.
2. Keep API calls in service modules.
3. Validate user input before submission.
4. Never store service-role secrets in frontend code.
5. Never trust frontend-supplied role or organization identifiers.
6. Use loading, empty and error states.
7. Make private pages depend on backend authorization.
8. Use accessible forms and navigation.
9. Keep the initial visual identity light.
10. Do not duplicate backend business rules in frontend components.

# 7. Backend Architecture

## 7.1 Responsibilities

FastAPI is the primary application API.

It is responsible for:

- Authentication token validation.
- Authorization.
- Tenant membership checks.
- Input validation.
- Domain logic.
- Workflow transitions.
- Database persistence.
- Evidence authorization.
- AI task orchestration.
- Audit events.
- Background job scheduling.
- Assessment calculations.
- Certification workflow enforcement.

## 7.2 Proposed structure

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── database.py
│   │   └── exceptions.py
│   │
│   ├── api/
│   │   ├── dependencies.py
│   │   └── v1/
│   │
│   ├── modules/
│   │   ├── identity/
│   │   ├── network/
│   │   ├── intelligence/
│   │   ├── verification/
│   │   ├── disclosure/
│   │   ├── awareness/
│   │   ├── lab/
│   │   ├── enterprise/
│   │   └── assurance/
│   │
│   ├── services/
│   ├── repositories/
│   ├── workers/
│   ├── schemas/
│   └── audit/
│
├── migrations/
├── tests/
├── requirements.txt
└── README.md
```

## 7.3 Module boundaries

| Module | Owns |
|---|---|
| Identity | Profiles, roles and permissions |
| Network | Reports, threats, incidents and campaigns |
| Intelligence | AI jobs, indicators and correlations |
| Verification | Review cases, decisions and appeals |
| Disclosure | Private vulnerability disclosure |
| Awareness | Articles, quizzes and rewards |
| Lab | Scenarios and simulation results |
| Enterprise | Organizations and private workspaces |
| Assurance | Assessments, scores and certifications |
| Audit | Security-relevant activity records |

A module should not directly modify another module's internal tables without an explicitly defined application-level contract.

# 8. Authentication and Authorization

## 8.1 Authentication

Supabase Auth is the selected identity provider.

The expected flow:

1. User registers or signs in.
2. Supabase Auth authenticates the user.
3. The client obtains an access token.
4. The frontend sends the token to FastAPI.
5. FastAPI validates the token.
6. FastAPI loads authoritative roles and memberships.
7. FastAPI authorizes the requested operation.
8. The operation is performed if permitted.

## 8.2 Token validation

FastAPI must validate:

- Token signature.
- Issuer.
- Audience.
- Expiration.
- Subject.
- Relevant token claims.

Do not trust client-supplied roles or organization memberships.

## 8.3 Authorization model

Use a combination of:

- Role-based access control.
- Resource-level authorization.
- Organization membership checks.
- Tenant isolation.
- Explicit workflow permissions.

Example:

A fintech analyst can access authorized records belonging to their organization but cannot read another organization's private assessment results.

## 8.4 Service-role credentials

Supabase service-role credentials are privileged secrets.

Rules:

- Never expose them in frontend JavaScript.
- Keep them in server-side secret management.
- Restrict access to required backend components.
- Perform explicit application-level authorization.
- Log privileged operations.
- Rotate credentials when necessary.

A privileged backend connection can bypass Row Level Security. RLS must not be treated as a replacement for backend authorization.

# 9. Data Architecture

## 9.1 Primary database

PostgreSQL is the source of truth for structured application data.

Supabase provides the managed PostgreSQL platform.

The database will use logically separated schemas:

```text
identity
network
intelligence
verification
disclosure
awareness
lab
enterprise
assurance
audit
shared
```

## 9.2 Evidence storage

Supabase Storage is the selected evidence storage system.

Evidence metadata is stored in PostgreSQL. The actual file bytes are stored in private Storage buckets.

The metadata record should contain:

- Evidence identifier.
- Owner or submitting user.
- Related report or disclosure.
- Storage bucket.
- Object path.
- File size.
- MIME type.
- Cryptographic hash.
- Upload status.
- Review status.
- Creation timestamp.

Never treat an object path as proof of authorization.

## 9.3 Storage workflow

1. User requests an upload.
2. Backend checks authorization.
3. Backend creates an upload authorization or controlled upload path.
4. File is uploaded to a private bucket.
5. Backend verifies metadata and upload status.
6. File is scanned and validated.
7. Evidence metadata is finalized.
8. Authorized reviewers receive access.

The database and Storage systems do not provide one shared atomic transaction. Upload workflows therefore need cleanup and reconciliation for incomplete uploads.

## 9.4 Threat Intelligence Record

The Threat Intelligence Record is the central linking concept.

Example:

```text
Threat: VS-000001
    |
    ├── Reports
    ├── Incidents
    ├── Indicators
    ├── AI Analysis
    ├── Review Decisions
    ├── Campaign
    ├── Awareness Article
    ├── Quiz
    ├── Educational Simulation
    ├── Enterprise Scenario
    └── Assessment Findings
```

The linked records retain their own ownership and authorization rules.

# 10. AI and Background Processing

## 10.1 AI service responsibilities

The AI layer provides:

- Classification.
- Summarization.
- Similarity matching.
- Duplicate detection.
- Indicator extraction.
- Campaign correlation.
- Trend analysis.
- Recommendations.

## 10.2 AI pipeline

```mermaid
flowchart TD
    R[New Report or Authorized Source]
    N[Normalize and Validate]
    X[Extract Relevant Information]
    C[Classify Threat]
    D[Detect Duplicates]
    G[Correlate Related Records]
    S[Estimate Severity and Confidence]
    H[Human Review]
    P[Approved Publication or Private Distribution]

    R --> N --> X --> C --> D --> G --> S --> H --> P
```

## 10.3 Background jobs

Long-running work should not block normal API requests.

Examples:

- AI analysis.
- Document processing.
- Evidence scanning.
- Similarity searches.
- Leaderboard calculation.
- Notifications.
- Assessment report generation.

For the pilot, begin with a simple worker architecture. Add Redis only when the chosen queue implementation requires it.

A background job must be retryable and idempotent where possible.

## 10.4 AI security

- Treat uploaded files and reports as untrusted input.
- Protect against prompt injection.
- Do not allow AI output to directly execute privileged actions.
- Record model and prompt versions where necessary.
- Preserve source provenance.
- Require human review for consequential decisions.
- Avoid unnecessary transmission of sensitive evidence to external AI providers.

# 11. Assessment Agent Architecture

## 11.1 Selected transport direction

The initial design selects:

**Option A — authenticated outbound connection using mutual TLS.**

Fallback:

**Option B — offline signed assessment packages.**

## 11.2 Logical architecture

```mermaid
flowchart LR
    VS[V SURAKSHA Assurance]
    PKG[Approved Signed Scenario Package]
    ORG[Company Controlled Environment]
    AGENT[Assessment Agent]
    DETECT[Authorized Detection Component]
    RESULT[Minimal Approved Results]

    VS --> PKG
    PKG --> ORG
    ORG --> AGENT
    AGENT --> DETECT
    DETECT --> AGENT
    AGENT --> RESULT
    RESULT --> VS
```

## 11.3 Agent security requirements

1. Agent initiates outbound connections only.
2. Agent has an individual identity.
3. mTLS is used for authenticated communication.
4. Assessment packages are digitally signed.
5. Package signatures are verified before execution.
6. Only approved, versioned synthetic scenarios are accepted.
7. Agent uses least-privilege permissions.
8. Network destinations are restricted.
9. Filesystem access is restricted.
10. Only explicitly approved results are returned.
11. Result integrity is protected.
12. Replay protection uses nonces, identifiers and expiry.
13. Credential revocation and deactivation are supported.
14. Local and server-side audit events are maintained.
15. Updates are authenticated and integrity-checked.

The agent must not become a remote administration route into the organization's production environment.

## 11.4 Agent fallback

Offline packages should:

- Be digitally signed.
- Have an explicit version.
- Include a defined scope.
- Have an expiry or validity policy.
- Include scenario identifiers.
- Produce integrity-protected result records.
- Be submitted through an approved authenticated process.

## 11.5 Important limitation

mTLS proves the identity of the communicating endpoint under the configured trust model. It does not prove that the assessment result is truthful or that the local execution environment has not been compromised.

Result validation and independent review remain necessary.

# 12. V-SEC Assessment and Certification Architecture

## 12.1 Assessment components

- Assessment profiles.
- Versioned methodologies.
- Assessment criteria.
- Scenario packages.
- Agent identities.
- Assessment runs.
- Metrics.
- Score snapshots.
- Reports.
- Reviewer decisions.
- Certification records.
- Publication consent.

## 12.2 Score calculation

The score engine calculates performance from reproducible test results and versioned criteria.

Industry-specific assessment profiles are required.

The score must record:

- Methodology version.
- Assessment scope.
- Product version.
- Scenario suite.
- Metric values.
- Weighting configuration.
- Calculation version.
- Result timestamp.

## 12.3 Certification authority

The assessment engine can recommend certification eligibility.

Final certification requires the authorized assessment team and independent expert review.

## 12.4 Publication

Scores remain private by default.

A publication consent record must explicitly identify what information may be disclosed.

The public verification endpoint must reveal only approved certification information.

# 13. End-to-End Data Flows

## 13.1 Public reporting

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant API
    participant DB
    participant AI
    participant Reviewer

    User->>Frontend: Submit report
    Frontend->>API: Authenticated request
    API->>API: Validate and authorize
    API->>DB: Save report
    API->>DB: Create audit event
    API-->>Frontend: Submission confirmation
    API->>AI: Schedule analysis
    AI->>DB: Save analysis result
    Reviewer->>API: Open review case
    API->>DB: Save human decision
```

## 13.2 Awareness quiz

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant API
    participant DB

    User->>Frontend: Open article
    Frontend->>API: Request article
    API->>DB: Read published article
    API-->>Frontend: Article content
    User->>Frontend: Start quiz
    Frontend->>API: Request quiz
    API->>DB: Load eligible questions
    API-->>Frontend: Quiz without answer key
    User->>Frontend: Submit answers
    Frontend->>API: Submit attempt
    API->>API: Evaluate answers
    API->>DB: Save attempt and token ledger
    API-->>Frontend: Result and explanations
```

## 13.3 Enterprise assessment

```mermaid
sequenceDiagram
    participant Company
    participant Agent
    participant Assurance
    participant Reviewer

    Company->>Assurance: Register assessment
    Assurance->>Company: Provide approved package
    Company->>Agent: Deploy in controlled environment
    Agent->>Agent: Verify package and scope
    Agent->>Agent: Execute authorized synthetic tests
    Agent->>Assurance: Return approved results
    Assurance->>Assurance: Validate results and calculate metrics
    Assurance->>Reviewer: Submit assessment for review
    Reviewer->>Assurance: Approve or request remediation
    Assurance->>Company: Deliver confidential report
```

# 14. API Architecture

FastAPI provides versioned REST endpoints.

Initial API prefix:

`/api/v1`

Example endpoint groups:

```text
/api/v1/auth
/api/v1/reports
/api/v1/threats
/api/v1/incidents
/api/v1/intelligence
/api/v1/verification
/api/v1/disclosures
/api/v1/awareness
/api/v1/lab
/api/v1/organizations
/api/v1/enterprise
/api/v1/assessments
/api/v1/certifications
/api/v1/audit
```

Rules:

- Validate request bodies.
- Use consistent response structures.
- Use cursor pagination for growing feeds.
- Apply authorization to every protected resource.
- Use idempotency keys for sensitive retryable operations.
- Rate-limit abuse-prone endpoints.
- Record security-relevant actions.
- Do not expose internal database errors.

# 15. Deployment Architecture

## 15.1 Pilot deployment

A practical starting arrangement:

- Frontend deployed to a managed Next.js hosting platform.
- FastAPI deployed to a suitable managed application host.
- PostgreSQL and Supabase Auth managed through Supabase.
- Supabase Storage for private evidence.
- Worker process deployed separately from the API process.
- AI provider integration through server-side services.
- GitHub Actions for automated checks and deployments.

The assessment agent is deployed separately inside each participating organization's approved environment.

## 15.2 Environment separation

Maintain separate environments:

- Local development.
- Testing/staging.
- Pilot/production.

Never use production customer evidence as casual development test data.

Secrets, databases, Storage buckets and authentication configuration must be environment-specific.

## 15.3 Local Windows development

Recommended tools:

- Windows.
- WSL 2.
- VS Code.
- Git.
- Node.js LTS.
- Python.
- Podman Desktop.
- PostgreSQL client tools.
- API testing tool.

Use Podman Desktop rather than assuming Docker Desktop is installed.

# 16. Observability and Audit

The platform must record:

- Authentication events.
- Authorization failures.
- Report submission.
- Evidence upload and access.
- Review decisions.
- Corrections and appeals.
- Enterprise membership changes.
- Assessment execution.
- Score generation.
- Publication consent changes.
- Certification decisions.
- Administrative actions.

Audit events should include actor, action, resource, timestamp, outcome and relevant correlation identifier.

Avoid storing passwords, access tokens, private keys or unnecessary sensitive evidence inside audit records.

Application-level append-only permissions are useful, but they do not guarantee absolute immutability against privileged compromise. Stronger tamper-evidence and independent backup controls should be evaluated.

# 17. Reliability and Recovery

The architecture should include:

- Database backups.
- Recovery testing.
- Storage lifecycle management.
- Retryable background jobs.
- Idempotency controls.
- Error monitoring.
- Health checks.
- Graceful handling of unavailable AI services.
- Rate limits.
- Operational alerts.

AI unavailability must not prevent users from submitting legitimate reports. Reports can remain queued for later analysis.

# 18. Scalability Strategy

## Initial stage

- Modular monolith.
- Managed PostgreSQL.
- Supabase Storage.
- Simple background worker.
- Basic indexes.
- Controlled pilot capacity.

## Growth stage

Consider:
- Redis-backed queues.
- Advanced search using OpenSearch.
- Graph relationships using a graph database if justified.
- Dedicated AI inference services.
- More granular deployment boundaries.
- Centralized secrets management.
- Infrastructure as code.
- Prometheus and Grafana.

Do not adopt these technologies simply because they are popular. Introduce them when the workload or operational requirements justify the complexity.

# 19. Architecture Decision Records

| ID | Decision | Status |
|---|---|---|
| ADR-001 | Modular monolith initially | Selected |
| ADR-002 | JavaScript-only frontend | Selected |
| ADR-003 | FastAPI backend | Selected |
| ADR-004 | PostgreSQL as source of truth | Selected |
| ADR-005 | Supabase Auth | Selected |
| ADR-006 | Supabase Storage for evidence | Selected |
| ADR-007 | Controlled pilot launch | Selected |
| ADR-008 | Light visual identity | Selected |
| ADR-009 | Company-hosted assessment agent | Selected |
| ADR-010 | mTLS outbound transport, offline signed fallback | Selected direction |
| ADR-011 | AI assists; humans approve consequential decisions | Selected |
| ADR-012 | Private assessment scores by default | Selected |
| ADR-013 | Certification requires formal approval | Selected |

A selected architecture decision is not the same as an implemented or security-tested feature.

# 20. Architecture Risks

| Risk | Mitigation |
|---|---|
| Solo developer overload | Modular scope and staged delivery |
| Excessive coupling | Explicit module contracts |
| Tenant data leakage | RLS plus backend authorization and tests |
| Evidence exposure | Private Storage and controlled access |
| AI errors | Human review and provenance |
| Agent compromise | Least privilege and isolation |
| Certification conflicts | Independent reviewers and separation of duties |
| Premature scaling | Modular monolith |
| Data inconsistency | Transactions, constraints and outbox patterns |
| Background job duplication | Idempotency and retry controls |

# 21. Architecture Acceptance Criteria

Before implementation is considered ready:

- Module responsibilities are defined.
- Module dependencies are understood.
- Data ownership is clear.
- Trust boundaries are documented.
- Authentication and authorization flow is defined.
- Tenant isolation strategy is defined.
- Evidence storage workflow is defined.
- AI processing boundaries are defined.
- Assessment agent transport direction is documented.
- Score and certification responsibilities are separated.
- Deployment environments are defined.
- Monitoring and recovery requirements are identified.

These criteria validate the completeness of the architecture plan, not the implementation itself.

# 22. What You Must Do

## Actions

1. Create `docs/02-system-architecture.md`.
2. Copy this complete document.
3. Save it using `Ctrl + S`.
4. Confirm the file appears in the `docs` folder.
5. Do not create backend code yet.

## Expected folder

```text
V-SURAKSHA/
└── docs/
    ├── 01-product-requirements.md
    └── 02-system-architecture.md
```

## Completion checklist

- [ ] Architecture document created.
- [ ] Complete content pasted.
- [ ] Mermaid diagrams retained.
- [ ] File saved.
- [ ] PRD and architecture documents are both present.

# 23. Document Control

**Document:** System Architecture Document  
**ID:** VS-ARCH-001  
**Version:** 1.0  
**Status:** Proposed architecture baseline  
**Next document:** API Contract Specification

This document describes the intended architecture. No application deployment, integration test, penetration test or production security review is claimed.