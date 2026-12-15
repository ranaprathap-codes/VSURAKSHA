# V**SURAKSHA**

**Intelligence. Collaboration. Protection.**

An AI-assisted collaborative cybersecurity and financial-threat-intelligence ecosystem connecting citizens, scam victims, researchers, banks, fintech companies, and security organizations across eight integrated modules:
**Network** (including the **Scam Solution Exchange**), **Intelligence**, **Awareness**, **Verification**, **Lab**, **Enterprise**, **Assurance**, and **Administration**.

## Repository layout

```text
V-SURAKSHA/
├── apps/web/            # Next.js 15 App Router frontend — JavaScript/JSX + Tailwind CSS (no TypeScript)
├── backend/             # FastAPI modular monolith (Python >= 3.12)
├── supabase/migrations/ # Ordered PostgreSQL/Supabase SQL migrations (001+)
├── infra/               # compose.yaml — local Postgres for rehearsal
├── docs/                # Specifications, canonical-register, decision-register & OpenAPI
└── .github/workflows/   # CI: lint, tests, build, no-TypeScript guard
```

## Quickstart

Prerequisites: Node.js LTS, Python 3.12+, PostgreSQL / Supabase CLI.

```powershell
# Frontend
cd apps/web
npm install
npm run dev          # http://localhost:3000
npm run lint ; npm run test ; npm run build ; npm run check:no-typescript

# Backend
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload   # http://localhost:8000 (docs at /api/docs)
pytest -q
```

## Ground rules

1. **JavaScript only** on the frontend — `.js`/`.jsx`/`.mjs`/`.cjs`. No `.ts`/`.tsx` (CI-enforced).
2. Backend is authoritative for authentication, authorization, tenant isolation, AI scoring, and every workflow transition.
3. AI assists with classification, duplicates, entity extraction, and prioritization; humans verify, publish, and certify.
4. Public, user-private, reviewer, tenant, and disclosure data remain strictly separated via PostgreSQL RLS and server checks.
5. Evidence lives in private Supabase Storage buckets; metadata in PostgreSQL; access is always server-authorized.
6. Assessment scores are private by default; publication requires explicit, scoped, revocable consent.
