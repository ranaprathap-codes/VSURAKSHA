# V**SURAKSHA** — Document 10
## UI/UX Design System and Experience Specification

**Document ID:** VS-DES-010  
**Version:** 1.0  
**Status:** Proposed design baseline — pending implementation and validation  
**Product:** V**SURAKSHA** — Intelligence. Collaboration. Protection.  
**Audience:** Product owner, frontend developer, UX/UI designer, backend developer, QA and security reviewers  
**Implementation constraint:** JavaScript and JSX only. TypeScript (`.ts`, `.tsx`) is prohibited.

---

## 1. Document purpose

This document defines the user experience, visual system, interaction patterns, screen structure, visualization behavior and frontend implementation conventions for V**SURAKSHA**.

It converts the agreed product direction into a specification that can guide design, implementation and testing. It is not a finished Figma design, production UI, accessibility audit or performance test.

The design must communicate four qualities at the same time:

1. **Trust:** evidence, provenance, privacy and human review are visible.
2. **Intelligence:** complex relationships and changing threat patterns are understandable.
3. **Collaboration:** reports, discussion, verification and learning feel connected.
4. **Control:** enterprise and assessment workflows are precise, private and accountable.

The interface must not make the product look like a game, an unverified breaking-news feed or a generic admin template. It can be visually expressive while remaining calm and credible.

### 1.1 Product design decisions already confirmed

| Decision | Confirmed direction |
|---|---|
| Overall visual direction | Premium cybersecurity + futuristic intelligence |
| Foundation | Light theme |
| Colour approach | Multi-colour semantic system, not a single-colour brand |
| Homepage | Cinematic introduction followed by intelligence dashboard |
| Homepage data | Both real verified intelligence and clearly labelled demo data |
| India map | State-level statistics plus animated regional connections, filters and timelines |
| 3D | Interactive map, connected threat graph and live simulation canvas |
| Portal structure | Public platform plus dedicated enterprise workspace |
| Authentication | Shared identity/authentication foundation, role- and organization-aware routing |
| Navigation | Public navigation and separate enterprise navigation |
| Responsive strategy | Desktop, tablet and mobile are first-class |
| Logo | Product owner will design the logo; this document defines supporting UI identity |
| Frontend | Next.js, React, JavaScript ES6+, JSX, Tailwind CSS; no TypeScript |
| Development team | Solo developer initially |
| Launch | Controlled pilot |
| Evidence storage | Supabase Storage |

### 1.2 Design principles

- Evidence before visual drama.
- Meaning before animation.
- Real and simulated information must never be visually ambiguous.
- A status must not depend on colour alone.
- Every important data point should expose its source, time and confidence where appropriate.
- No sensitive victim location or personal data on public maps.
- Enterprise information must remain tenant-private.
- AI output must be labelled as analysis or recommendation, not as a human verification decision.
- Motion must be purposeful, interruptible and respectful of reduced-motion preferences.
- Every complex visualization needs a readable non-3D alternative.
- Design for slow networks, lower-powered devices and keyboard-only use.
- Do not ship a visual effect that obscures information or causes unacceptable performance.

---

## 2. Brand experience and visual language

### 2.1 Brand expression

V**SURAKSHA** should feel like a modern public-interest intelligence network supported by serious security engineering.

**Personality attributes**
- Confident, not alarmist.
- Intelligent, not opaque.
- Modern, not gimmicky.
- Collaborative, not popularity-driven.
- Protective, not surveillance-oriented.
- Precise, not overloaded with jargon.

**Visual vocabulary**
- Bright, clean surfaces.
- Deep ink typography.
- Multi-colour semantic accents.
- Layered cards and restrained glass-like surfaces.
- Fine borders and subtle depth.
- Connected lines, nodes and graph motifs.
- Geographic contours and abstract data patterns.
- Carefully limited gradients.
- Clear status chips, provenance labels and timestamps.

The logo is intentionally outside this document. Do not invent a replacement mark or build the UI around an unapproved logo.

### 2.2 Colour system

The product owner requested a multi-colour theme. Use a white-first base and a controlled semantic palette. The colours below are proposed starting values, not final validated tokens. Before release, calculate actual contrast for each foreground/background pairing and adjust values where required.

| Token | Initial value | Intended meaning |
|---|---:|---|
| `--vs-blue-600` | `#2563EB` | Primary actions, navigation focus, links |
| `--vs-violet-600` | `#7C3AED` | AI analysis, intelligence processing |
| `--vs-cyan-600` | `#0891B2` | Network connectivity, graph relationships |
| `--vs-teal-600` | `#0D9488` | Trusted workflow and verified states |
| `--vs-green-600` | `#16A36A` | Resolved, passed, healthy |
| `--vs-amber-600` | `#D97706` | Caution, pending attention |
| `--vs-red-600` | `#DC4C4C` | Critical threat, rejected, failed |
| `--vs-slate-600` | `#475569` | Neutral metadata and secondary information |

**Neutral foundation**
- Page background: `#F7F9FC` (proposed).
- Primary surface: `#FFFFFF`.
- Subtle surface: `#F1F5F9`.
- Primary text: `#172033`.
- Secondary text: `#526078`.
- Muted text: `#64748B`.
- Border: `#E2E8F0`.
- Strong border: `#CBD5E1`.
- Inverse surface: `#111827`.
- Inverse text: `#F8FAFC`.

**Rules**
1. Blue is the default action colour. Do not make every module blue.
2. Violet identifies AI-assisted analysis, not verified truth.
3. Teal identifies a verified workflow state only when a human review process has actually set that state.
4. Green means a successful or resolved state, not simply “safe forever.”
5. Amber means attention or uncertainty; it is not a severity substitute.
6. Red is reserved for critical or failed states and should not be used as decoration.
7. Grey indicates neutral, unavailable or not assessed states.
8. Never encode severity, confidence or verification using colour alone. Include text, icon or shape.
9. Avoid rainbow gradients on data visualizations unless each colour has a defined category meaning.
10. A user must be able to distinguish AI-generated, community-submitted, official-source and human-verified content without relying only on colour.

### 2.3 Semantic status design

Use explicit labels and icons alongside colour.

| Domain state | Label example | Visual treatment |
|---|---|---|
| Official source | Official advisory | Neutral/blue label + source icon |
| Human verified | Verified report | Teal label + check icon |
| Community submission | Community report | Blue/neutral label + people icon |
| Under review | Under investigation | Amber label + review icon |
| AI result | AI analysis | Violet label + sparkle/AI icon |
| Rejected | Rejected | Red or neutral label + cross icon |
| Resolved | Resolved | Green label + check icon |
| Not assessed | Not assessed | Grey label + dash icon |
| Demo content | DEMO DATA | High-visibility persistent badge |
| Synthetic event | SIMULATED | High-visibility persistent badge |

A label such as “Verified” must only appear when the verification workflow and authorized reviewer decision support it.

### 2.4 Gradients and effects

Use gradients as supporting visual accents:
- Blue-to-violet for a limited hero accent.
- Cyan-to-blue for network and connectivity visualization.
- Violet-to-cyan for AI processing visualization.

Do not use gradients for long text backgrounds, dense tables, warning panels or evidence details. Glass effects should be limited to hero layers or floating visualization controls. Maintain readable contrast and avoid placing important text over busy imagery.

---

## 3. Typography, spacing and layout

### 3.1 Typography

Use a highly legible sans-serif family. Suggested implementation:
- Primary: Inter or a comparable modern sans-serif.
- Optional display face: a restrained geometric sans-serif, only for large hero headings.
- Monospace: a legible monospace for IDs, hashes, event sequences and technical values.

Typography hierarchy:
- Display hero: 48–64 px desktop, responsive down to 34–40 px mobile.
- Page heading: 30–36 px desktop, 26–30 px mobile.
- Section heading: 22–26 px.
- Card heading: 16–20 px.
- Body: 14–16 px.
- Metadata: 12–13 px, with adequate contrast.
- Technical identifiers: 12–14 px monospace.

Do not use tiny low-contrast metadata for critical source, date, confidence or status information.

### 3.2 Spacing and sizing

Use a consistent 4 px base spacing scale:
- 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96 px.

Suggested component dimensions:
- Compact control height: 36 px.
- Standard control height: 44 px.
- Large primary control: 48 px.
- Standard card radius: 14–18 px.
- Large hero/panel radius: 22–28 px.
- Input radius: 10–12 px.
- Focus outline: clearly visible, at least 2 px with offset where practical.

These are starting tokens. The implementation should use shared CSS variables or Tailwind theme tokens, not arbitrary one-off values.

### 3.3 Grid and content width

- Desktop content max-width: approximately 1440 px.
- Main page horizontal padding: 32–48 px desktop, 20–24 px tablet, 16 px mobile.
- Use a 12-column desktop grid where helpful.
- Tablet layouts should collapse to fewer columns before content becomes cramped.
- Mobile uses a single-column content flow, with compact horizontal carousels only where appropriate.
- Data tables must have a deliberate mobile treatment: responsive columns, row cards or controlled horizontal scrolling with clear indication.

### 3.4 Elevation and surfaces

Use three primary elevation levels:
1. Flat surface: page sections and tables.
2. Raised surface: cards, filters and panels.
3. Floating surface: menus, dialogs, popovers and map controls.

Prefer subtle borders and small shadows over heavy drop shadows. Elevation must communicate hierarchy, not decoration.

---

## 4. Information architecture and navigation

### 4.1 Public platform navigation

Approved public navigation:

`Home | Threat Intelligence | Community | Awareness | Security Lab | About`

Recommended utility actions:
- Search.
- Notifications.
- Sign in / profile.
- “Submit a report” primary action.

On desktop, use a persistent top navigation with a clear active state. On mobile, use a compact header and accessible menu. Do not squeeze every destination into the mobile top bar.

### 4.2 Enterprise workspace navigation

Approved enterprise navigation:

`Overview | Threat Analytics | Simulations | Assessments | Reports | Team`

Enterprise workspace should have:
- Organization switcher, if a user belongs to multiple organizations.
- Persistent organization identity.
- Environment/scope indicator where applicable.
- Clear private-workspace label.
- Account and notification controls.

Never show one organization's information in another organization's navigation, search results, suggestions, notifications or cached client state.

### 4.3 Role-aware navigation

Navigation items must be returned or derived from authoritative permissions, not merely hidden in the browser based on a user-supplied role. The backend must enforce every protected action.

Examples:
- Visitor: public pages and sign-in.
- Registered user: report, comment, awareness and profile features.
- Contributor/researcher: permitted contribution tools.
- Moderator/analyst: assigned review and intelligence work queues.
- Enterprise member: only their organization's workspace permissions.
- Assessment reviewer/expert: scoped assessment review.
- Platform administrator: administrative tools under explicit privileged access.

When access is denied, show a clear explanation and a safe route back. Do not reveal private resource names or data in the error message.

---

## 5. Homepage experience

### 5.1 Homepage sequence

The approved direction is a cinematic hero followed by a full intelligence dashboard.

Recommended page sequence:

1. **Hero:** concise product promise, primary action, secondary action and restrained animated network motif.
2. **Intelligence overview:** current verified/publicly publishable summary statistics, with date/time and coverage context.
3. **India threat map:** state-level aggregated view and regional connections.
4. **Threat intelligence feed:** verified and clearly classified updates.
5. **How V**SURAKSHA** works:** report → analyze → review → educate → improve.
6. **Awareness and learning:** featured article or learning challenge.
7. **Security Lab preview:** clearly labelled educational or synthetic simulation preview.
8. **Enterprise/Assurance section:** private assessment and defensive testing explanation.
9. **Trust and methodology:** verification process, privacy approach, sources and limitations.
10. **Footer:** organization, contact, policies, disclosure channel and status links.

### 5.2 Hero content and behavior

The hero must answer:
- What is V**SURAKSHA**?
- Who does it help?
- What can a visitor do next?

Suggested message direction (copy is illustrative):
- Headline: “Understand threats. Strengthen digital trust.”
- Supporting line: “A collaborative intelligence network connecting cyber awareness, verified reporting and defensive security assessment.”
- Primary CTA: “Explore threat intelligence.”
- Secondary CTA: “Report a concern.”

Use a subtle connected-node motif or abstract India outline. Do not make the hero a full-screen 3D animation that blocks the core message or delays the page.

### 5.3 Real data and demo data policy

The homepage will support both real intelligence and demo content. The presentation must make the distinction unmistakable.

**Real intelligence**
- Display only records approved for public visibility.
- Show source/provenance, publication time and last updated time.
- Show verification status.
- Show coverage scope and known limitations.
- Do not infer national trends from incomplete or biased reporting.

**Demo data**
- Persistent “DEMO DATA” label at page and visualization level.
- Use fictional records and synthetic locations.
- Do not use realistic personal names, phone numbers, bank account details or active malicious URLs.
- Avoid fabricated claims about real organizations.
- Demo records must not enter the production public intelligence feed.

**Mixed mode**
- Use separate tabs or visibly separated panels: “Live public intelligence” and “Demo environment.”
- Never silently merge demo records into real statistics.
- If live data is unavailable, state “Live data currently unavailable” and show demo content only after the user explicitly understands it is a demo.
- A statistic must show its time window, source coverage and calculation definition.

### 5.4 Homepage acceptance criteria

- Visitor can understand the product and reach a key action quickly.
- Real and demo data are visibly distinguished.
- Every public threat item exposes a meaningful status.
- Hero motion does not delay access to the main content.
- Mobile layout retains primary actions and data context.
- No private enterprise or victim information is exposed.

---

## 6. Screen-by-screen experience specifications

### 6.1 Home

**Purpose:** Explain the platform and provide a trustworthy overview.

Core components:
- Public navigation.
- Hero and CTAs.
- Intelligence metric cards with definitions.
- India map module.
- Threat feed preview.
- Awareness content card.
- Security Lab preview.
- Enterprise/Assurance entry.
- Methodology and trust section.

States:
- Live data loaded.
- Live data delayed/stale.
- No live public data.
- Demo mode.
- Network error.
- Partial module failure.

Never show a stale metric as current. Include “as of” timestamps.

### 6.2 Threat Intelligence

**Purpose:** Browse public, publishable threat intelligence.

Layout:
- Page title and short explanation.
- Search field.
- Category filters.
- Status filters.
- Time-range filter.
- Region filter at approved aggregation level.
- Sort controls.
- Results list/table.
- Optional map/graph toggle.

Threat result card:
- Threat title.
- Category.
- Status.
- Severity.
- Confidence, if meaningful and approved for display.
- First seen / last updated.
- Source/provenance count or summary.
- Short sanitized description.
- “View details” action.

Threat detail:
- Summary.
- Classification.
- Timeline.
- Related reports, if public and permission-safe.
- Campaign relationships, if reviewed and publishable.
- Indicators, only if safe to disclose.
- Sources and provenance.
- Verification history summary.
- Recommended protective actions.
- Correction/report-an-issue action.

Do not display raw evidence, private reporter identity, victim details, unpatched vulnerability details or internal reviewer notes.

### 6.3 Community

**Purpose:** Enable useful collaboration without turning unverified allegations into public facts.

Screens:
- Community overview.
- Discussion feed.
- Topic/category pages.
- Contribution detail.
- User contribution profile.
- Submit report flow.

Contribution cards must distinguish:
- Community observation.
- Corroborating evidence.
- Expert commentary.
- Official advisory.
- Human-verified intelligence.

Interaction rules:
- Clear report/comment rules.
- Report abuse and misinformation.
- Rate limits and anti-spam feedback.
- Respectful disagreement.
- No public display of private moderation notes.
- Reputation reflects contribution quality and moderation outcomes, not volume alone.

### 6.4 Report submission

Use a progressive, multi-step flow:
1. Choose report type/category.
2. Describe what happened.
3. Add approximate date/time and broad region only if relevant.
4. Add evidence safely.
5. Review privacy and consent.
6. Submit and receive a reference ID.

Evidence UX:
- Explain accepted formats and size limits.
- Warn users not to upload passwords, OTPs, full payment credentials or unrelated personal documents.
- Provide a preview and remove action before submission.
- Explain who can access evidence.
- Show upload progress and retry behavior.
- Use private Supabase Storage buckets and backend-authorized access.
- Do not expose storage object paths or public URLs.

The interface must not imply that a report is verified immediately after submission.

### 6.5 Awareness

**Purpose:** Teach protective behavior and reward demonstrated learning.

Screens:
- Awareness landing page.
- Article listing and filters.
- Article detail.
- Quiz.
- Results/explanations.
- Learning progress.
- Badges and awareness leaderboard.

Article detail:
- Clear reading layout.
- Reading progress may be shown but must not itself award tokens.
- “Take knowledge check” CTA after the article.
- Source and publication/update date.
- Report outdated or incorrect content.

Quiz rules:
- Standard quiz contains five questions.
- Pass threshold: 4/5 (80%).
- Question order and, where appropriate, question selection can be randomized.
- Show explanations after submission.
- Prevent duplicate token awards for the same eligible completion.
- Token award must be recorded in a server-authoritative ledger.
- Do not award tokens merely for opening, liking or clicking.
- Clearly explain retry and reward rules.

Separate:
- Awareness tokens: learning activity.
- Research reputation: quality of security contributions.
- Certification: formal assessment, never purchasable or obtainable through awareness tokens.

Leaderboards:
- Awareness leaderboard separate from contributor/research leaderboard.
- Weekly top 100 reward concept is subject to fraud controls, eligibility, sponsor budget and published rules.
- Provide privacy controls for display names.
- Avoid exposing sensitive personal information.

### 6.6 Security Lab

**Purpose:** Provide safe public learning simulations and controlled enterprise defensive tests.

Separate public and enterprise experiences.

**Public educational simulation**
- Fictional scenario introduction.
- Clear “Educational simulation” label.
- Simulated message/interface.
- User choice points.
- Red-flag explanations.
- Safe action guidance.
- Completion and learning summary.

Do not include live malicious links, real victim data, real OTPs, account credentials or executable attack content.

**Enterprise defensive simulation**
- Authorized organization workspace only.
- Scenario selection and scope confirmation.
- Synthetic dataset and controlled run.
- Live event visualization.
- Metrics and findings.
- Recommendations.
- Retest history.

Enterprise simulation results must remain private to the tenant and authorized platform reviewers.

### 6.7 Enterprise workspace

**Purpose:** Provide private operational intelligence and defensive testing.

Overview:
- Organization identity.
- Private workspace marker.
- Authorized threat analytics.
- Open internal incidents.
- Simulation activity.
- Assessment status.
- Recent reports and recommendations.
- Team activity subject to permissions.

Threat Analytics:
- Filters by time, category and permitted data source.
- Aggregated charts with definitions.
- Drill-down only where the user is authorized.
- Export controls and audit logging.

Simulations:
- Scenario library.
- Scope and authorization.
- Run status.
- Live canvas.
- Results and comparisons.
- Retest workflow.

Assessments:
- Scope.
- Methodology version.
- Agent status.
- Assessment run history.
- Confidential V-SEC report.
- Findings and remediation.
- Retest and review.

Team:
- Members and invitations.
- Role assignment.
- Access review.
- Audit history for administrative actions.

### 6.8 Assurance and certification

**Purpose:** Make independent security assessment understandable and credible.

Organization-facing workflow:
1. Register organization/product.
2. Verify ownership and authority.
3. Define assessment scope.
4. Review methodology and criteria.
5. Deploy company-hosted agent.
6. Run authorized synthetic assessment.
7. Review private results.
8. Remediate and retest.
9. Receive independent review outcome.
10. Consent to any approved public disclosure.

Score presentation:
- V-SEC score and methodology version.
- Assessment scope and product/version.
- Assessment date.
- Scenario coverage.
- Key dimensions.
- Limitations and exclusions.
- Remediation status.
- Confidentiality indicator.

Never imply that a score proves an organization is universally secure. Certification must be issued only after defined criteria and formal human oversight are satisfied. AI may calculate or recommend; it cannot independently certify.

Public certification verification:
- Unique certification ID.
- Organization/product name as approved for publication.
- Scope.
- Validity period.
- Current status.
- Verification timestamp.
- No sensitive findings or exploitable technical detail.

### 6.9 Verification and administration

Screens:
- Assigned review queue.
- Report detail with evidence access controls.
- AI analysis panel clearly separated from reviewer decision.
- Provenance and source panel.
- Decision form.
- Request-more-information flow.
- Appeal/correction queue.
- Audit history.
- Trusted-source management.
- Authority referral tracking.

Reviewer controls:
- Approve, reject, request clarification, escalate.
- Reason required for consequential decisions.
- Record reviewer identity and timestamp.
- Support multiple reviewers where governance requires it.
- Prevent a company representative from approving or suppressing allegations about their own organization.
- Keep internal notes private.

---

## 7. India intelligence map specification

### 7.1 Purpose and scope

The map is a public intelligence visualization, not a victim-location tracker or surveillance map.

Initial scope:
- India outline.
- State-level aggregation.
- State selection.
- Category filters.
- Time-range filters.
- Animated regional connections where data supports them.
- Summary panel and timeline.

District/city-level drill-down is not part of the initial agreed scope. It may be considered later only after privacy, source quality, aggregation thresholds and operational need are reviewed.

### 7.2 Map visual hierarchy

Map area:
- India silhouette/geographic layer.
- State boundaries.
- Selected state emphasis.
- Aggregated state-level thematic intensity.
- Optional animated connection arcs between regions when supported by an approved relationship dataset.
- Legend.
- Data freshness and source coverage.
- Demo/live label.

Side panel:
- Selected state.
- Count of publishable records for selected filters and time window.
- Category breakdown.
- Trend comparison, if sample size supports it.
- Last updated time.
- Data limitations and source coverage.

Controls:
- Category.
- Time range.
- Severity.
- Verification status.
- Live public data / demo mode.
- Reset filters.

### 7.3 Map data rules

- Only public, approved and sufficiently aggregated data is eligible.
- Never plot a victim's home, exact transaction location, phone location or precise incident coordinate.
- Do not expose a reporter's location.
- Do not imply a connection between two states unless the underlying data establishes a meaningful relationship.
- Connection arcs are not attack paths unless explicitly supported and labelled as such.
- Use minimum aggregation thresholds to reduce re-identification risk.
- Suppress or coarsen sparse counts where necessary.
- Explain that report counts reflect platform visibility and reporting coverage, not total real-world incident prevalence.
- Include time window and source coverage in the map context.
- Do not compare states without disclosing data coverage and reporting bias.
- Never animate an apparent “live attack” from static historical data.

### 7.4 Map interaction

- Hover/focus: show a concise state summary.
- Click/keyboard activation: select state and update side panel.
- Filter change: update map and summary consistently.
- Timeline change: update to the selected period and show that period explicitly.
- Connection selection: show the relationship type, source basis and date range.
- Reset: restore default national view.
- Loading: show map skeleton and keep filters usable where possible.
- Error: show a textual state summary or fallback list.

### 7.5 Technology and fallback

Possible frontend implementation:
- SVG or GeoJSON-based 2D map for baseline.
- Three.js / React Three Fiber only where 3D materially improves comprehension.
- Keep map data preparation and aggregation on the server.
- Browser receives only authorized, display-ready aggregate data.

The map must have a 2D accessible fallback. The fallback should preserve state selection, filters, statistics, source context and timeline. A user must not lose essential information because WebGL is unavailable.

---

## 8. Connected threat graph specification

### 8.1 Purpose

The graph explains relationships among threats, incidents, campaigns, indicators, reports and sources. It must not present a visually plausible relationship as a proven fact.

### 8.2 Node types

Potential node types:
- Threat pattern.
- Incident.
- Campaign.
- Indicator.
- Report.
- Intelligence source.
- Vulnerability disclosure (restricted).
- Assessment finding (restricted).

### 8.3 Edge types

Examples:
- Report supports incident.
- Incident associated with campaign.
- Indicator observed in incident.
- Source reports threat.
- Threat resembles another threat.
- Incident potentially related to another incident.

Every edge should expose:
- Relationship type.
- Evidence/provenance.
- Confidence or basis, if defined.
- Created/updated time.
- Review state.
- Whether the relationship is AI-suggested or human-reviewed.

Do not use a solid edge for a weak inferred relationship without a visible uncertainty label. Use distinct line styles and labels for confirmed, proposed and rejected relationships.

### 8.4 Graph interactions

- Pan and zoom.
- Select node.
- Select edge.
- Search/filter node types.
- Expand bounded neighborhood.
- Collapse groups.
- Focus mode.
- Open authorized detail panel.
- Reset layout.
- Switch to table/list view.
- Keyboard navigation for graph selection where feasible.

The graph must not load an unbounded network by default. Start with a bounded view and require explicit expansion. Use clustering, progressive loading and node limits.

### 8.5 Graph privacy and access

- Public graph contains only public/publishable entities and relationships.
- Private evidence, reporters and restricted indicators are never included.
- Enterprise graph is tenant-scoped.
- Disclosure and assessment findings require separate permission checks.
- The frontend must not receive hidden fields and merely conceal them visually.

---

## 9. Live simulation canvas

### 9.1 Experience goal

The simulation canvas is a live visualization of server-generated synthetic events. It should make event progression understandable and let users inspect nodes, connections, alerts and metrics.

It is not an attack console and must not execute uncontrolled real-world attacks.

### 9.2 Layout

Recommended desktop composition:
- Main canvas: approximately 65–75% width.
- Right inspector: approximately 25–35%.
- Bottom event timeline: collapsible.
- Top toolbar: run state, scenario, simulation label, elapsed time and controls.
- Metric strip: detection rate, precision/recall where applicable, false positives, false negatives and response latency.

Tablet:
- Canvas above or beside a collapsible inspector.
- Timeline in a bottom drawer or separate panel.

Mobile:
- Simplified 2D canvas or node list.
- Inspector opens as a full-screen sheet.
- Timeline becomes a compact chronological list.
- Do not attempt to fit desktop control density onto a phone.

### 9.3 Node model

Each visual node should have stable identity and display-safe fields:
- `node_id`
- `simulation_id`
- `node_type`
- `label`
- `status`
- `risk_level`
- `visual_position` (visualization coordinates only)
- `last_event_sequence`
- `created_at`
- `updated_at`

Node status examples:
- Idle.
- Active.
- Observed.
- Alerted.
- Blocked.
- Resolved.
- Error.

Risk examples:
- Informational.
- Low.
- Medium.
- High.
- Critical.

Node position is for rendering only. It must not be represented as a real-world geographic location unless a separate approved map dataset explicitly supports that interpretation.

### 9.4 Event contract

Server-generated events should include:
- Unique event ID.
- Simulation ID.
- Monotonic sequence number within the run.
- Server timestamp.
- Event type.
- Related node IDs.
- Scenario step or correlation ID.
- Safe display payload.
- Schema/protocol version.

Event examples:
- Node created.
- Connection established.
- Synthetic signal observed.
- Detection generated.
- Alert raised.
- Action evaluated.
- Node state changed.
- Step completed.
- Simulation paused/resumed.
- Simulation completed/failed.

The browser renders events; it does not invent authoritative detections, results or scores.

### 9.5 Controls

- Start, only when authorized and valid.
- Pause.
- Resume.
- Stop, with confirmation if it ends a run.
- Replay a completed run.
- Change playback speed for replay only.
- Select node.
- Inspect event.
- Filter event types.
- Toggle labels/connection visibility.
- Export approved summary, if permission allows.

Live execution speed must not be changed by a client-side replay-speed control. Replay speed changes only presentation.

### 9.6 Live event delivery and reliability

Recommended architecture:
- Authenticated WebSocket subscription.
- Server-side authorization for each simulation and tenant.
- Sequence numbers and duplicate detection.
- Reconnect and replay from last acknowledged sequence.
- Detect sequence gaps and request resynchronization.
- Bounded client event buffer.
- Server-authoritative run state.
- Explicit stale/disconnected indicator.
- Do not show a “live” badge when the stream is disconnected or stale.

If a stream disconnects:
1. Show connection state.
2. Preserve the last received event and timestamp.
3. Attempt controlled reconnect.
4. Request missing events or a state snapshot.
5. Resume only after sequence continuity is reconciled.
6. Clearly mark unresolved gaps.

### 9.7 Simulation data integrity

- Public educational simulation uses fictional, harmless content.
- Enterprise simulation uses authorized synthetic scenarios.
- Each run is tied to a scenario version and methodology version where relevant.
- Record who initiated the run and its authorization/scope.
- Keep tenant results isolated.
- Mark all simulation output `SIMULATED`.
- Do not allow demo events to contaminate real threat intelligence.
- Keep the event log and result summary consistent with server records.

### 9.8 Motion and visual states

- New node: brief fade/scale-in.
- Active event: restrained pulse.
- Alert: visible label and controlled emphasis, not flashing.
- Blocked: state transition with icon and text.
- Resolved: calm completion state.
- Critical: accessible alert treatment; no strobe or rapid flashing.
- Reduced-motion mode: replace movement with immediate state change and static highlights.

### 9.9 Metrics definitions

Any metric shown must include a tooltip or accessible definition:
- True positive.
- False positive.
- True negative.
- False negative.
- Precision.
- Recall.
- Detection rate.
- Response latency.

Do not display a metric when its denominator, test coverage or data quality is insufficient. Show “Not available” or “Insufficient test data” rather than inventing a value.

---

## 10. Motion, transitions and interaction behavior

### 10.1 Motion principles

Motion should explain:
- Where content came from.
- What changed.
- What is connected.
- Whether a process is running.
- Which object is selected.

Motion should not:
- Delay a user trying to complete a task.
- Conceal information.
- Simulate urgency without a real reason.
- Trigger continuously in the background without value.
- Cause discomfort or make text hard to read.

### 10.2 Motion timing

Suggested starting ranges:
- Micro-interaction: 120–180 ms.
- Menu/popover: 150–220 ms.
- Card/section transition: 180–260 ms.
- Page transition: 200–320 ms.
- Graph/map transitions: context-dependent and interruptible.

Use easing curves consistently. Avoid long cinematic transitions on routine navigation.

### 10.3 Reduced motion

Respect `prefers-reduced-motion`. Provide an in-app reduced-motion setting if the product later supports custom preferences.

When reduced motion is active:
- Disable parallax.
- Remove nonessential camera movement.
- Replace animated graph pulses with static state markers.
- Avoid auto-rotating 3D scenes.
- Keep state changes understandable.
- Do not autoplay decorative video.

### 10.4 Loading and state feedback

Every asynchronous interaction must have:
- Immediate feedback.
- Loading state.
- Success confirmation.
- Actionable error.
- Retry path where safe.
- Duplicate-submit protection.

Do not use a spinner indefinitely. After a reasonable delay, explain that the operation is taking longer and provide safe next steps.

---

## 11. Shared component system

Create reusable components with consistent behavior. Suggested component inventory:

### 11.1 Foundation
- `AppShell`
- `PublicHeader`
- `PublicFooter`
- `EnterpriseShell`
- `EnterpriseSidebar`
- `PageContainer`
- `PageHeader`
- `SectionHeader`
- `Breadcrumbs`
- `ResponsiveGrid`

### 11.2 Navigation and actions
- `PrimaryButton`
- `SecondaryButton`
- `IconButton`
- `NavigationLink`
- `SearchCommand`
- `FilterBar`
- `Tabs`
- `Pagination`
- `DropdownMenu`
- `ConfirmationDialog`

### 11.3 Data display
- `MetricCard`
- `StatusBadge`
- `SeverityBadge`
- `ConfidenceIndicator`
- `SourceProvenance`
- `TimestampLabel`
- `EmptyState`
- `ErrorState`
- `LoadingSkeleton`
- `DataTable`
- `Timeline`
- `ActivityFeed`

### 11.4 Intelligence
- `ThreatCard`
- `ThreatDetailHeader`
- `ThreatFilterPanel`
- `IndiaThreatMap`
- `ThreatGraph`
- `ThreatRelationshipPanel`
- `IndicatorList`

### 11.5 Awareness
- `ArticleCard`
- `ArticleReader`
- `QuizQuestion`
- `QuizProgress`
- `QuizResult`
- `TokenBalance`
- `BadgeGrid`
- `LeaderboardTable`

### 11.6 Lab
- `SimulationCanvas`
- `SimulationToolbar`
- `SimulationNode`
- `SimulationInspector`
- `SimulationTimeline`
- `SimulationMetrics`
- `ConnectionStatus`

### 11.7 Enterprise and Assurance
- `OrganizationSwitcher`
- `TenantContextBanner`
- `AssessmentStatus`
- `AssessmentScopeSummary`
- `VSecScoreCard`
- `CertificationStatus`
- `ConfidentialReportPanel`
- `AgentConnectionStatus`

Components must not contain business authorization logic as the only protection. Backend authorization remains mandatory.

---

## 12. Frontend architecture and implementation conventions

### 12.1 Technology

- Next.js and React.
- JavaScript ES6+ and JSX.
- Tailwind CSS with shared design tokens.
- Three.js / React Three Fiber / Drei only for justified 3D scenes.
- Framer Motion for routine UI transitions where appropriate.
- GSAP only for carefully scoped advanced sequences; avoid overlapping animation systems.
- Recharts or an equivalent accessible chart library for standard charts.
- Zod for runtime input/schema validation where useful.
- JSDoc for documentation and editor assistance.
- Vitest or Jest for unit/component tests.
- Playwright for browser-level tests.

**No TypeScript.** Do not create `.ts` or `.tsx` files, TypeScript configs or TypeScript-only dependencies.

### 12.2 Suggested component directory

```text
frontend/
  app/
    (public)/
      page.js
      intelligence/
      community/
      awareness/
      lab/
      about/
    (auth)/
      sign-in/
      register/
    enterprise/
      layout.js
      overview/
      analytics/
      simulations/
      assessments/
      reports/
      team/
    admin/
  components/
    foundation/
    navigation/
    data-display/
    intelligence/
    awareness/
    lab/
    enterprise/
    assurance/
  features/
    auth/
    reports/
    threats/
    verification/
    awareness/
    simulations/
    assessments/
  hooks/
  lib/
  styles/
    globals.css
    tokens.css
  public/
    images/
    icons/
    map-data/
```

This is a proposed structure. Final routing should be reconciled with the repository architecture in Document 08.

### 12.3 Design tokens

Use centralized tokens. Example CSS:

```css
:root {
  --vs-color-primary: #2563eb;
  --vs-color-ai: #7c3aed;
  --vs-color-network: #0891b2;
  --vs-color-trust: #0d9488;
  --vs-color-success: #16a36a;
  --vs-color-warning: #d97706;
  --vs-color-danger: #dc4c4c;

  --vs-bg-page: #f7f9fc;
  --vs-bg-surface: #ffffff;
  --vs-bg-subtle: #f1f5f9;
  --vs-text-primary: #172033;
  --vs-text-secondary: #526078;
  --vs-border: #e2e8f0;

  --vs-radius-control: 0.75rem;
  --vs-radius-card: 1rem;
  --vs-radius-panel: 1.5rem;

  --vs-space-1: 0.25rem;
  --vs-space-2: 0.5rem;
  --vs-space-3: 0.75rem;
  --vs-space-4: 1rem;
  --vs-space-6: 1.5rem;
  --vs-space-8: 2rem;
}
```

Token names should be semantic. Avoid hardcoding hex values in individual components.

### 12.4 State management

- Keep server state and UI state conceptually separate.
- Server state includes reports, permissions, threat records, simulation events and assessment results.
- UI state includes open menus, selected tabs, filter panel visibility and visualization preferences.
- Never treat a client cache as the authority for access control.
- Clear or partition tenant-specific cached data when organization context changes.
- Prevent stale private data from appearing during account or tenant switching.

### 12.5 3D progressive enhancement

- Load 3D modules only when needed.
- Provide static/2D fallback.
- Use lazy loading and code splitting.
- Cap device pixel ratio where necessary.
- Limit geometry, particle count and draw calls.
- Avoid excessive post-processing.
- Pause or reduce rendering when the scene is off-screen or the tab is inactive.
- Do not make 3D a prerequisite for submitting a report, reading an alert or completing a quiz.

---

## 13. Responsive behavior

### 13.1 Desktop

- Full navigation.
- Multi-column dashboards.
- Map with side panel.
- Graph with inspector.
- Simulation canvas with inspector and timeline.
- Tables with full approved columns.

### 13.2 Tablet

- Compact navigation.
- Two-column cards where space permits.
- Map and graph panels stack or use collapsible side panels.
- Simulation inspector becomes collapsible.
- Tables reduce nonessential columns.

### 13.3 Mobile

- Single-column layout.
- Compact header and accessible menu.
- Primary actions remain easy to reach.
- Filters open in a sheet/drawer.
- Map has a simplified 2D mode and state summary list.
- Graph defaults to list/relationship view where needed.
- Simulation uses a simplified 2D representation and event list.
- Tables become row cards or controlled horizontal scrolling.
- Avoid hover-only interactions.
- Touch targets should generally be at least 44 × 44 CSS px.

### 13.4 Responsive acceptance

No horizontal page overflow at supported viewport sizes. No essential content may be available only on hover. Text, controls and visualizations must remain usable at browser zoom up to 200%, subject to the chosen layout and tested browser support.

---

## 14. Accessibility requirements

Target **WCAG 2.2 AA** as the design and implementation goal. This is a target, not a claim of compliance.

Requirements:
- Semantic HTML landmarks and headings.
- Keyboard access to all interactive functions.
- Visible focus indicator.
- Logical focus order.
- Accessible names for icon-only buttons.
- Labels and instructions for form fields.
- Error summaries and field-level error association.
- Sufficient text and non-text contrast.
- Status communicated with text/icon, not colour alone.
- Reduced-motion support.
- Screen-reader alternatives for map, graph and simulation.
- Captions/transcripts for meaningful audio/video if introduced.
- Dialog focus management and escape behavior where appropriate.
- No keyboard traps.
- Charts provide data summaries or tables.
- Graph nodes/edges have an accessible list/relationship alternative.
- Map has a state list and textual statistics alternative.
- Simulation timeline has an event list independent of animation.

Accessibility must be tested with keyboard-only navigation, at least one screen reader/browser combination and automated checks. Automated tools alone cannot prove conformance.

---

## 15. Privacy, trust and content safety UX

The UI must make privacy and trust controls understandable.

### 15.1 Public reports
- Explain public vs private fields before submission.
- Default reporter identity to private unless an explicit, justified opt-in exists.
- Show evidence access explanation.
- Warn against uploading credentials and unrelated personal data.
- Provide correction/appeal route.

### 15.2 Intelligence
- Display provenance and review status.
- Distinguish an AI suggestion from a human decision.
- Explain uncertainty.
- Do not present allegations as established fact.
- Show correction/report-issue mechanisms.

### 15.3 Enterprise
- Clearly label private workspace.
- Show active organization context.
- Explain who can access reports and assessments.
- Require explicit confirmation for sensitive exports or destructive actions.
- Avoid cross-tenant suggestions, notifications or cached data.

### 15.4 Assurance
- Label assessment scope and methodology.
- Explain what a score means and does not mean.
- Show confidentiality state.
- Ask for explicit publication consent.
- Never imply that participation automatically means certification.
- Explain certification expiry and revocation status.

---

## 16. UX states and error handling

Every feature must define the following states before implementation:

1. Initial loading.
2. Loaded with data.
3. Loaded with no data.
4. Partial data.
5. Stale data.
6. Permission denied.
7. Authentication required.
8. Validation error.
9. Network disconnected.
10. Server error.
11. Rate limited.
12. Processing/pending.
13. Completed.
14. Cancelled.
15. Expired or archived.

Examples:
- Empty threat feed: explain no matching public records were found; offer filter reset.
- No assessment: say “Not assessed,” not zero.
- No permission: explain access is restricted without revealing private resource details.
- Stale data: show last updated timestamp.
- Failed evidence upload: preserve safe form state and allow retry without duplicate submission.
- Simulation disconnected: show last event sequence and reconnection status.
- Missing visualization support: provide a useful 2D/list fallback.

---

## 17. Performance and reliability budgets

These are proposed engineering targets to validate on representative devices and networks, not guaranteed service levels.

### 17.1 General web experience

- Prioritize good Core Web Vitals.
- Target LCP ≤ 2.5 seconds at the 75th percentile for key public pages.
- Target INP ≤ 200 ms at the 75th percentile.
- Target CLS ≤ 0.1 at the 75th percentile.
- Keep critical route JavaScript lean; establish actual budgets after baseline measurement.
- Lazy-load heavy maps, graph engines and 3D scenes.
- Optimize fonts and images.
- Reserve layout space for asynchronous content.

### 17.2 Visualization performance

- Provide a static or 2D fallback.
- Avoid unbounded graph rendering.
- Cluster large graphs and fetch bounded neighborhoods.
- Cap active animation and particle counts.
- Pause hidden/off-screen scenes.
- Use server-side aggregation.
- Keep event buffers bounded and implement backpressure.
- Avoid rendering every incoming event as a separate expensive React update; batch visual updates where appropriate without losing event integrity.

### 17.3 Measurement

Record:
- Route-level load performance.
- Web Vitals.
- Visualization initialization time.
- Frame rate on representative devices.
- Graph node/edge counts.
- WebSocket reconnect and sequence-gap rates.
- Client errors.
- Accessibility test outcomes.

Do not claim performance targets met until measured.

---

## 18. Content and microcopy standards

Use direct, calm, specific language.

Preferred:
- “AI analysis suggests a possible relationship.”
- “This report is awaiting human review.”
- “No public assessment is available.”
- “Live data last updated at…”
- “This is synthetic simulation data.”
- “This organization has not been assessed.”

Avoid:
- “AI verified this company.”
- “100% safe.”
- “This company is fraudulent” without a legally and evidentially approved basis.
- “Live attack” for a replay or static visualization.
- “Certified” before formal approval.
- “Zero risk.”
- “Guaranteed protection.”

Use “threat,” “incident,” “report,” “campaign,” “vulnerability” and “assessment finding” precisely. They are not interchangeable.

---

## 19. User journeys

### Journey A — Visitor explores intelligence
1. Opens homepage.
2. Understands the platform from the hero.
3. Sees live/demo data mode clearly.
4. Explores state-level map.
5. Opens a public threat.
6. Reviews provenance, status and protective advice.
7. Shares or saves public information if supported.

**Success:** visitor can interpret the record without confusing AI analysis with verification.

### Journey B — User submits a report
1. Signs in.
2. Opens report flow.
3. Selects category.
4. Enters sanitized description.
5. Adds safe evidence.
6. Reviews privacy.
7. Submits.
8. Receives reference and status.
9. Tracks updates.

**Success:** report is submitted once, evidence remains private, and status is not misrepresented.

### Journey C — User completes awareness quiz
1. Opens article.
2. Reads content.
3. Starts five-question quiz.
4. Answers questions.
5. Submits.
6. Sees score and explanations.
7. If 4/5 or better, receives eligible tokens once.
8. Sees progress/badge update.

**Success:** server records a valid attempt and token ledger entry without duplicate reward.

### Journey D — Enterprise runs a simulation
1. Signs in and enters authorized organization workspace.
2. Selects approved scenario.
3. Confirms scope.
4. Starts run.
5. Watches synthetic events and node states.
6. Inspects alerts and event timeline.
7. Views server-produced metrics.
8. Exports an approved report if authorized.

**Success:** simulation is authorized, visibly synthetic, tenant-private and traceable.

### Journey E — Organization completes assessment
1. Registers product and proves authorization.
2. Defines scope.
3. Reviews methodology.
4. Deploys company-hosted agent.
5. Runs synthetic scenarios.
6. Receives confidential results.
7. Remediates findings.
8. Retests.
9. Receives independent review decision.
10. Explicitly consents to any public disclosure.

**Success:** no public score appears without consent; no certification appears without passing criteria and formal approval.

---

## 20. Design acceptance criteria

Document 10 can be considered ready to guide implementation when:

- [ ] Confirmed product design decisions are reflected.
- [ ] Public and enterprise navigation are defined.
- [ ] Homepage sequence is defined.
- [ ] Real and demo data presentation rules are explicit.
- [ ] Multi-colour semantic palette is documented.
- [ ] Typography, spacing, surfaces and component conventions are documented.
- [ ] India map scope, interactions, privacy and fallback are documented.
- [ ] Threat graph node/edge semantics and bounded rendering are documented.
- [ ] Live simulation layout, event model, controls and reconnect behavior are documented.
- [ ] Responsive behavior is defined for desktop, tablet and mobile.
- [ ] Accessibility requirements and alternatives are defined.
- [ ] Loading, empty, error, permission and offline states are defined.
- [ ] Privacy, verification and certification language is defined.
- [ ] JavaScript-only implementation constraint is explicit.
- [ ] User journeys and acceptance criteria are documented.
- [ ] Design tokens and component inventory are ready for implementation.
- [ ] Open questions are recorded rather than silently guessed.

---

## 21. Open decisions and items requiring validation

These are intentionally not fabricated as settled facts:

1. Final logo and brand mark — product owner will design.
2. Final font family and licensed asset strategy.
3. Final colour contrast adjustments after testing.
4. Exact map data provider and India state boundary dataset licensing.
5. Aggregation thresholds and suppression rules for public map counts.
6. Whether state-level connection arcs have sufficient reliable data for launch.
7. Exact public threat metrics and their definitions.
8. Final charting and graph libraries after prototype benchmarking.
9. Supported minimum browsers and device classes.
10. Exact image, evidence and visualization size limits.
11. Final mobile navigation pattern after wireframe testing.
12. Final motion library decision and bundle-size impact.
13. Enterprise role matrix and screen-level permission mapping.
14. Final content design and localization strategy.
15. Reward/leaderboard privacy and anti-abuse policy.
16. Final accessibility audit scope and assistive technology matrix.
17. Performance budgets after an instrumented prototype.
18. Whether a dark theme will be added later. Light is the confirmed initial theme; do not delay the first release for dark mode.

---

## 22. What You Must Do

This section converts the specification into concrete work for the solo developer.

### Phase 1 — Prepare the design workspace

1. Create or update the design workspace in Figma or your chosen design tool.
2. Create pages/sections:
   - `00 — Foundations`
   - `01 — Components`
   - `02 — Public Platform`
   - `03 — Intelligence Visualizations`
   - `04 — Awareness`
   - `05 — Security Lab`
   - `06 — Enterprise`
   - `07 — Assurance`
   - `08 — Responsive`
   - `09 — Prototype and QA`
3. Create colour, typography, spacing, radius and elevation tokens from this document.
4. Keep your logo as a replaceable asset; do not hardwire a temporary mark into every component.

**Expected output:** a design file with foundations and page organization.

### Phase 2 — Design the critical screens first

Create desktop, tablet and mobile wireframes for:
1. Homepage.
2. Threat intelligence listing.
3. Threat detail.
4. Report submission.
5. Awareness article and quiz.
6. Public educational simulation.
7. Enterprise overview.
8. Live enterprise simulation.
9. Assurance assessment overview.
10. Moderator review queue.

**Expected output:** wireframes with content hierarchy, navigation, primary actions and key states.

### Phase 3 — Prototype the difficult visualizations

Prototype these separately before integrating them into the full application:
1. India state-level map.
2. Connected threat graph.
3. Live simulation canvas.

For each prototype:
- Test data loading.
- Test keyboard and non-visual alternatives.
- Test mobile fallback.
- Test empty and error states.
- Test with realistic data volume.
- Confirm no private or synthetic data is misrepresented.

**Expected output:** three bounded prototypes with documented limitations and performance observations.

### Phase 4 — Build the frontend foundation

1. Create the Next.js app using JavaScript.
2. Configure Tailwind and shared design tokens.
3. Build public and enterprise app shells.
4. Implement responsive navigation.
5. Build shared buttons, inputs, cards, badges, alerts, dialogs and tables.
6. Add loading, empty, error and permission states.
7. Add linting, formatting and test scripts.
8. Verify no TypeScript files or TypeScript configuration have been introduced.

**Expected output:** reusable frontend foundation, not yet a complete product.

### Phase 5 — Integrate real product behavior

1. Connect screens to authorized backend APIs.
2. Implement role-aware navigation while enforcing permissions server-side.
3. Connect map to approved aggregated data.
4. Connect graph to permission-filtered relationship data.
5. Connect simulation canvas to authenticated server event streams.
6. Connect evidence forms to private Supabase Storage workflows.
7. Connect awareness rewards to server-authoritative quiz and token records.
8. Connect Assurance screens to confidential assessment data and publication consent.

**Expected output:** functional flows with backend authorization and data provenance.

### Phase 6 — Validate before pilot

- [ ] Keyboard-only test.
- [ ] Screen reader smoke test.
- [ ] Automated accessibility scan.
- [ ] Contrast checks for all semantic states.
- [ ] 200% zoom review.
- [ ] Desktop/tablet/mobile layout checks.
- [ ] Reduced-motion test.
- [ ] WebGL-unavailable fallback test.
- [ ] Slow network and offline tests.
- [ ] Real/demo data separation test.
- [ ] Tenant-switching and cross-tenant leakage tests.
- [ ] Public map aggregation/privacy review.
- [ ] Simulation sequence-gap/reconnect tests.
- [ ] Evidence access authorization tests.
- [ ] Performance measurements on representative devices.

**Expected output:** QA evidence, defects list, remediation record and release recommendation.

### Suggested first design sprint

| Work item | Deliverable |
|---|---|
| Build colour/type/spacing foundations | Design tokens |
| Homepage desktop wireframe | Homepage structure |
| Homepage mobile wireframe | Responsive behavior |
| Threat listing/detail wireframes | Intelligence UX |
| Map interaction prototype | Map behavior and fallback |
| Review with acceptance criteria | Design issues and decisions |

Do not start by building the most complicated 3D scene. Establish the information hierarchy and reusable design foundation first. The 3D work should reinforce a coherent product, not become a separate science project.

---

## 23. Definition of done and status discipline

A screen is not “done” merely because it looks correct in one screenshot.

For each screen, track:
- Designed.
- Wireframed.
- Prototyped.
- Implemented.
- Functional.
- Responsive-tested.
- Accessibility-tested.
- Security-reviewed where relevant.
- Performance-measured.
- Approved for pilot.

Use honest status labels:
- **Proposed:** design recommendation only.
- **Designed:** screen specification/wireframe exists.
- **Prototyped:** interactive prototype exists.
- **Implemented:** code exists.
- **Tested:** named tests have passed.
- **Reviewed:** appropriate human review completed.
- **Pilot-approved:** release gates have been met.

### Current document status

Document 10 is a proposed UI/UX design and experience baseline. No Figma screens, frontend components, map, graph, simulation canvas, accessibility audit or performance test are claimed to have been completed by this document.

---

## 24. Recommended next deliverable

**Document 11 — Screen Inventory, Wireframe Blueprint and Interaction Specifications**

It should translate this design system into a page-by-page build blueprint:
- Exact screens and routes.
- Screen sections and component hierarchy.
- Interaction-by-interaction behavior.
- Forms and validation rules.
- Loading/empty/error/permission states per screen.
- Responsive variants.
- Data required from each API.
- Role and permission visibility.
- Acceptance tests for each screen.
- Implementation priority and dependencies.

This is the bridge between product design and actual frontend implementation.
