<<<<<<< HEAD
# V**SURAKSHA**

**Intelligence. Collaboration. Protection.**

An AI-assisted collaborative cybersecurity and financial-threat-intelligence ecosystem: public threat reporting with human verification, awareness learning, safe simulations, tenant-isolated enterprise workspaces, and independent security assessment (V-SEC) with consent-controlled certification.

## Status

**Documentation baseline.** The repository contains the approved 20-document planning set plus two governance artifacts. **No product features are implemented, tested or approved yet.** Implementation follows the slice plan in `docs/canonical-register.md` and the decisions in `docs/decision-register.md`.

Never describe proposed work as implemented, tested, secure or pilot-approved. Status labels: `Drafted → Desk-reviewed → Schema-validated → Tests-passed → Security-reviewed → Implemented → Pilot-approved`.

## Repository map

```text
V-SURAKSHA/
├── apps/web/            # Next.js frontend — JavaScript/JSX only. TypeScript is prohibited.
├── backend/             # FastAPI application (modular monolith)
├── supabase/migrations/ # Ordered SQL migrations (Supabase CLI)
├── infra/               # compose.yaml — local Postgres for migration/RLS rehearsal
├── docs/                # 20 baseline documents + decision-register + canonical-register
└── .github/workflows/   # CI: lint, tests, no-TypeScript guard
```

## Quickstart

Prerequisites: Node.js LTS, Python 3.12+, Git. Podman Desktop optional (local Postgres).

```powershell
# Frontend
cd apps/web
npm install
npm run dev          # http://localhost:3000
npm run lint ; npm run test ; npm run build

# Backend
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload   # http://localhost:8000  (docs at /api/docs)
pytest -q

# Local Postgres (migration rehearsal only; hosted Supabase is the dev database of record — D-007)
podman compose --file infra/compose.yaml up -d
```

Supabase (hosted dev project, per D-007):
1. Create a development project at supabase.com.
2. Install the Supabase CLI; run `supabase init` and `supabase link --project-ref <ref>`.
3. Copy `.env.example` to `.env` (never committed) and fill project values.
4. Migrations are applied in order from `supabase/migrations/`.

Secrets: only `.env.example` (placeholders) is committed. Service-role keys stay server-side, never in browser bundles.

## Documentation index

| # | Document | File |
|---|---|---|
| 01 | Product Requirements | `docs/product-requirements.md` |
| 02 | System Architecture | `docs/system-architecture.md` |
| 03 | API Contract | `docs/api-contract.md` (§9.2 partially superseded — see canonical-register §7) |
| 04 | Database Design V2 | `docs/database-design-v2.md` |
| 05 | Security & Authorization | `docs/security-authorization.md` |
| 06 | Workflows & State Machines | `docs/workflows-state-machines.md` |
| 07 | Functional Requirements & MVP | `docs/Functional_Requirements.md` |
| 08 | Technical Stack & Environment | `docs/tech.md` |
| 09 | Implementation Plan | `docs/implementation.md` |
| 10 | UI/UX Design System | `docs/uidesign.md` |
| 11 | Screen Inventory | `docs/screen.md` |
| 12 | Frontend Architecture | `docs/VSURAKSHA_Document_12_UI_Component_and_Frontend_Architecture_Specification_v1.0.md` |
| 13 | Database Physical Schema | `docs/VSURAKSHA_Document_13_Database_Physical_Schema_and_SQL_Migration_Specification_v1.0.md` |
| 14 | API Implementation | `docs/VSURAKSHA_Document_14_API_Implementation_Specification_v1.0.md` |
| 15 | AI/ML Intelligence | `docs/VSURAKSHA_Document_15_AI_ML_Intelligence_Architecture_and_Evaluation_Specification_v1.0.md` |
| 16 | Threat Intelligence Data Model | `docs/VSURAKSHA_Document_16_Threat_Intelligence_Data_Model_Provenance_and_Knowledge_Graph_Specification_v1.0.md` |
| 17 | Simulation Engine | `docs/VSURAKSHA_Document_17_Simulation_Engine_Architecture_and_Live_Event_Tracking_Specification_v1.0.md` |
| 18 | Assessment Agent | `docs/VSURAKSHA_Document_18_Assessment_Agent_Technical_Specification_v1.0.md` |
| 19 | Testing & QA | `docs/VSURAKSHA_Document_19_Testing_QA_and_Security_Validation_Plan_v1.0.md` |
| 20 | Deployment & Pilot Ops | `docs/VSURAKSHA_Document_20_Deployment_DevOps_and_Pilot_Operations_Specification_v1.0.md` |
| — | **Decision Register (authoritative)** | `docs/decision-register.md` |
| — | **Canonical Register (authoritative)** | `docs/canonical-register.md` |

## Ground rules

1. **JavaScript only** on the frontend — `.js`/`.jsx`/`.mjs`/`.cjs`. No `.ts`/`.tsx` (CI-enforced).
2. Backend is authoritative for authentication, authorization, tenant isolation and every workflow transition.
3. AI assists; humans verify, publish and certify. No exceptions.
4. Public, user-private, reviewer, tenant and disclosure data remain strictly separated.
5. Evidence lives in private Supabase Storage buckets; metadata in PostgreSQL; access is always server-authorized.
6. Assessment scores are private by default; publication requires explicit, scoped, revocable consent.
=======
# VSURAKSHA
WE MAKE IT SAFE
>>>>>>> 80a592234eb86dfeee158d60f55c0acf0e9ac7ad
