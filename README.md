# LexiShield AI — AI Contract Risk Analyser
**Live app:** https://lexishield-ai.vercel.app · **API:** https://lexishield-api.onrender.com/docs
FastAPI · SQLAlchemy · Alembic · TF-IDF + Logistic Regression · React 19 · PostgreSQL
B.Tech Project-1, Dept. of IT, SCET (Sarvajanik University), 2026–27

---

LexiShield AI

LexiShield AI analyzes legal PDFs, identifies contract clauses, scores clause-level risks, and saves reports that can be reopened in the web app. It is a final-year project demo, not a substitute for legal advice.

## Live URLs

Deployment steps: [Render and Vercel manual deployment](docs/DEPLOY.md).

| Service | URL |
|---|---|
| API | https://lexishield-api.onrender.com |
| Frontend | https://lexishield-ai.vercel.app |

## Screenshots

Screenshots are not included yet. Capture the landing page, dashboard, upload progress, contract report, and clause detail views after deployment.

## Architecture

```text
Browser
  └── React 19 + Vite SPA (frontend/)
        ├── React Router pages and Tailwind v4 design system
        └── API client
              │ HTTP / JSON + PDF multipart upload
              ▼
        FastAPI service (backend/app/)
          ├── API routes → CRUD operations → SQLAlchemy models
          ├── AIML pipeline → PDF extraction → screening → segmentation
          │                 → clause classifier → risk scoring
          └── SQLite by default; PostgreSQL supported by DATABASE_URL
                └── contracts → clauses → risks (cascade delete)
```

The four department boundaries and ownership rules are documented in [docs/OWNERSHIP.md](docs/OWNERSHIP.md). Frozen payloads, database fields, categories, and scoring constants are in [docs/CONTRACTS.md](docs/CONTRACTS.md).

## Run locally

### Backend

Requires Python 3.12.

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

SQLite is the default database and is created automatically when the app starts. Set `DATABASE_URL` to a PostgreSQL connection string for a PostgreSQL database. The default classifier is `tfidf-logreg`; other settings include `CLASSIFIER_MODE`, `CONFIDENCE_THRESHOLD`, `DOMAIN_THRESHOLD`, `MAX_UPLOAD_MB`, `MAX_PAGES`, `CORS_ORIGINS`, and optional `DEMO_API_KEY`.

| Environment variable | Default | Purpose |
|---|---:|---|
| `DATABASE_URL` | `sqlite:///./lexishield.db` | Database connection |
| `CLASSIFIER_MODE` | `tfidf-logreg` | Clause classifier |
| `CONFIDENCE_THRESHOLD` | `0.25` | Minimum classifier confidence |
| `DOMAIN_THRESHOLD` | `0.35` | Legal-domain screening threshold |
| `MAX_UPLOAD_MB` | `10` | Maximum upload size |
| `MAX_PAGES` | `40` | Maximum PDF page count |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed frontend origins |
| `DEMO_API_KEY` | unset | Optional demo API key |
| `RATE_LIMIT_UPLOADS` | `100` | Uploads allowed per IP per hour |

Useful endpoints:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Service and classifier status |
| `POST` | `/analyze` | Analyze a PDF or DOCX without saving a report |
| `POST` | `/contracts/upload` | Analyze and persist a nested contract report |
| `GET` | `/contracts` | List saved contracts |
| `GET` | `/contracts/{id}/report` | Read a contract with clauses and risks |
| `GET` | `/risk/categories` | List risk categories |
| `GET` | `/rules` | List configurable report rules |
| `PUT` | `/rules` | Replace configurable report rules |
| `GET` | `/download/{id}` | Download a printable HTML report |
| `GET` | `/report/{id}` | Alias the canonical nested contract report |

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### Frontend

Requires Node.js 22 or later.

```bash
cd frontend
npm install
npm run dev
```

The API client defaults to `http://localhost:8000`. To override it, create `frontend/.env.local`:

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

For GitHub Codespaces, use the forwarded API origin, for example `https://<codespace>-8000.app.github.dev`; do not use `localhost:8000` in the browser. Ensure the backend CORS allowlist includes the frontend origin. See [Codespaces deployment and smoke checks](docs/CODESPACES.md). Build and type-check with:

```bash
npx tsc -b
npm run build
```

The SPA includes the landing page, demo sign-in, dashboard, PDF upload, contract report, clause detail, history, and profile pages. The demo credentials are prefilled on the sign-in page.

## Sample PDFs

The [samples/](samples/) directory contains:

| File | Expected use |
|---|---|
| `vendor_msa_acme.pdf` | Accepted MSA with 14 clauses |
| `mutual_nda.pdf` | Accepted NDA |
| `commercial_lease.pdf` | Accepted commercial lease |
| `not_a_contract.pdf` | Invoice rejected by domain screening |

## Departments

| Department | Owns | Specification |
|---|---|---|
| Frontend | `frontend/` | S3 — React SPA and design system |
| Backend | `backend/app/{main,core,models,schemas,crud,api}`, `backend/alembic/`, `backend/tests/{api,crud}/` | S1 — REST API and persistence |
| AIML | `backend/app/aiml/`, `backend/tests/aiml/`, `samples/` | S2 — extraction and contract analysis pipeline |
| Risk Analytics | `backend/app/risk/`, `backend/tests/risk/` | S4 — taxonomy, scoring, rules, explanations |

## Fidelity ledger

| # | Spec | Delivered behavior | Main files |
|---:|---|---|---|
| 1 | S1 | Contract, clause, and risk models with cascading relationships | `backend/app/models/contracts.py`, `backend/alembic/versions/0001_create_contracts_clauses_risks.py` |
| 2 | S1 | CRUD and paginated contract/report endpoints | `backend/app/crud/operations.py`, `backend/app/api/routes.py` |
| 3 | S1 | PDF validation, deduplicated upload, rate limit, atomic nested persistence | `backend/app/core/files.py`, `backend/app/api/routes.py` |
| 4 | S2 | PDF extraction, page limits, text normalization, repeated-header cleanup | `backend/app/aiml/pdf_extract.py`, `backend/app/aiml/text_clean.py` |
| 5 | S2 | Three-domain screening, supported contract typing, invoice rejection | `backend/app/aiml/domain_screening.py` |
| 6 | S2 | Numbered clause segmentation, TF-IDF/Logistic Regression classification, keyword fallback | `backend/app/aiml/clause_segmenter.py`, `backend/app/aiml/classifiers.py` |
| 7 | S4 | Ten report categories, 16-rule config, three-band 0–1 clause/document scores | `backend/app/risk/categories.py`, `backend/app/risk/rules.json`, `backend/app/risk/engine.py` |
| 8 | S3 | Landing page, responsive workspace shell, light/dark theme, reusable UI components | `frontend/src/pages/`, `frontend/src/components/`, `frontend/src/context/ThemeContext.tsx` |
| 9 | S3 | Demo auth and validated sign-in form | `frontend/src/context/AuthContext.tsx`, `frontend/src/pages/LoginPage.tsx` |
| 10 | S3 | API client, live dashboard/history, upload, report, clause, and profile views | `frontend/src/lib/api.ts`, `frontend/src/pages/WorkspacePages.tsx`, `frontend/src/pages/ContractPages.tsx` |

## Conformance to the project report

| # | Report alignment item | Completed in |
|---|---|---|
| 1 | Ten-category taxonomy | R1 |
| 2 | Configurable JSON rule base | R1 |
| 3 | `GET` and `PUT /rules` | R1 |
| 4 | Rule entities and `rule_id` findings | R1 |
| 5 | 0–1 diminishing clause score and three bands | R2 |
| 6 | Importance-weighted document score | R2 |
| 7 | TF-IDF + Logistic Regression classifier | R3 |
| 8 | PDF/DOCX support and temp-file deletion | R4 |
| 9 | Printable HTML `/download/{id}` report | R5 |
| 10 | Missing-protection summary | R5 |
| 11 | Filterable, expandable three-band UI | R6 |

## Known limits

- TF-IDF + Logistic Regression is the committed default classifier. The keyword fallback is used if the joblib model is unavailable.
- There is no OCR; scanned PDFs without extractable text are rejected.
- Demo authentication is client-side mock auth, not production identity management.
- Upload throttling is in-memory and is intended for a single-process demo deployment.
- Risk scores and explanations are screening aids, not legal conclusions or legal advice.
