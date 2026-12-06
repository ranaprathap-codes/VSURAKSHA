# V**SURAKSHA**
## Document 08 — Technical Stack, Development Environment and Repository Engineering Specification

**Document ID:** VS-DOC-008  
**Version:** 1.1  
**Status:** Proposed engineering baseline — pending installation, implementation and validation  
**Product:** V**SURAKSHA** — Intelligence. Collaboration. Protection.  
**Development model:** Solo developer initially  
**Launch strategy:** Controlled pilot  
**Initial audience:** Public users and enterprise/fintech organizations  
**Visual identity:** Premium, modern, immersive 3D experience with a light-theme foundation  
**Evidence storage:** Supabase Storage  
**Frontend restriction:** JavaScript only; no TypeScript

---

# 1. Purpose

This document defines the development stack, local environment, repository structure, engineering conventions, testing strategy and implementation workflow for V**SURAKSHA**.

It incorporates the approved visual direction:
- Premium, modern 3D website.
- Connectivity and seamless transitions as core experience principles.
- Interactive India map as a signature visualization.
- Live simulation canvas with real-time tracking of synthetic network nodes and events.
- Light-theme foundation with dimensional elements, polished motion and carefully controlled color.

This is a proposed engineering specification. It does not claim that tools have been installed, software implemented, tests passed or security reviews completed.

# 2. Confirmed decisions

| Decision | Baseline |
|---|---|
| Initial audience | Public users and enterprise/fintech organizations |
| Launch | Controlled pilot |
| Initial team | Solo developer |
| Evidence storage | Supabase Storage |
| Theme | Light |
| Visual experience | Premium 3D, interactive and motion-rich |
| Geographic visualization | Interactive India map |
| Simulation experience | Live event visualization and node tracking |
| Frontend | JavaScript only; no `.ts` or `.tsx` |
| Architecture | Modular monolith initially |
| Assessment-agent transport | Authenticated outbound mTLS; offline signed packages as fallback |

# 3. Technology stack

## 3.1 Baseline

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | Next.js + React | Application and UI |
| Language | JavaScript ES6+ / JSX | Frontend implementation |
| Styling | Tailwind CSS | Responsive design system |
| Runtime validation | Zod | Validate untrusted frontend data |
| Documentation | JSDoc | JavaScript contracts |
| Backend | Python + FastAPI | APIs and application logic |
| Backend validation | Pydantic | Request/response validation |
| Database | PostgreSQL via Supabase | Relational persistence |
| Authentication | Supabase Auth | Identity |
| Evidence | Supabase Storage | Private file storage |
| AI/ML | Python ecosystem | Classification and correlation |
| Background jobs | Redis + Celery or RQ, when justified | Deferred processing |
| Live delivery | FastAPI WebSockets initially | Simulation event updates |
| 3D rendering | Three.js + React Three Fiber | 3D scenes and topology |
| 3D helpers | Drei | React Three Fiber utilities |
| UI animation | Framer Motion | Interface transitions |
| Advanced animation | GSAP, selectively | Complex timelines |
| Charts | Recharts | Standard analytics |
| Version control | Git + GitHub | Source management |
| Containers | Podman Desktop | Local services |
| Linux environment | WSL 2 | Windows development |
| Editor | Visual Studio Code | Development |
| Frontend tests | Vitest | Unit/component tests |
| Browser tests | Playwright | End-to-end tests |
| Backend tests | Pytest | API/service tests |
| Error monitoring | Sentry | Error monitoring |
| Observability | OpenTelemetry | Tracing and instrumentation |
| CI/CD | GitHub Actions | Automated checks and deployment workflows |

Choose supported stable/LTS versions at implementation time. Record exact installed versions and lock dependencies. This document does not imply any version is already installed.

## 3.2 Excluded from the initial baseline

- TypeScript and `.ts`/`.tsx` files.
- Kubernetes for the first pilot.
- Microservices as the initial architecture.
- Multiple databases without demonstrated need.
- Public evidence-file storage.
- Unrestricted production access for the assessment agent.
- Premature distributed event infrastructure.
- 3D effects on every interface element.
- Browser-generated simulation results treated as authoritative findings.

# 4. Development environment

## 4.1 Primary environment

Use **Windows + WSL 2 + Podman Desktop + VS Code + Git**.

Use Windows for desktop work and WSL 2 for a consistent Linux development environment. Keep the active repository inside the WSL filesystem.

Recommended location:

```bash
~/projects/vsuraksha
```

Avoid maintaining multiple active copies of the same repository across Windows and WSL.

## 4.2 Installation checklist

Install and verify:
1. Windows updates and virtualization support.
2. WSL 2 and a supported Linux distribution.
3. Podman Desktop and Podman CLI.
4. Visual Studio Code and its WSL extension.
5. Git.
6. Node.js supported LTS release.
7. Python supported stable release.
8. PostgreSQL command-line utilities when needed.
9. Postman or an equivalent API client.
10. A modern browser for UI and accessibility testing.

## 4.3 Verification commands

PowerShell:

```powershell
wsl --update
wsl --status
wsl --version
podman --version
podman machine list
podman machine start
podman info
podman run --rm hello-world
```

WSL/Linux terminal:

```bash
git --version
node --version
npm --version
python --version
```

Record actual outputs in `docs/environment-versions.md`.

**Acceptance criteria:** WSL starts, Podman runs a test container, development tools report usable versions, VS Code opens the WSL repository, and the environment can be reconstructed from written instructions.

# 5. Repository structure

Use one Git repository initially so frontend, backend, infrastructure and documentation changes remain coordinated.

```text
vsuraksha/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   ├── hooks/
│   ├── lib/
│   ├── services/
│   ├── styles/
│   ├── public/
│   ├── tests/
│   ├── package.json
│   ├── jsconfig.json
│   └── eslint.config.js
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── modules/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── models/
│   │   ├── integrations/
│   │   └── workers/
│   ├── tests/
│   ├── migrations/
│   ├── scripts/
│   └── pyproject.toml
├── infrastructure/
│   ├── containers/
│   ├── scripts/
│   └── deployment/
├── database/
│   ├── migrations/
│   ├── seeds/
│   ├── policies/
│   └── tests/
├── assessment-agent/
│   ├── agent/
│   ├── protocols/
│   ├── tests/
│   └── docs/
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── database/
│   ├── security/
│   ├── requirements/
│   ├── decisions/
│   └── environment-versions.md
├── .github/workflows/
├── .gitignore
├── .editorconfig
├── .prettierrc.json
├── README.md
├── SECURITY.md
├── CONTRIBUTING.md
└── compose.yaml
```

Create directories as implementation begins; empty folders do not constitute implementation.

## 5.1 Frontend responsibilities

| Directory | Responsibility |
|---|---|
| `app/` | Next.js routes, layouts and pages |
| `components/` | Shared UI components |
| `features/` | Product-module features |
| `hooks/` | Reusable React hooks |
| `lib/` | Shared utilities and configuration |
| `services/` | API clients and integrations |
| `styles/` | Global styles and design tokens |
| `public/` | Public, non-sensitive assets |
| `tests/` | Test support and fixtures |

Organize features by Network, Intelligence, Verification, Awareness, Lab, Enterprise and Assurance. Keep business workflows out of large page components.

## 5.2 Backend responsibilities

| Directory | Responsibility |
|---|---|
| `api/` | HTTP routes and dependency wiring |
| `core/` | Configuration, security and logging |
| `modules/` | Domain-specific logic |
| `services/` | Application workflows |
| `repositories/` | Database access boundaries |
| `schemas/` | Pydantic schemas |
| `models/` | Persistence models |
| `integrations/` | Supabase, AI and external services |
| `workers/` | Background jobs |

Modules should own their business rules and expose controlled interfaces. Avoid circular imports and database access directly from route handlers.

# 6. Frontend engineering standards

## 6.1 JavaScript-only rule

Use Next.js, React, JavaScript ES6+, JSX, Tailwind CSS, JSDoc and Zod.

Prohibited:
- `.ts` and `.tsx` files.
- TypeScript-only syntax.
- TypeScript component implementations.
- TypeScript compiler configuration.

Use `.js` and `.jsx`.

## 6.2 Quality controls

Because TypeScript is excluded, compensate with:
1. ESLint.
2. Prettier.
3. JSDoc for public functions and complex structures.
4. Zod for runtime validation.
5. Clear function contracts.
6. Focused components.
7. Tests for critical calculations and state transitions.

Example:

```jsx
/**
 * @param {{
 *   status: "submitted" | "under_review" | "verified" | "rejected"
 * }} props
 */
export default function VerificationStatus({ status }) {
  return <span>{status.replaceAll("_", " ")}</span>;
}
```

Example runtime validation:

```javascript
import { z } from "zod";

export const reportSchema = z.object({
  title: z.string().min(5).max(200),
  description: z.string().min(20),
  category: z.string().min(1),
});

export function validateReport(payload) {
  return reportSchema.safeParse(payload);
}
```

Client-side validation never replaces backend validation or authorization.

## 6.3 Frontend rules

- Pages coordinate features; they do not own entire business workflows.
- API calls belong in service modules.
- Secrets must never enter browser bundles.
- Never trust client-supplied roles or organization IDs.
- Hiding a route in the UI is not authorization.
- Use accessible labels, keyboard navigation and semantic HTML.
- Keep the light visual theme consistent.
- Enterprise data must be protected by server-enforced authorization.

# 7. Visual identity and experience engineering

## 7.1 Design direction

V**SURAKSHA** should have a premium, modern, immersive 3D identity with a light-theme foundation. It should communicate trust, clarity, connected intelligence, cybersecurity depth, Indian digital ecosystem awareness and enterprise credibility.

Avoid a generic admin dashboard, excessive neon, constant movement, unreadable glass effects or decorative 3D that slows down core tasks.

## 7.2 Four visual pillars

### A. India Intelligence Map

The India map is a signature visual asset and an interactive intelligence interface.

Planned capabilities:
- Selectable state-level regions.
- Aggregated threat activity by geography.
- Filters for category, time period and verification status.
- State-level intelligence summaries.
- Links to relevant verified or appropriately labelled reports.
- Data freshness, confidence and coverage indicators.
- Drill-down only where data quality and privacy allow.

Integrity and privacy:
- Display aggregated or appropriately anonymized data.
- Never reveal victim addresses, precise victim locations or sensitive report details.
- Higher report counts do not automatically mean a state is less safe; population, reporting rates and coverage affect counts.
- Show source, time range, verification status and data coverage.
- Distinguish verified intelligence from community submissions and unverified reports.
- Avoid misleading heatmaps when sample sizes are too small.

### B. Connected Threat Intelligence Graph

Visualize relationships between reports, threat records, incidents, campaigns, indicators, public advisories, defensive scenarios and authorized assessment findings.

Every edge must represent a defined relationship with provenance. A visual connection is not proof of causation or guilt.

### C. Live Simulation Canvas

Suraksha Lab should provide an event-driven simulation experience with:
- Animated synthetic network nodes.
- Connections between fictional devices and services.
- Event-flow animation.
- Node state changes.
- Simulated alerts.
- Detection and response status.
- Timeline and event inspector.
- Metrics derived from authoritative simulation events.
- Pause, resume, replay and step-through controls where appropriate.

The browser visualizes events; it is not the source of truth for security results.

### D. Seamless Transitions

Transitions should communicate relationships and preserve user orientation:
- Homepage to India map: transition into the map scene.
- India map to state: selected-state emphasis and contextual panel.
- Threat graph node to detail: expand the selected relationship.
- Simulation event to node: highlight the affected node and show its event record.
- Quiz completion to reward: concise and accessible reward animation.
- Assessment completion to report: clear progress and result transition.

Motion should clarify state changes, not delay the user.

## 7.3 3D and animation technologies

| Technology | Intended use |
|---|---|
| Three.js | 3D rendering |
| React Three Fiber | React integration for 3D scenes |
| Drei | Reusable scene helpers |
| Framer Motion | UI transitions |
| GSAP | Complex sequenced animation, selectively |
| Spline | Optional creation of selected 3D assets |

Do not use every library indiscriminately. Establish one primary approach for ordinary interface motion.

## 7.4 Performance and accessibility

- Lazy-load 3D scenes and large assets.
- Provide static or simplified fallbacks when WebGL is unavailable.
- Support reduced-motion preferences.
- Make visualization controls keyboard accessible.
- Provide text/table alternatives for essential map and chart information.
- Do not rely on color alone to communicate threat status.
- Keep core navigation and forms usable without 3D.
- Test mobile devices and lower-end GPUs.
- Limit particle counts, draw calls, texture sizes and unnecessary scene updates.
- Pause or reduce nonessential animation when scenes are not visible.
- Avoid thousands of DOM elements for network graphs.
- Establish measurable performance budgets before pilot release.

# 8. Live simulation and node tracking

## 8.1 Responsibility separation

The simulation engine generates authoritative synthetic events. The visualization consumes and renders them.

1. Scenario definition controls what is simulated.
2. Simulation engine produces ordered events.
3. Detection engine evaluates events.
4. Event service publishes authorized updates.
5. Browser renders nodes, links, alerts and timeline.
6. Backend persists results and calculates final metrics.

The browser must not manufacture detection results or alter authoritative metrics.

## 8.2 Separate simulation environments

### A. Public educational simulations
- Fictional phishing, impersonation and payment-fraud scenarios.
- Safe interactive decision-making.
- Explanations of warning signs and safe actions.
- No real victim data, credentials, OTPs or active malicious links.
- No connection to real financial systems or external targets.

### B. V**SURAKSHA** detection-engine testing
- Synthetic event streams.
- Repeatable scenarios.
- Node tracking and event correlation.
- Detection and alert evaluation.
- False-positive and false-negative analysis.
- Reproducible test runs.

### C. Enterprise defensive simulations
- Explicit company authorization and defined scope.
- Company-controlled environment.
- Synthetic scenarios and datasets by default.
- Company-hosted assessment agent.
- Restricted execution and outbound authenticated communication.
- Private results and tenant isolation.
- No uncontrolled production scanning or exploitation.

## 8.3 Conceptual node model

| Field | Description |
|---|---|
| `simulation_id` | Parent simulation |
| `node_id` | Stable identity within simulation |
| `node_type` | Device, application, gateway, database, detector, firewall or monitor |
| `display_name` | Safe display label |
| `status` | Pending, active, warning, isolated, completed or failed |
| `risk_level` | Scenario-defined risk classification |
| `position` | Visualization coordinates, not real-world location |
| `metadata` | Approved non-sensitive simulation attributes |
| `created_at` | Creation timestamp |
| `updated_at` | Last state update |

Node state changes must derive from authoritative events and valid transitions.

## 8.4 Simulation event contract

Every event should contain:
- Unique event ID.
- Simulation ID.
- Monotonic sequence number within the simulation.
- Event timestamp.
- Event type.
- Related node IDs.
- Related edge IDs, if applicable.
- Scenario step or correlation ID.
- Safe event payload.
- Detection outcome, where available.
- Schema/protocol version.

Clients should detect sequence gaps and request replay or a fresh snapshot rather than silently showing inconsistent topology.

## 8.5 Event lifecycle

```text
Scenario Selected
      |
      v
Authorization and Scope Check
      |
      v
Simulation Created
      |
      v
Synthetic Events Generated
      |
      v
Node and Connection State Updated
      |
      v
Detection Engine Evaluates Events
      |
      v
Alert and Response Events Emitted
      |
      v
Authorized Live Updates Published
      |
      v
Simulation Results Persisted
      |
      v
Metrics Calculated and Reviewed
      |
      v
Simulation Completed
```

## 8.6 Live delivery

Use authenticated WebSockets for initial live updates if supported by the selected hosting environment.

Requirements:
- Authenticate the connection.
- Authorize access to the specific simulation and tenant.
- Validate each subscription request.
- Prevent cross-tenant subscriptions.
- Validate message schemas.
- Apply message-size and rate limits.
- Handle reconnects and missed events.
- Support sequence numbers and replay.
- Keep secrets and sensitive evidence out of event payloads.
- Log security-relevant connection and authorization events.

A single FastAPI application can coordinate initial WebSocket delivery. Add a message broker only when measured concurrency or reliability needs justify it.

## 8.7 Simulation metrics

Potential metrics:
- Events generated.
- Events processed.
- Nodes affected.
- Alerts emitted.
- True positives.
- False positives.
- False negatives.
- Detection latency.
- Response latency.
- Scenario completion status.

Define every metric's numerator, denominator, time window and interpretation. A simulated detection score is not a real-world security guarantee.

# 9. Backend engineering standards

Use FastAPI and organize the backend into domain modules:

```text
modules/
├── identity/
├── network/
├── intelligence/
├── verification/
├── disclosure/
├── awareness/
├── lab/
├── enterprise/
├── assurance/
└── audit/
```

Backend responsibilities:
- JWT validation.
- Role and permission enforcement.
- Organization membership validation.
- Tenant isolation.
- Request validation and business rules.
- Database transactions.
- Evidence authorization.
- AI job orchestration.
- Simulation orchestration and event sequencing.
- Audit event generation.
- Idempotency and rate limiting.
- Security logging.
- Controlled external integrations.

The API should follow the API Contract Document and OpenAPI 3.1 baseline. The existing OpenAPI draft is incomplete. Before production:
1. Reconcile the API contract and OpenAPI document.
2. Define complete request and response schemas.
3. Specify endpoint authorization.
4. Define pagination, filtering and error behavior.
5. Define idempotency for retryable writes.
6. Define WebSocket event schemas and versioning.
7. Parse and lint the completed OpenAPI document.
8. Add contract tests where practical.

# 10. Authentication, authorization and secrets

## 10.1 Authentication

Use Supabase Auth. FastAPI validates JWT signature, issuer, audience, expiry and subject, then loads authoritative roles and organization memberships from trusted server-side sources.

Do not trust roles, organization IDs or permissions supplied by the browser.

## 10.2 Authorization

Apply authentication, role-based permission checks, resource ownership, organization membership, tenant isolation, workflow-state authorization and explicit publication consent.

RLS is an additional database security boundary, not a replacement for backend authorization.

## 10.3 Secrets

- Never commit `.env` files containing secrets.
- Commit only `.env.example` with safe placeholders.
- Keep service-role keys on trusted server infrastructure.
- Never expose service-role keys to browser code.
- Use separate development, staging and production credentials.
- Rotate credentials after suspected exposure.
- Use managed secrets in deployed environments.
- Restrict assessment-agent private keys.
- Do not log passwords, tokens, private keys or raw sensitive evidence.

# 11. Database, storage and migrations

Use PostgreSQL through Supabase, following Database Design V2.0 after converting the logical design into reviewed SQL migrations.

Supabase Storage requirements:
- Private buckets by default.
- Server-authorized upload and retrieval.
- File type and size validation.
- Safe object naming.
- Malware scanning through an approved process before evidence is made available for review.
- Metadata in PostgreSQL.
- Short-lived signed access where appropriate.
- Retention and deletion workflows.
- Audit records for sensitive access.
- Storage policies aligned with report ownership and reviewer permissions.

Database and object-storage operations are not one atomic transaction. Implement upload states, reconciliation and cleanup for incomplete uploads.

Migration discipline:
- Version-control ordered migrations.
- Never make undocumented production schema changes.
- Review destructive migrations.
- Test migrations against disposable development databases.
- Maintain rollback or forward-recovery instructions.
- Use deterministic seed data.
- Keep synthetic fixtures separate from production data.

# 12. Local infrastructure and containers

Use Podman Desktop for local container workflows.

Potential services:
- PostgreSQL, if not using a local Supabase stack.
- Redis, if background processing or event coordination requires it.
- Backend API.
- Optional supporting services.

Choose either Supabase local tooling or standalone PostgreSQL as the documented development workflow; avoid duplicate services without a reason.

`compose.yaml` should:
- Use explicit image tags, not floating `latest`.
- Define health checks.
- Use named volumes for local persistence.
- Read credentials from local environment files.
- Avoid committed secrets.
- Expose only required development ports.
- Separate local configuration from production.
- Document start, stop, reset and log commands.

A local container password is not a production secret-management strategy.

# 13. Testing and quality engineering

## 13.1 Frontend

Use Vitest and Playwright. Test form validation, navigation, API error handling, state transitions, map filters, graph interactions, simulation rendering, WebSocket reconnects, reduced motion, keyboard accessibility and responsive layouts.

## 13.2 Backend

Use Pytest. Test authentication, authorization, tenant isolation, report lifecycle, evidence permissions, AI orchestration, verification workflows, reward idempotency, simulation sequencing and replay, WebSocket authorization, assessment result validation, certification approval and audit generation.

## 13.3 Security

Test:
- Cross-tenant access attempts.
- Unauthorized role escalation.
- Object-level authorization failures.
- Evidence storage policies.
- JWT validation failures.
- Rate limits.
- WebSocket subscription authorization.
- Replay and duplicate-event handling.
- Upload abuse and input validation.
- Prompt injection and untrusted content handling.
- Assessment-agent scope and isolation.
- Secret leakage.

Passing unit tests is not equivalent to a security review.

## 13.4 3D and simulation

- Verify a fallback when WebGL is unavailable.
- Test mobile and low-end GPU behavior.
- Measure scene loading and frame performance.
- Test large but bounded synthetic topologies.
- Verify visual state matches server event state.
- Test out-of-order, duplicated and missing events.
- Test reconnect and replay.
- Label simulated alerts clearly.
- Verify browser manipulation cannot change authoritative results.

# 14. Git and collaboration

Use:
- `main` — stable baseline.
- `feature/<short-name>` — feature work.
- `fix/<short-name>` — bug fixes.
- `docs/<short-name>` — documentation changes.

Example commits:

```text
feat(network): add report submission flow
fix(auth): enforce organization membership check
docs(architecture): update simulation event model
test(lab): cover event replay behavior
refactor(api): separate report service logic
```

Before merging, check requirement alignment, authorization, tenant boundaries, secrets, tests, API/database documentation, accessibility, responsive behavior, 3D performance and README updates.

# 15. CI/CD baseline

Use GitHub Actions for:
1. Checkout.
2. Install pinned dependencies.
3. Frontend lint.
4. Frontend unit tests.
5. Frontend build.
6. Backend lint and formatting checks.
7. Backend tests.
8. Migration validation against a disposable database.
9. Dependency and secret scanning.
10. Build artifacts.
11. Deploy only after environment-specific approval and release gates.

A successful build alone is not production approval. The controlled pilot requires explicit release approval, security checks, backups and rollback planning.

# 16. Environment configuration

Maintain separate configurations for local development, automated testing, staging/pilot and production.

Commit `.env.example` with variable names and safe placeholders only.

| Variable | Purpose | Secret? |
|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Public project URL | No |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Browser-safe publishable/anon key subject to RLS | No, but access remains controlled |
| `SUPABASE_SERVICE_ROLE_KEY` | Privileged backend operations | Yes |
| `DATABASE_URL` | Backend database connection | Yes |
| `JWT_ISSUER` | Expected token issuer | No |
| `JWT_AUDIENCE` | Expected token audience | No |
| `API_BASE_URL` | API destination | Depends on deployment |
| `REDIS_URL` | Background/event coordination | Usually yes |
| `SENTRY_DSN` | Error-monitoring configuration | Treat as environment configuration |

Reconcile exact variable names with selected SDKs and deployment platform before implementation.

# 17. Documentation standards

Maintain:
- `README.md` — product and local setup.
- `CONTRIBUTING.md` — development workflow.
- `SECURITY.md` — security reporting and supported versions.
- `docs/environment-versions.md` — verified tool versions.
- `docs/architecture/` — architecture and data flows.
- `docs/api/` — REST and WebSocket contracts.
- `docs/database/` — schema, migrations and RLS.
- `docs/security/` — threat model and security requirements.
- `docs/decisions/` — architecture decision records.
- `docs/requirements/` — functional and non-functional requirements.

Major decisions should record context, options, decision, consequences, status and date.

# 18. Implementation order

1. Verify Windows, WSL 2, Podman and development tools.
2. Create GitHub repository.
3. Establish repository structure and conventions.
4. Create frontend and backend starter applications.
5. Establish environment configuration and secret handling.
6. Connect Supabase Auth and validate JWT handling.
7. Convert Database Design V2.0 into reviewed SQL migrations.
8. Implement tenant-aware authorization and RLS.
9. Implement the first Network report workflow.
10. Implement evidence upload and access controls.
11. Implement moderation and audit events.
12. Implement initial intelligence analysis.
13. Build design system and responsive application shell.
14. Implement India map with safe, aggregated data.
15. Implement threat graph visualization.
16. Define simulation event contracts and server-side event generation.
17. Implement live node tracking and WebSocket delivery.
18. Add public awareness and enterprise workflows.
19. Build assessment-agent prototype in an isolated test environment.
20. Execute controlled pilot release gates.

Security foundations must precede sensitive features.

# 19. Definition of done and status labels

A feature is not complete merely because it appears on screen. Applicable criteria include requirement traceability, implementation, server-side authorization, database/storage controls, validation, error handling, tests, accessibility, responsive behavior, audit requirements, documentation and release/rollback readiness.

Use explicit labels:
- **Drafted:** written but not reviewed.
- **Desk-reviewed:** reviewed for consistency, not executed.
- **Schema-validated:** schema or contract parsed and validated.
- **Tests-passed:** named tests executed successfully.
- **Security-reviewed:** reviewed against defined security criteria.
- **Implemented:** code exists in the repository.
- **Pilot-approved:** controlled-pilot release gates approved.
- **Production-approved:** formal production release approval completed.

Never use these labels interchangeably.

# 20. Risks and mitigations

| Risk | Mitigation |
|---|---|
| 3D visuals reduce performance | Lazy loading, fallbacks, performance budgets and device testing |
| India map misrepresents threat prevalence | Show coverage, source, time range and aggregation caveats |
| Simulation UI diverges from actual results | Server-authoritative events, sequence numbers and replay |
| WebSocket data leaks across tenants | Authenticate and authorize every connection and subscription |
| Solo scope becomes too large | Modular monolith, controlled pilot and phased delivery |
| JavaScript lacks compile-time type checking | JSDoc, Zod, ESLint and tests |
| Privileged Supabase key is exposed | Server-only secrets, scanning and rotation |
| Evidence upload is abused | Private buckets, limits, scanning and authorization |
| Animation harms accessibility | Reduced-motion support and non-3D alternatives |
| Certification appears to guarantee security | Scoped criteria, validity and limitations |

# 21. What You Must Do

## Phase A — Verify the machine
- [ ] Verify virtualization support.
- [ ] Install/update WSL 2 and a supported Linux distribution.
- [ ] Install Podman Desktop.
- [ ] Verify Podman machine and test container.
- [ ] Install VS Code and WSL integration.
- [ ] Install Git, Node.js LTS and Python.
- [ ] Record actual versions in `docs/environment-versions.md`.

**Expected output:** Verified development environment and recorded command results.

## Phase B — Establish the repository
- [ ] Create a private GitHub repository.
- [ ] Create the top-level structure.
- [ ] Add `.gitignore`, `.editorconfig` and formatting configuration.
- [ ] Add README and setup instructions.
- [ ] Add `.env.example` without secrets.
- [ ] Commit the initial baseline.

**Expected output:** Clean repository that can be cloned and initialized.

## Phase C — Validate the foundation
- [ ] Create Next.js JavaScript starter.
- [ ] Confirm no `.ts` or `.tsx` files exist.
- [ ] Create FastAPI starter.
- [ ] Configure linting, formatting and tests.
- [ ] Establish database migration workflow.
- [ ] Verify Supabase Auth token validation in backend.
- [ ] Define and test tenant authorization before private enterprise features.

**Expected output:** Frontend and backend starter applications with repeatable setup and automated checks.

## Phase D — Prototype signature experiences
- [ ] Build responsive light-theme design system.
- [ ] Prototype 3D India map with labelled sample data.
- [ ] Prototype connected threat graph.
- [ ] Define simulation node and event schemas.
- [ ] Build synthetic event generator.
- [ ] Render server-originated events in live topology.
- [ ] Test sequence gaps, reconnects and replay.
- [ ] Test reduced-motion and non-WebGL fallbacks.

**Expected output:** Demonstrable prototype. Do not describe it as production-ready or live threat intelligence unless connected to validated data sources and approved services.

# 22. Open decisions

1. Exact supported dependency versions.
2. Supabase local-development workflow versus standalone PostgreSQL.
3. Final hosting provider and deployment topology.
4. India map data source, licensing and geographic granularity.
5. Map visualization library and rendering approach.
6. Maximum pilot simulation nodes and event throughput.
7. WebSocket hosting and reconnect/replay strategy.
8. Whether Redis is required for the first pilot.
9. Simulation and event retention periods.
10. Performance budgets for lower-end mobile devices.
11. Assessment-agent key provisioning, rotation and revocation.
12. Final REST and WebSocket schemas.

# 23. Current status and limitations

This is a proposed engineering baseline, version 1.1. It is not evidence that:
- Development tools are installed.
- The repository exists.
- Frontend or backend code has been implemented.
- Database migrations have been executed.
- Supabase policies have been validated.
- The India map is connected to live intelligence.
- The simulation engine is operational.
- WebSocket delivery has been load-tested.
- The assessment agent is secure or production-ready.
- The platform has passed a security review.

Update each status only when the corresponding work and evidence exist.

# 24. Next document

**Document 09 — Implementation Plan, Milestones and Sprint Breakdown**

Translate the architecture, database design, functional requirements and this engineering specification into sequenced tasks, dependencies, deliverables, test gates and measurable completion criteria.

Before full feature implementation, reconcile the existing documents and validate the first engineering environment and repository baseline.
