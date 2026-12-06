# V**SURAKSHA** — Document 17
## Simulation Engine Architecture and Live Event Tracking Specification

**Document ID:** VS-DOC-17  
**Version:** 1.0  
**Status:** Draft engineering specification  
**Prepared:** 7 December 2026  
**Depends on:** Product Vision, System Architecture, Database Design V2.0, Document 07 — Functional Requirements, Document 08 — Technical Stack, Document 10 — UI/UX Design System, Document 11 — Screen and Interaction Blueprint, Document 12 — Frontend Architecture, Document 14 — API Implementation, Document 15 — AI/ML Intelligence Architecture, Document 16 — Threat Intelligence Data Model  
**Next document:** Document 18 — Assessment Agent Technical Specification

---

## 1. Purpose

This document specifies the V**SURAKSHA** simulation platform, with particular focus on safe scenario execution and the live visual experience.

The platform contains two fundamentally different simulation products:

1. **Public educational simulations:** fictional, safe, interactive learning experiences that teach people to recognize scams and choose safer actions.
2. **Enterprise defensive simulations:** authorized, controlled tests using synthetic scenarios and data to measure an organization's own defensive detection capabilities.

They may share scenario metadata, event schemas, visualization components and measurement concepts. They must not share unrestricted execution permissions, data, results or user-facing claims.

The browser is a visualization and interaction client. The simulation service is authoritative: it creates events, validates commands, advances scenario state and calculates results. A browser animation is not evidence that a security control detected anything.

This is a design specification. No simulation engine, WebSocket service, 3D canvas or assessment integration is claimed to have been implemented or tested.

## 2. Product objectives

The simulation platform must:
- Make complex threat scenarios understandable through live visual feedback.
- Track individual synthetic nodes and their state transitions.
- Display event flow, alerts, timelines and measurable outcomes.
- Support pause, resume, controlled stepping and replay where appropriate.
- Keep educational simulations safe and clearly fictional.
- Keep enterprise simulations authorized, tenant-isolated and reproducible.
- Produce server-generated, auditable results.
- Work on desktop, tablet and mobile with accessible non-3D alternatives.
- Avoid unnecessary 3D complexity and protect performance.

### 2.1 Non-goals

The platform is not intended to:
- Execute real malware, phishing campaigns or unauthorized attacks.
- Send messages to real victims or interact with live payment systems.
- Probe arbitrary public IP addresses or third-party services.
- Replay real victim credentials, OTPs, payment details or private messages.
- Allow a browser client to fabricate official detection metrics.
- Expose enterprise test scenarios, detection rules or results to other tenants.
- Claim that passing a limited simulation proves an organization is secure.

## 3. Simulation product boundaries

| Dimension | Public education | Enterprise defensive |
|---|---|---|
| Primary purpose | Teach safe recognition and response | Evaluate authorized defensive controls |
| Data | Fictional and synthetic | Synthetic or specifically authorized test data |
| User | Public learner | Authorized organization members |
| Execution | Safe browser/app scenario engine | Controlled server/agent execution |
| Results | Learning outcomes and explanations | Technical metrics and assessment evidence |
| Visibility | Learner's own results; aggregate public stats only if safe | Private to the owning tenant and authorized reviewers |
| Security boundary | No live malicious infrastructure | Explicit scope, isolation and authorization |
| Certification use | Never directly grants certification | May contribute evidence to formal assessment |

The two simulation types must have separate scenario namespaces, permissions, run policies and result visibility.

## 4. High-level architecture

```text
                  V**SURAKSHA** WEB APPLICATION
                              |
                    Authenticated API layer
                              |
             +----------------+----------------+
             |                                 |
      Public Learning API               Enterprise API
             |                                 |
      Education Engine                 Simulation Orchestrator
             |                                 |
      Fictional Scenario                Policy / Scope Validator
             |                                 |
      Learning Event Engine             Synthetic Scenario Engine
             |                                 |
      Learning Results                   Execution Adapter
                                               |
                                  +------------+------------+
                                  |                         |
                           Internal detector       Company-hosted agent
                                  |                         |
                                  +------------+------------+
                                               |
                                      Result Validator
                                               |
                                     Metrics / Run Store
                                               |
                               Authorized Event Gateway
                                               |
                                     WebSocket stream
                                               |
                          Live 2D / 3D Simulation Canvas
```

The diagram is logical. The initial implementation should be a modular component within the FastAPI backend, with a separate worker process only when workload or isolation requires it.

## 5. Core domain model

### 5.1 Scenario

A scenario is a versioned definition of a fictional or synthetic situation.

Required fields:
- `scenario_id` UUID.
- Stable scenario key.
- Scenario type: `public_education` or `enterprise_defensive`.
- Title and description.
- Learning objective or defensive objective.
- Category and difficulty.
- Scenario version.
- Status: draft, review, approved, retired.
- Data classification.
- Supported execution modes.
- Required permissions/scope.
- Created/approved by and timestamps.

A published scenario version must be immutable. Changes create a new version.

### 5.2 Scenario package

A scenario package is the executable, validated definition delivered to the engine or authorized agent.

It contains:
- Scenario ID and version.
- Package schema version.
- Synthetic entity definitions.
- Initial state.
- Allowed transitions.
- Event sequence or event-generation rules.
- Expected observations, where appropriate.
- Scoring rubric version.
- Runtime limits.
- Integrity digest.
- Digital signature metadata for enterprise delivery.

Never accept arbitrary executable code or user-supplied scripts as scenario packages in the pilot. Prefer declarative, schema-validated scenario definitions.

### 5.3 Simulation run

A run is one execution instance of a specific scenario version.

Fields:
- `run_id` UUID.
- Public opaque run reference.
- Scenario ID and immutable version.
- Run type.
- Owner user or tenant.
- Authorization/scope reference.
- Status.
- Start/end timestamps.
- Engine version.
- Seed or deterministic input reference, stored securely.
- Event sequence high-water mark.
- Result reference.
- Retention class.

### 5.4 Node

A node is a synthetic entity displayed in the simulation graph.

Examples:
- Fictional user.
- Fictional device.
- Fictional application.
- Synthetic service.
- Mock payment endpoint.
- Detection component.
- Synthetic event source.

Node fields:
- `node_id` stable within a run.
- `run_id`.
- Node type.
- Display label safe for the audience.
- State.
- Risk/severity classification.
- Visualization position or layout hints.
- Public/private metadata.
- Created sequence.
- Last updated sequence.

**Node coordinates are visualization coordinates, not geographic coordinates.** Never imply that a synthetic node represents a real person, device or physical location.

### 5.5 Edge

An edge represents a synthetic relationship or event flow between two nodes.

Fields:
- `edge_id`.
- `run_id`.
- `source_node_id`.
- `target_node_id`.
- Edge type.
- State.
- Directionality.
- Created/removed sequence.
- Optional event reference.

Edges must reference nodes belonging to the same run. Enforce this in the database or service validation.

## 6. Node state model

Use a small, explicit state machine. Exact states depend on node type, but a common baseline is:

- `idle`
- `active`
- `observed`
- `flagged`
- `blocked`
- `contained`
- `resolved`
- `failed`
- `unknown`

Not every node can transition to every state. Define allowed transitions per node type and scenario version.

Example:

```text
idle -> active -> observed -> flagged -> blocked -> resolved
                    |            |
                    v            v
                 unknown       failed
```

Rules:
- Every accepted state change is represented by an event.
- State changes must be ordered by run sequence.
- The server validates transitions.
- The client derives current state from the authoritative event stream or a trusted snapshot.
- Invalid transitions are rejected and audited.
- Replaying a run must reproduce the same state history for deterministic scenarios.

## 7. Event architecture

### 7.1 Event-first model

The event stream is the authoritative record of simulation progression. The current graph is a projection of the event history.

Event consumers:
- Live visualization.
- Timeline.
- Event inspector.
- Metrics aggregator.
- Audit service.
- Replay service.
- Result generator.

A client may animate an event for presentation, but it cannot change the authoritative run state.

### 7.2 Event envelope

Every event must include a stable envelope:

```json
{
  "schema_version": "1.0",
  "event_id": "uuid",
  "run_id": "uuid",
  "sequence": 42,
  "occurred_at": "2026-12-07T10:15:30.000Z",
  "event_type": "node.state_changed",
  "scenario_id": "uuid",
  "scenario_version": 3,
  "correlation_id": "uuid",
  "causation_id": "uuid",
  "source": {
    "component": "simulation-engine",
    "version": "1.0.0"
  },
  "node_ids": ["node-user-01"],
  "edge_ids": [],
  "severity": "medium",
  "visibility": "tenant_private",
  "payload": {
    "previous_state": "active",
    "new_state": "observed",
    "reason_code": "synthetic_signal_seen"
  }
}
```

This is an illustrative contract, not a validated final schema. Use actual UUIDs in production. Do not place secrets, personal data, raw credentials or unrestricted evidence in event payloads.

### 7.3 Event types

Suggested initial event taxonomy:
- `run.created`
- `run.started`
- `run.paused`
- `run.resumed`
- `run.step_completed`
- `run.completed`
- `run.failed`
- `node.created`
- `node.state_changed`
- `node.removed`
- `edge.created`
- `edge.state_changed`
- `edge.removed`
- `signal.generated`
- `signal.observed`
- `alert.raised`
- `alert.acknowledged`
- `control.action_recorded`
- `metric.updated`
- `snapshot.created`

Use a versioned allowlist. Unknown event types must be rejected or safely ignored according to protocol version.

### 7.4 Sequence and ordering

Each run has a monotonically increasing event sequence:
- Start from a documented initial sequence, such as 1.
- Assign sequence numbers on the authoritative server.
- Enforce uniqueness on `(run_id, sequence)`.
- Enforce event ID uniqueness.
- Never rely solely on browser timestamps for ordering.
- Detect sequence gaps on clients.
- Recover by requesting missing events or a fresh snapshot.
- Treat duplicate delivery as possible and make consumers idempotent.

### 7.5 Event persistence

Persist authoritative events before broadcasting them. Use a transactional outbox pattern:
1. Update run state and insert event in one database transaction.
2. Insert outbox delivery record in the same transaction.
3. Worker publishes the event to the authorized stream.
4. Mark outbox delivery complete or retry.
5. Consumers deduplicate by event ID and sequence.

This avoids a state change being committed while its corresponding event is silently lost.

## 8. Live event delivery

### 8.1 Transport

Use authenticated WebSockets for live updates. REST endpoints provide:
- Run creation and status.
- Initial snapshot.
- Event history pagination.
- Replay controls.
- Final results.
- Reconnection recovery.

WebSockets are a delivery channel, not the source of truth.

### 8.2 Connection authorization

Before subscribing:
- Authenticate the user.
- Confirm access to the specific run.
- Confirm tenant membership and permission.
- Confirm run visibility.
- Bind the connection to the authorized run.
- Apply subscription limits and rate limits.

Never trust a client-provided tenant ID or role. Derive access from the authenticated server-side actor context.

### 8.3 Reconnection

Client reconnect procedure:
1. Reauthenticate or refresh session as required.
2. Resubscribe to the authorized run.
3. Send the last processed sequence.
4. Server checks retention and sequence availability.
5. Server sends missing events or a fresh snapshot plus later events.
6. Client verifies continuity and updates its local projection.

If continuity cannot be established, show a visible “re-syncing” state. Do not quietly animate an incomplete timeline as though it were complete.

### 8.4 Backpressure

- Bound per-connection event buffers.
- Coalesce high-frequency visual-only updates where safe.
- Never coalesce away authoritative state transitions or final metrics.
- Disconnect persistently slow clients and allow replay.
- Limit concurrent runs and subscriptions by plan/role.
- Monitor event queue depth and delivery lag.

## 9. Run lifecycle and controls

Suggested lifecycle:
- `draft`
- `queued`
- `initializing`
- `running`
- `pause_requested`
- `paused`
- `resume_requested`
- `completed`
- `failed`
- `cancel_requested`
- `cancelled`
- `expired`

The backend owns transitions. Commands are requests; the server confirms the accepted transition with an event.

### 9.1 Pause and resume

Pause/resume is supported only for scenario types whose engine can safely checkpoint state.

- A pause request is not an immediate pause guarantee.
- The engine acknowledges at a safe checkpoint.
- Events record request and effective transition.
- Resume continues from the persisted checkpoint.
- A browser refresh must not restart a run.

### 9.2 Step and replay

- Step execution is useful for education and debugging.
- Replay reads persisted events; it does not rerun a live target.
- Replay must preserve original event timestamps and sequence.
- Playback speed affects visualization timing only.
- Replay mode must be visibly distinct from live mode.
- Do not allow a replay command to mutate the original result.

### 9.3 Cancellation and timeout

- Enforce maximum run duration, event count and resource budget.
- Cancel on authorization revocation or scope expiry.
- Record cancellation reason.
- Clean up workers and temporary artifacts.
- Preserve approved audit/result records under retention policy.

## 10. Public educational simulation engine

### 10.1 Scenario examples

Safe fictional scenarios:
- Fake customer-support conversation.
- Suspicious delivery notification.
- Impersonation of a fictional bank.
- Unexpected payment request.
- Suspicious QR-code explanation using a non-functional placeholder.
- Account-security warning with fictional UI.
- Social engineering through a fictional marketplace.

### 10.2 Learner interaction

A learner may:
- Read a fictional message or view a mock interface.
- Select warning signs.
- Choose a safe response.
- Request a hint.
- Review an explanation.
- Complete a short assessment.

The system records learning choices and feedback, not real credentials or financial details.

### 10.3 Safety constraints

- Use fictional brands, names, account numbers and URLs.
- Use reserved or non-resolving example domains such as `example.com` where a URL is needed.
- Never collect OTPs, passwords, card details, UPI PINs or actual payment credentials.
- Never link to a live malicious site.
- Do not provide reusable scam scripts or operational attack instructions.
- Make the fictional nature clear before the activity begins.
- Provide a clear exit and report-safety guidance.
- Avoid distressing or deceptive content that could be mistaken for a real emergency.

### 10.4 Learning score

Learning score measures the learner's understanding of the scenario, not their cybersecurity expertise overall.

Keep:
- Attempt ID.
- Scenario version.
- Answer choices.
- Correctness.
- Explanation viewed.
- Completion time where useful and privacy-appropriate.
- Score/rubric version.
- Reward ledger reference.

Do not award tokens for merely opening or clicking through a scenario.

## 11. Enterprise defensive simulation engine

### 11.1 Authorization prerequisites

Before a run:
- Organization identity is verified.
- Requesting user has tenant permission.
- Assessment or test scope is approved.
- Target detection component is identified.
- Scenario package is approved and versioned.
- Test window and resource limits are defined.
- Data handling and result visibility are agreed.
- Any required company-hosted agent is enrolled and active.

No arbitrary target selection. No public-internet scanning. No execution beyond the approved scope.

### 11.2 Synthetic test data

Use generated, non-production data by default:
- Fictional identities.
- Synthetic messages.
- Mock transactions.
- Synthetic device/service events.
- Fictional domains and IP values reserved for documentation/testing.
- Simulated alert records.

Do not require production customer data for the standard assessment path.

### 11.3 Execution model

1. Orchestrator validates authorization and scope.
2. Approved scenario package is selected.
3. Package digest/signature is verified.
4. Run is created with a unique ID and nonce.
5. Synthetic events are delivered to the authorized detection component or company-hosted agent.
6. Agent returns the approved result envelope.
7. Backend validates identity, signature/integrity, run ID, nonce, sequence and schema.
8. Result is persisted.
9. Metrics are calculated from the defined rubric.
10. Authorized users view the live run and final report.

The detailed agent trust protocol belongs in Document 18.

### 11.4 Isolation

- Separate public and enterprise execution queues where appropriate.
- Tenant-scoped run and event storage.
- Per-run resource and event limits.
- No shared mutable scenario state between tenants.
- No cross-tenant WebSocket subscriptions.
- No enterprise scenario content in public caches.
- No public exposure of internal detector rules or weaknesses.
- Explicitly scoped agent credentials and revocation.

## 12. Metrics and result semantics

Potential run metrics:
- Events generated.
- Events received by the detector.
- Events detected.
- True positives.
- False positives.
- False negatives.
- Precision.
- Recall.
- Detection rate.
- Response latency.
- Time to acknowledge.
- Scenario completion.
- Resource consumption.

Every metric requires:
- Precise numerator and denominator.
- Defined observation window.
- Treatment of missing/invalid results.
- Rubric and scenario version.
- Data provenance.
- Clear applicability conditions.

Do not report precision or recall when the test does not contain the necessary ground-truth labels or denominator. Do not call “events delivered” equivalent to “threats detected.”

### 12.1 Example definitions

- Precision = TP / (TP + FP), only when denominator is non-zero.
- Recall = TP / (TP + FN), only when denominator is non-zero.
- Detection rate must state whether denominator is all eligible malicious test events or another defined set.
- Latency must state start and end events, units and percentile method.

Store raw counts as well as derived percentages. Never store only rounded display values.

### 12.2 Missing and inconclusive results

Represent:
- `not_run`
- `not_applicable`
- `inconclusive`
- `invalid`
- `measured`

Do not convert missing evidence into zero. Do not silently exclude invalid test cases from a score; document exclusion rules.

## 13. Live simulation canvas UX

### 13.1 Main layout

Recommended desktop layout:
- Header: scenario name, run state, live/replay indicator, elapsed time.
- Main canvas: 2D/3D node-and-edge visualization.
- Left panel: node groups, scenario stages or filters.
- Right panel: selected node/event inspector.
- Bottom panel: chronological event timeline.
- Metrics strip: key run counters and current status.
- Controls: pause/resume, step, replay, speed and exit, subject to permissions.

Tablet and mobile layouts should convert side panels into drawers or stacked panels. The timeline must remain usable without horizontal overflow.

### 13.2 Visual semantics

Use semantic color plus shape/icon/label so color is never the only signal.

Suggested states:
- Neutral: idle.
- Blue/cyan: active or in progress.
- Amber: suspicious or needs attention.
- Red: critical/blocked/failed.
- Teal/green: contained/resolved/success.
- Grey: unknown or unavailable.

These are proposed tokens; test contrast and color-vision accessibility before release.

### 13.3 Node interactions

Selecting a node opens an inspector with:
- Display label and node type.
- Current state.
- Risk/severity label.
- Last event and sequence.
- Connected nodes.
- Event history.
- Safe explanatory details.

Do not expose internal secrets, raw private payloads or another tenant's node metadata.

### 13.4 Edge interactions

Selecting an edge shows:
- Source and destination nodes.
- Relationship/event type.
- Current state.
- Creation sequence.
- Related event.
- Whether it is simulated, observed by a detector or merely visualized.

Clearly distinguish “synthetic event generated” from “defensive system detected.”

### 13.5 Live versus replay

Always display a prominent mode label:
- `LIVE SIMULATION`
- `REPLAY`
- `PAUSED`
- `RE-SYNCING`
- `DEMO DATA`

A demo run must never be presented as a real threat or real enterprise test.

## 14. 2D and 3D rendering architecture

### 14.1 Progressive rendering

Use a 2D canvas or SVG baseline for broad compatibility. Add 3D where it materially improves spatial understanding.

Recommended approach:
- React for application state and controls.
- React Three Fiber and Drei for selected 3D scenes.
- Three.js for rendering primitives and layout.
- Framer Motion for interface transitions.
- GSAP selectively for carefully controlled scene transitions.
- Recharts for metrics, not for node graph rendering.

Do not build the whole product as a 3D scene.

### 14.2 Rendering separation

Separate:
1. Authoritative run state.
2. Client-side graph projection.
3. Layout/position state.
4. Animation interpolation.
5. UI selection/filter state.

Visual animation must not mutate authoritative simulation state.

### 14.3 Performance controls

- Use instancing for repeated visual objects.
- Avoid excessive dynamic lights and shadows.
- Cap device pixel ratio on high-density screens.
- Pause rendering when the canvas is offscreen or tab is backgrounded, subject to replay needs.
- Virtualize long event lists.
- Limit visible nodes and edges.
- Cluster or aggregate large graphs.
- Provide a low-motion and reduced-detail mode.
- Avoid expensive physics simulation for large graphs; prefer deterministic or precomputed layouts.
- Use Web Workers only if profiling shows layout work blocks the UI.

Proposed initial budgets:
- Target smooth interaction on mainstream laptops.
- Keep initial graph payload bounded (for example, a few hundred visible nodes).
- Stream incremental changes rather than repeatedly sending the full graph.
- Define concrete frame-time and memory budgets after measuring representative devices.

These are targets, not measured performance results.

## 15. REST API and WebSocket contract

Illustrative REST routes:
- `POST /api/v1/lab/scenarios/{scenario_id}/runs`
- `GET /api/v1/lab/runs/{run_id}`
- `GET /api/v1/lab/runs/{run_id}/snapshot`
- `GET /api/v1/lab/runs/{run_id}/events?after_sequence=...`
- `POST /api/v1/lab/runs/{run_id}/pause`
- `POST /api/v1/lab/runs/{run_id}/resume`
- `POST /api/v1/lab/runs/{run_id}/step`
- `POST /api/v1/lab/runs/{run_id}/cancel`
- `GET /api/v1/lab/runs/{run_id}/results`

Illustrative WebSocket route:
- `/api/v1/lab/runs/{run_id}/stream`

The actual route contract must be reconciled with Document 14 and the OpenAPI specification.

### 15.1 Client messages

Client messages should be limited to authorized commands, such as:
- Subscribe.
- Acknowledge last processed sequence.
- Request pause/resume/step/cancel.
- Request resynchronization.

Do not accept client-authored authoritative event payloads.

### 15.2 Server messages

Server messages:
- Run snapshot.
- Event envelope.
- Command accepted/rejected.
- Sequence gap/resync instruction.
- Heartbeat.
- Run terminal state.

Validate every message against a versioned schema and strict size limits.

## 16. Data persistence

Proposed tables:
- `lab_scenarios`
- `lab_scenario_versions`
- `lab_scenario_packages`
- `lab_simulation_runs`
- `lab_simulation_nodes`
- `lab_simulation_edges`
- `lab_simulation_events`
- `lab_simulation_snapshots`
- `lab_simulation_commands`
- `lab_simulation_results`
- `lab_simulation_metrics`
- `lab_simulation_permissions` or explicit links to existing authorization entities
- `lab_outbox_events`

Use explicit foreign keys and tenant ownership. Event payloads should be schema-validated JSONB with carefully controlled fields. Avoid putting large evidence blobs in event rows.

### 16.1 Retention

Define separate retention for:
- Public learning attempts.
- Enterprise run events.
- Assessment evidence.
- Debug/telemetry logs.
- Temporary worker artifacts.

Retention periods need privacy, legal and operational approval. Deletion must include event archives, snapshots, exports and backups according to the approved policy.

## 17. Reliability and failure handling

Handle:
- Worker crash.
- WebSocket disconnect.
- Duplicate event delivery.
- Event sequence gap.
- Database transaction failure.
- Agent timeout.
- Invalid or unsigned result.
- Scope expiry.
- Permission revocation.
- Resource limit breach.
- Browser refresh.
- Client device sleep.
- Partial run completion.

For each failure:
- Preserve authoritative state.
- Record a reason code.
- Avoid inventing a successful result.
- Retry only idempotent operations.
- Allow authorized recovery or safe termination.
- Display an understandable status to the user.

## 18. Security threat model

| Threat | Required control |
|---|---|
| Unauthorized run creation | Authentication, RBAC, resource authorization |
| Cross-tenant event leakage | Tenant-scoped subscriptions and queries |
| Forged browser events | Server-authoritative event generation |
| Replay/tampering | Event IDs, sequence numbers, integrity controls |
| Malicious scenario package | Schema allowlist, signature verification, no arbitrary code |
| Run exhaustion | Time, event, concurrency and resource quotas |
| WebSocket hijacking | Authenticated handshake, origin controls, short-lived credentials |
| Private result exposure | Tenant authorization and private storage |
| Agent impersonation | Per-agent identity and authenticated protocol |
| Unsafe educational content | Fictional data, content review and no live malicious links |
| Prompt injection in scenario text | Treat scenario content as untrusted data; isolate instructions and tools |
| Misleading metrics | Versioned rubric, raw counts, validation and clear labels |

## 19. Observability

Track:
- Runs created, completed, failed and cancelled.
- Run duration.
- Events generated and persisted.
- Outbox backlog.
- WebSocket connection count.
- Event delivery lag.
- Sequence-gap frequency.
- Reconnect success rate.
- Worker utilization.
- Agent response latency and failure rate.
- Invalid package/result counts.
- Per-tenant resource usage.

Use correlation IDs across API, worker, event, WebSocket and result processing. Avoid logging sensitive event payloads or credentials.

## 20. Test plan

### 20.1 Unit tests

- Scenario schema validation.
- Allowed node state transitions.
- Event schema validation.
- Sequence allocation.
- Idempotent event processing.
- Metric calculations and zero-denominator handling.
- Scenario package digest/signature verification.
- Run lifecycle transitions.

### 20.2 Integration tests

- Create run → execute → persist events → stream → final result.
- Pause at checkpoint → resume → complete.
- Reconnect after sequence N and recover missing events.
- Worker failure and safe recovery.
- Duplicate event delivery without duplicate state mutation.
- Invalid agent result rejected.
- Scope expiry cancels or blocks execution.
- Outbox retry without event loss.

### 20.3 Authorization tests

- User cannot subscribe to another user's private run.
- Tenant A cannot subscribe to Tenant B.
- Public learner cannot call enterprise run APIs.
- Revoked membership loses access.
- Expired signed package/result is rejected.
- Unauthorized commands are rejected and audited.

### 20.4 Frontend tests

- Live, paused, replay and re-sync states are distinct.
- Node selection and inspector work.
- Timeline ordering follows server sequence.
- Missing event triggers resync.
- Reduced-motion mode works.
- Keyboard navigation and screen-reader labels are available.
- 2D fallback works when WebGL is unavailable.
- Mobile controls do not overlap or become inaccessible.

### 20.5 Safety tests

- Public scenarios contain no real credentials or active malicious URLs.
- No scenario can execute arbitrary code.
- Synthetic labels are visible.
- Enterprise execution requires approved scope.
- Browser cannot forge detection results.
- Demo data is never labelled as verified intelligence.

## 21. Implementation milestones

### SIM-0 — Domain and contract
- Approve simulation type boundaries.
- Define scenario schema and event envelope.
- Define node and edge state models.
- Define lifecycle and result semantics.

### SIM-1 — Static prototype
- Build a static graph canvas using fictional sample data.
- Implement node selection, event inspector and timeline.
- Add accessible 2D fallback.
- Validate the light-theme visual language.

### SIM-2 — Server-authoritative public engine
- Build scenario loader and deterministic event generator.
- Persist runs and events.
- Implement learner interactions and explanations.
- Add safe learning scoring.

### SIM-3 — Live event delivery
- Implement transactional outbox.
- Add authenticated WebSocket subscriptions.
- Add sequence recovery and snapshots.
- Add pause/resume and replay.

### SIM-4 — Enterprise orchestration
- Add organization scope validation.
- Add synthetic scenario package handling.
- Add tenant-isolated runs and results.
- Integrate with authorized detection adapter.

### SIM-5 — Assessment-agent integration
- Integrate with Document 18 protocol.
- Validate identity, package, nonce and result integrity.
- Add failure, revocation and audit paths.

### SIM-6 — Pilot hardening
- Run security, privacy, performance and accessibility tests.
- Verify retention and operational alerts.
- Conduct controlled pilot with explicit authorization.
- Review metrics and scenario validity with independent experts.

## 22. Definition of done

A simulation feature is not complete merely because an animation appears.

A release candidate must demonstrate:
- Approved scenario schema and version.
- Server-authoritative state transitions.
- Persisted, ordered events.
- Reliable reconnect and replay.
- Correct authorization at API and WebSocket layers.
- Tenant isolation.
- Valid metrics with documented definitions.
- Safe synthetic data.
- Accessible 2D fallback.
- Performance tests on representative devices.
- Security tests and operational monitoring.
- Documented failure recovery.
- No unresolved critical or high-severity release-blocking findings.

## 23. What You Must Do

### Phase A — Prototype the experience first

1. Create a Figma frame for the live simulation workspace.
2. Design the canvas, timeline, node inspector and metrics strip.
3. Define visual states for idle, active, suspicious, blocked, resolved and failed.
4. Design desktop, tablet and mobile layouts.
5. Include a reduced-motion and 2D fallback state.

**Expected output:** Clickable design prototype with annotated interaction states.

### Phase B — Freeze the event contract

1. Approve the event envelope and schema versioning.
2. Approve node/edge identity and state transitions.
3. Approve sequence and replay behavior.
4. Define which events are public-learning versus tenant-private.
5. Define event size, run duration and concurrency limits.

**Expected output:** Versioned JSON Schema or equivalent validation contract and event catalogue.

### Phase C — Build a safe static prototype

1. Create a small fictional scenario with 10–20 nodes.
2. Render nodes and edges in 2D first.
3. Add a timeline driven by a local static event fixture.
4. Add node selection and event inspection.
5. Add a clear `DEMO DATA` label.
6. Test keyboard and mobile interaction.

**Expected output:** Frontend prototype only; do not claim a real simulation engine yet.

### Phase D — Implement the authoritative engine

1. Add scenario and run tables.
2. Implement deterministic scenario execution.
3. Persist each event before broadcast.
4. Add sequence uniqueness and idempotency.
5. Implement snapshots and replay.
6. Add server-side authorization and tenant tests.

**Expected output:** Backend-driven run whose event history can be replayed exactly.

### Phase E — Add live delivery

1. Implement authenticated WebSocket subscriptions.
2. Add reconnect and sequence recovery.
3. Add backpressure and connection limits.
4. Add observability for delivery lag and failures.
5. Test worker crash and client disconnect behavior.

**Expected output:** Reliable live event stream with recovery, not just a visual animation.

### Phase F — Add enterprise execution only after controls exist

1. Verify organization and user authorization.
2. Define and enforce test scope.
3. Use synthetic scenario packages.
4. Integrate the company-hosted agent only after Document 18 security requirements are implemented.
5. Validate returned results and protect tenant data.
6. Run an explicitly authorized pilot.

**Expected output:** Controlled enterprise simulation with auditable scope and private results.

### Immediate first task

Design the **static 2D simulation canvas** before implementing WebSockets or advanced 3D. This de-risks the interaction model and lets you validate node tracking, timeline readability and responsive behavior without prematurely building complex infrastructure.

## 24. Open decisions

- Final scenario DSL/schema format.
- Exact node and edge taxonomy for initial pilot.
- Whether deterministic seed is stored or derived from a secure run input.
- Maximum nodes, events, run duration and concurrent runs.
- Event retention and snapshot cadence.
- WebSocket infrastructure and scaling strategy.
- Which enterprise detection adapters are supported first.
- Exact metric definitions and independent validation process.
- Whether 3D is enabled by default on desktop or only on selected scenarios.
- Pilot device/browser support matrix.

## 25. Status and limitations

**Status: Draft simulation architecture and live event tracking specification v1.0.**

This document defines the intended architecture and engineering requirements. It does not establish that the simulation service, event schema, database tables, WebSocket gateway, 3D canvas, metrics engine or company-hosted agent integration exists. No code, tests, performance measurements, security review or pilot execution is claimed.

The proposed API paths, JSON event envelope, state names, metric definitions and resource budgets require reconciliation with the canonical API, database and security specifications before implementation.

---

**Next:** Document 18 — Assessment Agent Technical Specification, covering company-hosted execution, least privilege, mTLS identity, signed scenario packages, result integrity, replay protection, updates, revocation, offline fallback and security validation.
