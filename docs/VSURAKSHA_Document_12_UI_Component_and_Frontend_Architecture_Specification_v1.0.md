# V**SURAKSHA** — Document 12
## UI Component and Frontend Architecture Specification

**Document ID:** VSURAKSHA-FE-12  
**Version:** 1.0  
**Status:** Proposed frontend engineering baseline  
**Prepared:** 7 December 2026  
**Depends on:** Documents 07–11

> **Status integrity:** This document defines an implementation architecture. It does not claim that the repository, components, authentication integration, tests, or deployment have been created or validated.

---

# 1. Purpose and engineering outcomes

This specification translates the V**SURAKSHA** screen inventory and design system into a maintainable frontend architecture for a solo developer.

The frontend must:
- Deliver public, authenticated, enterprise and reviewer experiences.
- Use **JavaScript only**: `.js`, `.jsx`, `.mjs`, `.cjs`. TypeScript files are prohibited.
- Keep authorization decisions on the server.
- Prevent tenant data from leaking during navigation, organization switching, caching or realtime subscriptions.
- Use consistent design tokens and accessible shared components.
- Present real verified intelligence and demo data distinctly.
- Render India map, threat graph and simulation visualizations without making the entire application dependent on 3D.
- Remain testable and understandable as the product grows.

# 2. Confirmed technical direction

| Layer | Selected direction |
|---|---|
| Framework | Next.js App Router |
| UI | React |
| Language | JavaScript ES2022+ |
| Styling | Tailwind CSS plus CSS variables/design tokens |
| Forms | React Hook Form where useful; native form semantics |
| Client validation | Zod schemas in JavaScript |
| Server validation | FastAPI/Pydantic; frontend validation is not trusted |
| Data | REST API to FastAPI; PostgreSQL through backend |
| Identity | Supabase Auth, with server-validated sessions |
| Visualization | Recharts for ordinary charts; React Three Fiber/Three.js selectively |
| Motion | CSS transitions first; Framer Motion/GSAP selectively |
| Realtime | Authenticated WebSocket client for authorized simulation events |
| Unit/component tests | Vitest and React Testing Library |
| Browser tests | Playwright |
| Accessibility | Automated checks plus manual keyboard/screen-reader review |
| Monitoring | Sentry and OpenTelemetry integration as approved |
| Repository | GitHub |
| Development | Windows + WSL2 + VS Code + Podman Desktop preference |

**Architectural rule:** The browser calls the application API. It does not connect directly to PostgreSQL, hold Supabase service-role credentials, decide certification, or authorize access to private objects.

# 3. Non-negotiable frontend rules

1. No TypeScript or TSX.
2. No service-role keys, private signing keys, agent credentials or backend secrets in browser bundles.
3. No client-only authorization for protected resources.
4. No direct database access from ordinary browser components.
5. No raw evidence URLs persisted in public HTML or analytics events.
6. No sensitive report content in query strings, browser logs or error telemetry.
7. No cross-tenant cache reuse.
8. No fabricated simulation events or client-calculated authoritative assessment results.
9. No unlabeled demo data.
10. No inaccessible canvas-only interaction.
11. No giant page components that combine routing, fetching, authorization, forms and visualization.
12. No “success” state until the server confirms the action.
13. No use of local storage for long-lived access tokens as a shortcut.
14. All mutations must handle pending, success, validation, authorization and network-failure states.
15. All important user actions must be traceable to a backend operation and test.

# 4. Recommended repository structure

This is a proposed starting structure. Keep the first implementation a modular monolith; do not create a frontend micro-frontend system.

```text
vsuraksha/
├── apps/
│   └── web/
│       ├── public/
│       │   ├── images/
│       │   ├── icons/
│       │   └── fonts/
│       ├── src/
│       │   ├── app/
│       │   │   ├── (public)/
│       │   │   │   ├── page.jsx
│       │   │   │   ├── threat-intelligence/
│       │   │   │   ├── community/
│       │   │   │   ├── awareness/
│       │   │   │   ├── security-lab/
│       │   │   │   ├── certifications/
│       │   │   │   └── about/
│       │   │   ├── (auth)/
│       │   │   │   ├── sign-in/
│       │   │   │   ├── sign-up/
│       │   │   │   └── forgot-password/
│       │   │   ├── (protected)/
│       │   │   │   ├── account/
│       │   │   │   ├── reports/
│       │   │   │   ├── my/
│       │   │   │   └── onboarding/
│       │   │   ├── enterprise/
│       │   │   ├── assurance/
│       │   │   ├── admin/
│       │   │   ├── 403/
│       │   │   ├── not-found.jsx
│       │   │   ├── error.jsx
│       │   │   ├── global-error.jsx
│       │   │   ├── layout.jsx
│       │   │   └── globals.css
│       │   ├── components/
│       │   │   ├── ui/
│       │   │   ├── layout/
│       │   │   ├── feedback/
│       │   │   ├── forms/
│       │   │   ├── data-display/
│       │   │   ├── maps/
│       │   │   ├── graphs/
│       │   │   └── simulation/
│       │   ├── features/
│       │   │   ├── auth/
│       │   │   ├── reports/
│       │   │   ├── threats/
│       │   │   ├── verification/
│       │   │   ├── awareness/
│       │   │   ├── lab/
│       │   │   ├── enterprise/
│       │   │   └── assurance/
│       │   ├── hooks/
│       │   ├── lib/
│       │   │   ├── api/
│       │   │   ├── auth/
│       │   │   ├── config/
│       │   │   ├── errors/
│       │   │   ├── format/
│       │   │   ├── security/
│       │   │   └── validation/
│       │   ├── providers/
│       │   ├── styles/
│       │   └── test/
│       ├── .env.example
│       ├── eslint.config.mjs
│       ├── next.config.mjs
│       ├── package.json
│       └── jsconfig.json
├── services/
│   └── api/                  # FastAPI service (separate specification)
├── packages/
│   └── contracts/            # Optional shared JSON schemas/OpenAPI artifacts
├── docs/
├── infra/
└── README.md
```

## 4.1 Route group guidance

- `(public)`, `(auth)` and `(protected)` are organizational route groups; their names do not appear in the URL.
- Enterprise and admin routes should have explicit layouts and server-side access checks.
- Avoid duplicating the same page in multiple route groups. Share feature components and layouts.
- Keep route `page.jsx` files thin. Put domain-specific UI and data orchestration in feature modules.
- Use Next.js Server Components by default; add Client Components only for interactivity, browser APIs, local state or realtime connections.

## 4.2 Feature folder convention

Example:

```text
features/reports/
├── components/
│   ├── report-form.jsx
│   ├── report-status-timeline.jsx
│   ├── report-list.jsx
│   └── evidence-upload-field.jsx
├── hooks/
│   ├── use-report.js
│   └── use-report-submission.js
├── api/
│   └── reports-api.js
├── schemas/
│   └── report-schema.js
├── utils/
│   └── report-formatters.js
└── index.js
```

Keep feature-specific code inside its feature. Promote a component into `components/ui` only when it is genuinely reusable and has stable semantics.

# 5. Server Components and Client Components

## 5.1 Default to Server Components

Use Server Components for:
- Public page shells.
- Initial public feed data.
- Threat detail content.
- Article content.
- Server-validated account and workspace context.
- Protected page entry checks.
- SEO metadata and static content.

Benefits:
- Less JavaScript shipped to the browser.
- Server-side access checks can happen before rendering sensitive content.
- Better initial content delivery.
- Less duplicated data-fetching logic.

## 5.2 Use Client Components when necessary

Use Client Components for:
- Interactive filters and dialogs.
- Form state and client-side validation.
- Quiz interaction.
- Map, graph and simulation visualization.
- Realtime WebSocket subscriptions.
- Interactive charts.
- Accessible menus and tabs.

Keep client boundaries as low in the component tree as practical. Do not mark an entire route as client-rendered merely because one visualization needs interaction.

## 5.3 Server/client boundary rules

- Never pass secrets or privileged server objects to Client Components.
- Pass only the minimum display DTO required.
- Do not serialize raw evidence metadata unless the user is authorized and the UI needs it.
- Avoid sending full internal records to the browser and hiding fields with CSS.
- Use explicit response DTOs for public, reporter, moderator and enterprise views.

# 6. Layout architecture

Create four main shells:

1. `PublicLayout`
2. `AuthLayout`
3. `AccountLayout`
4. `EnterpriseLayout`
5. `ReviewerLayout`

The account and reviewer experiences may share foundational navigation components but should not share a confusing permission context.

## 6.1 PublicLayout

Responsibilities:
- Public header/footer.
- Public navigation.
- Page-width and responsive container.
- Consent and legal links where applicable.
- Public metadata.

It must not fetch or expose private user or enterprise records.

## 6.2 AuthLayout

Responsibilities:
- Focused authentication experience.
- Accessible form layout.
- Recovery and verification context.
- Clear route back to public site.

Do not include unnecessary marketing animations that distract from authentication.

## 6.3 AccountLayout

Responsibilities:
- Account navigation.
- Session-aware account context.
- User-specific routes.
- Safe sign-out behavior.

## 6.4 EnterpriseLayout

Responsibilities:
- Organization identity and selected workspace.
- Tenant-scoped navigation.
- Workspace membership context.
- Confidentiality banner.
- Organization switching.

On organization change:
1. Request server authorization for the selected organization.
2. Enter a loading/transition state.
3. Clear tenant-specific client caches and subscriptions.
4. Fetch new tenant context.
5. Render the new tenant only after authorization succeeds.
6. If access fails, clear the selected tenant context and show a safe error.

Never briefly render cached data from the previous organization.

## 6.5 ReviewerLayout

Responsibilities:
- Review/assessment queue navigation.
- Assignment and reviewer identity context.
- Conflict-of-interest affordances.
- Restricted-data warning.
- Audit-friendly action surfaces.

# 7. Component architecture and ownership

## 7.1 Component layers

| Layer | Responsibility | Examples |
|---|---|---|
| Design primitives | Consistent visual building blocks | Button, Input, Card, Badge |
| Composite UI | Reusable interaction patterns | Dialog, FilterBar, DataTable |
| Domain components | Product-specific presentation | ThreatCard, QuizQuestion |
| Feature modules | Domain workflows | ReportSubmission, AssessmentWorkspace |
| Route composition | Page-specific assembly | ThreatFeedPage |
| Layouts | Navigation and workspace context | PublicLayout, EnterpriseLayout |

## 7.2 Naming conventions

- React components: `PascalCase`.
- Hooks: `useSomething`.
- Utility functions: `camelCase`.
- Constants: `UPPER_SNAKE_CASE` when appropriate.
- Files: kebab-case, e.g. `threat-card.jsx`.
- One principal component per file unless a small group is tightly coupled.
- Export named components by default; use default exports where Next.js route conventions require them.

## 7.3 Avoid component anti-patterns

Avoid:
- Components with dozens of unrelated props.
- A single `Dashboard.jsx` containing all business areas.
- Direct `fetch()` calls scattered through render components.
- Role checks copied inconsistently across pages.
- Data formatting duplicated in multiple components.
- One giant global context containing every API response.
- UI state being treated as authoritative workflow state.
- Overusing global state for values that belong in a URL or local component.

# 8. Design tokens and styling architecture

Document 10 defines the proposed visual language. Implement it with CSS custom properties and Tailwind utilities.

Example:

```css
:root {
  color-scheme: light;
  --color-primary: #2563eb;
  --color-ai: #7c3aed;
  --color-network: #0891b2;
  --color-verified: #0d9488;
  --color-success: #16a36a;
  --color-warning: #d97706;
  --color-critical: #dc4c4c;
  --color-text: #1e293b;
  --color-muted: #475569;
  --color-surface: #ffffff;
  --color-surface-soft: #f8fafc;
  --color-border: #e2e8f0;
}
```

These values are proposed tokens, not yet contrast-validated.

Rules:
- Components consume tokens rather than hardcoded one-off colours.
- Semantic status uses both text and colour.
- Keep spacing, radii, shadows and typography on a documented scale.
- Prefer CSS layout and transforms over expensive animation libraries for routine transitions.
- Do not use colour alone to communicate verified, warning, critical or demo status.
- Avoid excessive gradients and glass effects that reduce readability.
- Support reduced motion.

# 9. Data fetching and API client architecture

## 9.1 One API boundary

Create a centralized API client under `lib/api/`. Feature modules call typed-by-convention JavaScript functions with documented JSDoc shapes; do not scatter endpoint strings and header logic across components.

Example structure:

```text
lib/api/
├── api-client.js
├── api-error.js
├── request-id.js
└── response-parser.js

features/threats/api/
└── threats-api.js
```

## 9.2 API client responsibilities

- Resolve the configured API base URL.
- Attach the approved session credential using the chosen secure session strategy.
- Add request/correlation IDs where appropriate.
- Set content type correctly.
- Parse JSON and non-JSON errors safely.
- Normalize API errors.
- Handle 401/403 without leaking data.
- Support `AbortSignal` for cancellation.
- Avoid logging request bodies that may contain sensitive information.
- Never retry non-idempotent mutations blindly.
- Support idempotency keys for appropriate create operations.

## 9.3 Example API client (illustrative)

```js
// lib/api/api-client.js

export class ApiError extends Error {
  constructor(message, { status, code, requestId, details } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status ?? null;
    this.code = code ?? "UNKNOWN_ERROR";
    this.requestId = requestId ?? null;
    this.details = details ?? null;
  }
}

export async function apiRequest(path, options = {}) {
  const {
    method = "GET",
    headers = {},
    body,
    signal,
    credentials = "include",
  } = options;

  const response = await fetch(
    `${process.env.NEXT_PUBLIC_API_BASE_URL}${path}`,
    {
      method,
      headers: {
        Accept: "application/json",
        ...(body instanceof FormData ? {} : { "Content-Type": "application/json" }),
        ...headers,
      },
      body:
        body == null
          ? undefined
          : body instanceof FormData
            ? body
            : JSON.stringify(body),
      credentials,
      signal,
      cache: "no-store",
    }
  );

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json().catch(() => null)
    : await response.text().catch(() => "");

  if (!response.ok) {
    throw new ApiError(
      payload?.error?.message || "The request could not be completed.",
      {
        status: response.status,
        code: payload?.error?.code,
        requestId: response.headers.get("x-request-id"),
        details: payload?.error?.details,
      }
    );
  }

  return payload;
}
```

**Important integration notes:**
- This is an illustrative starting point, not a production-ready authentication implementation.
- `NEXT_PUBLIC_API_BASE_URL` is public configuration only; it must never contain a secret.
- `credentials: "include"` is appropriate only if the backend and session design intentionally use secure cookies and correct CORS/CSRF controls.
- If the chosen Supabase Auth integration uses another session strategy, implement it consistently and document token handling.
- Do not set `cache: "no-store"` indiscriminately for all public static content; choose cache policy per endpoint and data classification.
- Add CSRF protections for cookie-authenticated state-changing requests.
- Validate redirect and origin behavior.
- Do not return raw internal exception details to the browser.

## 9.4 Feature API modules

Example:

```js
// features/threats/api/threats-api.js
import { apiRequest } from "@/lib/api/api-client";

export function getThreats(params = {}, options = {}) {
  const query = new URLSearchParams();

  if (params.cursor) query.set("cursor", params.cursor);
  if (params.category) query.set("category", params.category);
  if (params.status) query.set("status", params.status);
  if (params.search) query.set("search", params.search);

  const suffix = query.size ? `?${query.toString()}` : "";
  return apiRequest(`/threats${suffix}`, options);
}

export function getThreatById(threatId, options = {}) {
  return apiRequest(`/threats/${encodeURIComponent(threatId)}`, options);
}
```

Use URL encoding for path values and query parameter APIs for filters. The final API paths must match Document 14 and the OpenAPI contract.

# 10. State management strategy

Do not introduce a large state-management framework before the product needs it.

Use the smallest appropriate state owner:

| State | Recommended location |
|---|---|
| Open dialog, expanded card | Local component state |
| Form values and validation | Form library/local state |
| Search/filter/sort that should be shareable | URL query parameters |
| Current authenticated identity | Server session/context |
| Current organization | Server-authorized workspace context |
| Public feed data | Server fetch or query cache |
| Simulation live events | Dedicated simulation state store |
| Temporary visualization selection | Local state |
| Durable workflow status | Backend |
| Token balance and assessment score | Backend-derived response |

## 10.1 Context providers

Keep providers focused:
- `AuthProvider` only if client components need a safe session summary.
- `WorkspaceProvider` for selected organization context, not as a substitute for server authorization.
- `ThemeProvider` only if theme switching is supported; initial product direction is light-first.
- `RealtimeProvider` only if shared connection lifecycle is genuinely needed.

Do not put large report bodies, evidence metadata, all enterprise incidents or every simulation event into a global React context.

## 10.2 Query/cache library

A query cache library such as TanStack Query may be introduced when multiple screens need shared client-side fetching, caching, invalidation and pagination. It is optional at the earliest stage.

If adopted:
- Include tenant identity in every tenant-scoped query key.
- Clear tenant-scoped cache on organization switch and sign-out.
- Never cache confidential results in a shared/public cache.
- Use short freshness windows for changing statuses.
- Do not optimistically update sensitive workflow decisions.
- Invalidate related queries after server-confirmed mutations.

# 11. Authentication and route protection

## 11.1 Identity flow

Supabase Auth is the selected identity service. The exact Next.js session integration must be chosen and implemented with current supported SDK guidance.

Required conceptual flow:
1. User signs in through the approved identity flow.
2. Session is established securely.
3. Server validates session/JWT with expected issuer, audience, expiry and subject.
4. Backend loads authoritative account, role and organization membership.
5. Backend authorizes each requested resource/action.
6. Frontend receives only a safe user/session summary.

Never trust a role, tenant ID, permission list or certification authority supplied by the browser.

## 11.2 Protected route behavior

- Use server-side checks for protected page data.
- Use middleware only for coarse navigation/session handling where appropriate; do not treat it as the only security control.
- Backend endpoints repeat authorization checks.
- A client hook such as `useCurrentUser()` is for display convenience, not security enforcement.
- Redirect only to validated internal paths.
- Show 403/404 states without revealing restricted record existence.

## 11.3 Session handling

- Prefer secure, HttpOnly, SameSite cookies where the selected integration supports them.
- Protect cookie-authenticated mutations against CSRF.
- Never write service-role secrets or agent private keys to browser storage.
- Do not place access tokens in URLs.
- Revoke or invalidate session state after sign-out.
- Sensitive account actions may require recent authentication.

# 12. Tenant isolation in the frontend

Tenant isolation is a backend/database responsibility, but frontend mistakes can still expose stale data.

Required client safeguards:
1. Every tenant query key includes the authorized organization identifier.
2. Organization switching clears old tenant data before rendering the new workspace.
3. WebSocket subscriptions are closed on tenant switch and sign-out.
4. Realtime subscriptions are recreated only after server authorization.
5. A tenant ID in a URL is a selector, not proof of access.
6. Export/download actions call the backend and recheck permissions.
7. Browser history restoration must not show stale confidential data after logout or tenant switch.
8. Error telemetry must not capture private response bodies.

Example query-key convention:

```js
export const enterpriseKeys = {
  root: ["enterprise"],
  overview: (organizationId, period) => [
    "enterprise",
    organizationId,
    "overview",
    period,
  ],
  incidents: (organizationId, filters) => [
    "enterprise",
    organizationId,
    "incidents",
    filters,
  ],
};
```

This convention helps cache separation. It does not enforce security.

# 13. Forms and validation

## 13.1 Form architecture

For simple forms, native React state may be enough. For multi-step forms and complex validation, use React Hook Form with Zod.

Example schema:

```js
// features/reports/schemas/report-schema.js
import { z } from "zod";

export const reportSchema = z.object({
  category: z.string().min(1, "Choose a report category."),
  title: z
    .string()
    .trim()
    .min(5, "Enter a more descriptive title.")
    .max(140, "Keep the title under 140 characters."),
  description: z
    .string()
    .trim()
    .min(30, "Add enough detail for the review team.")
    .max(10000, "The description is too long."),
  eventDate: z.string().optional(),
  region: z.string().max(120).optional(),
});
```

This is a frontend usability schema only. The backend must independently validate and enforce policy. The actual allowed categories, limits and date rules must be reconciled with the API contract.

## 13.2 Multi-step forms

- Keep one authoritative form state for the active form.
- Validate the current step before moving forward.
- Preserve valid input when navigating backward.
- Revalidate on submit.
- Prevent duplicate submission.
- Show server field errors beside fields.
- Avoid storing sensitive drafts in local storage by default.
- If draft persistence is needed, use an authenticated server-side draft with an explicit retention policy.

## 13.3 Upload forms

- Upload to private Supabase Storage through a controlled authorization flow.
- Frontend may request a signed upload authorization, but the backend must decide who can upload and to which object path.
- Do not expose service-role keys.
- Validate MIME type and file size on both client and server.
- Server must inspect actual file content and scan where supported.
- Keep upload lifecycle states: selected, uploading, uploaded/pending scan, accepted, rejected, failed, removed.
- Reconcile object uploads that succeed while database writes fail.

# 14. Visualization architecture

Visualizations should be isolated feature components with explicit input contracts. They must not own authoritative business logic.

## 14.1 India intelligence map

Proposed component:

```text
IndiaThreatMap
├── MapCanvas
├── StateAggregateLayer
├── RegionalConnectionLayer
├── MapLegend
├── MapFilterPanel
├── TimelineControl
├── StateSummaryPanel
└── AccessibleStateList
```

Requirements:
- State-level aggregates only in the initial version.
- No district/city drill-down in the initial product.
- Each aggregate includes time window, source/provenance, freshness and demo/live classification.
- Apply minimum aggregation thresholds before rendering.
- State selection opens a summary panel with safe aggregate data.
- Connections must not imply causation or origin without evidence.
- Provide keyboard-accessible state list and textual summary.
- Support reduced motion and a static fallback.
- Avoid loading a heavy 3D map on small devices unless performance testing supports it.

## 14.2 Threat graph

Proposed component:

```text
ThreatGraph
├── GraphViewport
├── NodeLayer
├── EdgeLayer
├── GraphToolbar
├── SelectionInspector
├── ProvenancePanel
└── AccessibleRelationshipList
```

Requirements:
- Nodes and edges are sourced from authorized server data.
- Each node has a stable domain identifier.
- Relationship type and provenance are available in the inspector.
- Distinguish confirmed relationships from AI-suggested relationships.
- Bound node/edge counts and provide server-side filtering.
- Do not expose restricted indicators or private organization links in public graphs.
- Selection must be possible through a list/search alternative.
- Avoid treating visual proximity as evidence of a relationship.

## 14.3 Live simulation canvas

Proposed component:

```text
SimulationWorkspace
├── SimulationHeader
├── SimulationCanvas
│   ├── NetworkNodeLayer
│   ├── ConnectionLayer
│   └── EventHighlightLayer
├── SimulationMetrics
├── EventTimeline
├── EventInspector
├── SimulationControls
└── AccessibleEventList
```

Responsibilities:
- Subscribe to authorized run events.
- Validate event shape and sequence before display.
- Maintain a bounded in-memory event window.
- Highlight nodes associated with selected events.
- Render server-authoritative state.
- Show connection/replay status.
- Support pause/resume/stop only through server APIs.
- Provide a textual event list and keyboard controls.

Do not keep an unbounded event array in React component state. Use a bounded store or windowed list for long simulations.

### Realtime lifecycle
1. Request run access and connection authorization.
2. Open authenticated WebSocket.
3. Receive server-confirmed run metadata and current sequence cursor.
4. Validate each event's run ID, schema version and sequence.
5. Render event and update node state.
6. Detect sequence gaps and request replay/resynchronization.
7. On disconnect, show reconnect state and retain only safe known state.
8. Close subscription on route exit, tenant switch or sign-out.

The server remains authoritative. Client rendering is not evidence that a detection result is correct.

# 15. Error handling and user feedback

Create a shared error model for UI behavior.

| Error class | UI behavior |
|---|---|
| Validation | Field-level messages |
| Unauthenticated | Reauthenticate safely |
| Forbidden | Access-denied state; no sensitive detail |
| Not found | Safe not-found state |
| Conflict | Explain current state and refresh |
| Rate limited | Explain retry timing if supplied |
| Network/offline | Preserve safe input and offer retry |
| Server error | Generic message plus request ID |
| Realtime gap | Show resynchronizing state |
| Upload rejected | Explain safe file requirements |

Never render stack traces, SQL errors, storage paths, JWT claims or internal hostnames.

Use toast notifications sparingly. Persistent or important workflow status belongs in the page, not only in a toast.

# 16. Accessibility implementation patterns

- Use semantic HTML before custom widgets.
- Buttons must be real `<button>` elements.
- Navigation must use links.
- Dialogs must trap focus appropriately, restore focus on close and support Escape when safe.
- Menus must support keyboard navigation.
- Forms must have visible labels and associated error text.
- Loading state changes must be announced without overwhelming screen readers.
- Charts need a textual summary or data table.
- Maps and graphs need list-based alternatives.
- Simulation canvas needs an event list and keyboard-accessible controls.
- Respect `prefers-reduced-motion`.
- Do not rely on hover.
- Test focus order and focus visibility manually.
- Target WCAG 2.2 AA; do not claim compliance without an audit.

# 17. Performance and bundle strategy

Proposed targets; these are goals, not measured results.

- Keep initial public pages lightweight.
- Lazy-load 3D libraries and visualization components.
- Use dynamic imports for the map, graph and simulation canvas.
- Do not load Three.js on routes that do not use it.
- Use optimized images and appropriate dimensions.
- Avoid large client-side state payloads.
- Paginate feeds and tables.
- Virtualize long event lists where required.
- Debounce search input while keeping the URL state consistent.
- Abort stale requests.
- Avoid unnecessary global rerenders.
- Measure Core Web Vitals on representative desktop and mobile devices.
- Provide a static fallback if WebGL is unavailable.

Example dynamic import:

```js
import dynamic from "next/dynamic";

const SimulationCanvas = dynamic(
  () => import("@/components/simulation/simulation-canvas"),
  {
    ssr: false,
    loading: () => <div aria-live="polite">Loading simulation view…</div>,
  }
);
```

Use client-only rendering only for components that genuinely require browser graphics APIs.

# 18. Testing architecture

## 18.1 Unit tests
Test:
- Formatters and utility functions.
- Validation schemas.
- API error normalization.
- Filter serialization.
- Event sequence handling.
- Tenant query-key construction.
- Permission-aware display helpers (not as security tests).

## 18.2 Component tests
Test:
- Form validation and server errors.
- Dialog keyboard behavior.
- Status badges and provenance labels.
- Loading, empty and error states.
- Quiz answer interaction.
- Map/graph accessible alternatives.
- Simulation event rendering.

## 18.3 End-to-end tests
Use Playwright for:
- Sign-in and sign-out.
- Report submission.
- Owner-only report access.
- Moderator decision.
- Quiz pass/fail and duplicate submission.
- Enterprise tenant switch.
- Cross-tenant denial.
- Simulation reconnect and replay.
- Assessment report confidentiality.
- Consent decline and publication suppression.

## 18.4 Security tests
Frontend tests do not replace backend security tests. Verify:
- API authorization for every protected endpoint.
- CSRF/session behavior for cookie-authenticated mutations.
- No secret in client bundle.
- No private evidence URL in public DOM.
- No sensitive information in logs or telemetry.
- Tenant cache and subscription cleanup.
- Open redirect prevention.
- XSS-safe rendering of user-generated content.
- File upload authorization and access control.

# 19. Environment configuration

Use `.env.example` with placeholder values only.

Example:

```dotenv
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1

# Server-only values belong in non-NEXT_PUBLIC variables.
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
```

Important:
- `NEXT_PUBLIC_` values are bundled for browser access. Never prefix secrets with it.
- Whether the frontend needs Supabase keys directly depends on the selected Auth/session integration.
- The service-role key belongs only in a trusted server environment and should generally remain in the backend, not the Next.js browser app.
- Do not commit `.env` files.
- Use separate development, test, staging and production credentials.
- Rotate exposed credentials immediately.

# 20. Suggested package categories

Install only what the first milestone needs. Do not add every package at once.

| Need | Candidate |
|---|---|
| Framework | `next`, `react`, `react-dom` |
| Styling | `tailwindcss` and required PostCSS tooling |
| Validation | `zod` |
| Forms | `react-hook-form`, `@hookform/resolvers` |
| Charts | `recharts` |
| 3D | `three`, `@react-three/fiber`, `@react-three/drei` |
| Motion | `framer-motion` (selectively) |
| Icons | `lucide-react` |
| Tests | `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `playwright` |
| Lint/format | `eslint`, compatible Next.js ESLint config, `prettier` |
| Optional query cache | `@tanstack/react-query` |

Check package compatibility and current Next.js setup instructions at the time of installation. Do not copy an old version matrix blindly.

# 21. Implementation sequence

## FE-00 — Repository and framework foundation
- Create Next.js JavaScript project.
- Add linting and formatting.
- Add path aliases.
- Establish environment variable policy.
- Add basic CI checks.

## FE-01 — Design tokens and shared primitives
- Implement colours, typography, spacing and layout tokens.
- Implement Button, Input, Card, Badge, Dialog, Skeleton and ErrorState.
- Add keyboard and focus behavior.

## FE-02 — Layouts and navigation
- PublicLayout.
- AuthLayout.
- AccountLayout.
- EnterpriseLayout.
- ReviewerLayout.
- Responsive navigation and forbidden/not-found handling.

## FE-03 — API and authentication integration
- Central API client.
- Session validation integration.
- Safe error normalization.
- Sign-in/sign-out/recovery.
- Server-side route access checks.
- No role trust from browser state.

## FE-04 — Public Network screens
- Homepage shell.
- Threat feed and detail.
- Report submission and owner status.
- Moderation workspace.

## FE-05 — Awareness
- Article reader.
- Quiz and results.
- Token ledger display.
- Leaderboard after abuse controls are ready.

## FE-06 — Enterprise foundation
- Tenant context.
- Organization switching.
- Tenant-scoped cache and realtime cleanup.
- Internal incident screens.

## FE-07 — Visualization prototypes
- India map.
- Threat graph.
- Simulation canvas with synthetic events.
- Accessible alternatives and reduced-motion behavior.

## FE-08 — Enterprise simulation and Assurance
- Authenticated realtime connection.
- Event replay and gap handling.
- Assessment workspace.
- Confidential report access.
- Consent and certification views.

## FE-09 — Hardening
- Accessibility review.
- Performance profiling.
- Security review.
- Browser/device testing.
- Pilot telemetry and error monitoring.

# 22. Frontend acceptance criteria

The frontend architecture is ready for controlled implementation when:
- [ ] JavaScript-only repository convention is enforced.
- [ ] Route groups and layouts are established.
- [ ] Server/client component boundaries are documented.
- [ ] Central API client and error model exist.
- [ ] Session handling is implemented and reviewed.
- [ ] Backend authorization is enforced independently of UI.
- [ ] Tenant switch clears stale data and subscriptions.
- [ ] Design tokens and accessible primitives are implemented.
- [ ] Forms validate client-side and server-side.
- [ ] Evidence upload uses private, authorized storage flows.
- [ ] Map and graph provide non-canvas alternatives.
- [ ] Simulation uses server-authoritative events.
- [ ] Demo/live provenance is visible.
- [ ] Automated tests cover critical flows.
- [ ] No secrets are present in browser bundles.
- [ ] Accessibility and performance are measured rather than assumed.

# 23. What You Must Do

## First working session
1. Open VS Code and create a workspace folder named `vsuraksha`.
2. Confirm Git is installed.
3. Confirm Node.js LTS and npm are installed.
4. Confirm WSL2 and Podman Desktop are working if using the selected local setup.
5. Create the repository in GitHub or initialize Git locally.
6. Do not add Supabase production credentials yet.

Suggested checks in PowerShell:

```powershell
git --version
node --version
npm --version
wsl --status
podman --version
```

If a command is unavailable, install or repair that prerequisite before continuing. Do not assume a successful command merely because it appears in this document.

## Create the frontend skeleton
When prerequisites are ready, create a Next.js app using the current official setup flow and explicitly choose JavaScript, not TypeScript. If the scaffolder creates `.ts` or `.tsx` files, stop and correct the setup before proceeding.

Initial implementation targets:
- [ ] Next.js app starts locally.
- [ ] JavaScript-only file policy is documented.
- [ ] ESLint runs.
- [ ] Prettier runs.
- [ ] Tailwind styles load.
- [ ] Public and protected layout shells exist.
- [ ] Shared Button, Input, Card and Badge components exist.
- [ ] Environment example file exists with placeholders only.
- [ ] `.env` files are ignored by Git.
- [ ] First commit is created.

## Before integrating real data
- [ ] Agree the API base URL and exact API contract.
- [ ] Decide the Supabase Auth server/session integration.
- [ ] Define safe public and private DTOs.
- [ ] Define tenant-scoped query keys.
- [ ] Define upload authorization and private bucket behavior.
- [ ] Define realtime event schema and authorization.
- [ ] Add automated tests before handling real enterprise evidence.

## Your first frontend milestone
The first milestone is not the 3D map. It is a reliable app shell with:
1. Public homepage shell.
2. Sign-in/sign-up flow.
3. Protected account route.
4. Enterprise workspace shell with a safe tenant placeholder.
5. Central API client.
6. Shared design primitives.
7. Automated lint and test commands.

# 24. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| TypeScript introduced by scaffolder | Violates explicit constraint | Select JavaScript and enforce file policy in CI |
| Too much client rendering | Slow pages and larger bundles | Server Components by default |
| Frontend role checks treated as security | Unauthorized access | Backend authorization on every request |
| Stale tenant cache | Cross-tenant disclosure | Tenant-aware keys, clear caches and subscriptions |
| Direct Supabase database calls spread everywhere | Difficult authorization and auditing | Central API boundary |
| Heavy 3D dependencies on all pages | Poor mobile performance | Lazy-load only where needed |
| WebSocket event flood | UI freezes/memory growth | Bounded event store and list virtualization |
| Demo data appears live | Trust damage | Persistent provenance metadata and labels |
| Sensitive details leak through telemetry | Privacy/security incident | Redaction and telemetry allowlists |
| API contract drift | Integration defects | Contract tests and generated documentation where appropriate |

# 25. Decisions intentionally not finalized here

- Exact Next.js version and deployment adapter.
- Exact Supabase Auth SSR/session package versions.
- Whether TanStack Query is needed for the first release.
- Exact realtime transport implementation and hosting limits.
- Exact Three.js renderer strategy and mobile capability thresholds.
- Final design token contrast values.
- Exact CSP, cookie and CORS policy values.
- Exact API DTOs and OpenAPI operation identifiers.
- Production observability vendor configuration.

Resolve these against current official documentation and the final backend/security architecture before production.

# 26. Next document

**Document 13 — Database Physical Schema and SQL Migration Specification**

It will convert the logical Database Design V2.0 into:
- Concrete PostgreSQL DDL.
- Exact data types and enums/check constraints.
- Composite tenant foreign keys.
- Referential integrity and delete behavior.
- Indexes and uniqueness/idempotency rules.
- RLS policies and Supabase Storage policies.
- Migration ordering and rollback strategy.
- SQL validation and automated database tests.
- What You Must Do checklist.

---

**Document status:** Proposed frontend architecture specification v1.0. Ready for engineering review. No repository setup, package installation, implementation, test execution, security audit or production approval is claimed.
