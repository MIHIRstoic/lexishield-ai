# PROGRESS

- P0: bootstrapping repository structure and frozen contracts.
- P0 gate passed: P0_GATE_FILES=PASS; commit 8fc3b62 P0: bootstrap.
- P1: FastAPI skeleton, SQLAlchemy models, Pydantic schemas, stubs, and dependencies.
- P1 gate passed: /health returned {"status":"ok","service":"LexiShield AI","database":"sqlite"}; SQLite tables clauses/contracts/risks.
- P1 correction: /health now returns exactly {"status":"ok","classifier":"keyword"}; corrected P1 gate passed.
- P2: added frozen 15-category risk taxonomy, scoring, tiered document aggregation, risk templates, and optional LLM explanations.
- P2 gate passed: `PYTHONPATH=. pytest tests/risk -q` → 11 passed in 0.10s; target scores 87.0/43.5/13.0/53.5; document 53.5 high with tiers 2/3/5/4; no imports from aiml/api/models.
- P3: implemented PDF extraction/cleaning, domain and contract typing, clause segmentation, keyword/optional zero-shot classification, and the analysis pipeline; generated four PDF samples with PyMuPDF.
- P3 gate passed: `PYTHONPATH=. pytest tests/aiml -q` → 7 passed in 0.35s; vendor MSA accepted with 14 clauses in 29.86 ms, NDA/lease accepted, invoice rejected at 0.125 with the exact four-key payload.
- P4: completed the 18 non-root API operations, validated uploads and nested persistence, added CRUD/error handling, SQLite cascades, and Alembic migration.
- P4 gate passed: full suite → 67 passed; migration upgrade/downgrade passed; MSA upload returned 201 with 14 clauses; deleting it left 0 clauses and 0 risks.
- P5: built the React 19/Vite SPA with Tailwind v4, query-backed dashboard/history, PDF upload, persisted report and clause views, mock auth, and light/dark theme.
- P5 gate passed: strict `npx tsc -b` and `npm run build`; local upload/report/clause deep link returned 201/200/200; theme variant/toggle configured; no hardcoded dashboard counts.
- P5 theme follow-up: apply the day/night class, color scheme, and page background variables together; strict TypeScript and production build pass.
## P6 — Documentation and full validation

- Completed `README.md` with project overview, architecture, local backend/frontend setup, live URL slots, sample PDFs, department ownership, a 10-row S1–S4 fidelity ledger, and known limitations.
- Screenshots are not committed; the README identifies the views to capture after deployment.
- Backend gate: `67 passed` (`PYTHONPATH=. pytest -q`; isolated temporary SQLite database).
- Frontend gates: `npx tsc -b` and `npm run build` passed.
- **P6 passed.** Next: verify Codespaces origins/CORS and complete the P7 hosted smoke checks.

## P7 — Codespaces deployment smoke checks

- Added `docs/CODESPACES.md` with dynamic Codespaces origin configuration, service startup, public port visibility, and smoke-test commands; linked it from the README.
- Configured ignored `backend/.env`; started Uvicorn on `0.0.0.0:8000`. The frontend and API forwarded URLs both returned HTTP 200.
- Health returned HTTP 200. The API allowed the forwarded frontend origin with `access-control-allow-origin`.
- Public `/analyze` accepted `vendor_msa_acme.pdf` with 14 clauses, score 39.7, and `keyword-fallback`; `not_a_contract.pdf` returned `Rejected` at domain confidence 0.125.
- Direct SPA paths `/`, `/dashboard`, `/upload`, `/contracts/1`, `/contracts/1/clauses/1`, `/history`, and `/profile` all returned HTTP 200.
- **P7 passed.** Next: continue with P8 acceptance criteria from the original phase plan.

## P8 — Push and deployment preparation

- Secret-history check `git log --all -- .env` returned no entries; `.env` and `.env.local` are ignored.
- Added the Render Blueprint in `render.yaml` and manual Render/Vercel steps in `docs/DEPLOY.md`; linked the guide from the README.
- `RENDER_API_KEY` and `VERCEL_TOKEN` are unset, and provider CLIs are unavailable, so no provider deployment was attempted.
- P8 manual-deploy gate satisfied: deployment guide is written. `STATE.md` records `blocked_on: deployment manual`; API/frontend production URLs remain unset.

## P9 — Live real-PDF test

- Live health: `GET https://lexishield-api.onrender.com/health` returned `{"status":"ok","classifier":"keyword"}`.
- Live MSA upload: `vendor_msa_acme_2.pdf`, ID `5`, 14 clauses, 8 risks, overall score `39.7`, Service Agreement.
- Live `/analyze` MSA: 14 clauses, 39.7 overall score, keyword-fallback, duration `9.77 ms`.
- Live `/analyze` invoice: HTTP 200 with `status=Rejected`, domain confidence `0.125`, four-key Rejected payload.
- Live `/analyze` text/plain: HTTP 400 with `detail.error=Invalid file type.` and dict detail.
- Live `GET /contracts/1/report`: HTTP 200; contract/clauses/risks nested report retrieved.
- Vercel browser-facing reachability: `https://lexishield-ai.vercel.app/` HTTP 200; title `LexiShield AI — Contract Risk Analysis`.
- Vercel direct SPA routes `/login`, `/dashboard`, `/upload`, `/history`, `/profile`, `/contracts/1`, and `/contracts/1/clauses/1` returned HTTP 200.
- Render CORS preflight returned HTTP 200 with `access-control-allow-origin: https://lexishield-ai.vercel.app` and POST allowed.
- Automated Chromium browser checks passed: landing, prefilled login, dashboard, upload, report, worst-clause route, and direct reload routes loaded without console or page errors.
- Light/dark theme toggle changed `<html>` from no dark class to `class="dark"` in Chromium.
- Browser MSA upload submitted to `https://lexishield-api.onrender.com/contracts/upload`, returned HTTP 201, and navigated to `/contracts/6`; the report showed 39.7/100, one high, eight medium, and five low clauses.
- Screenshots were captured in `/tmp/lexishield-p9/`; no project screenshot artifacts were committed.
- **P9 passed.** Both production URLs are live and the browser/API closed loop is verified.

## P9 rerun — 2026-12-12

- Live health returned `{"status":"ok","classifier":"keyword"}`.
- Vercel root and direct routes `/login`, `/dashboard`, `/upload`, `/history`, `/profile`, `/contracts/1`, and `/contracts/1/clauses/1` returned HTTP 200.
- Live MSA upload returned contract ID `7`, 14 clauses, 8 risks, overall score `39.7`, and `vendor_msa_acme_4.pdf`.
- Live `/analyze` MSA returned `Accepted`, Service Agreement, 39.7, 14 clauses, tier counts 0/1/8/5, and `keyword-fallback`.
- Live `/analyze` invoice returned HTTP 200 with `Rejected`, domain confidence `0.125`, and the four-key rejected payload.
- `GET /contracts/1/report` returned HTTP 200.
- Render CORS preflight returned HTTP 200 and allowed `https://lexishield-ai.vercel.app` for POST.
- Chromium loaded the landing and direct clause route without page failures; theme toggle interaction ran, but the rerun upload received HTTP 429.
- Fresh text/plain `/analyze` rerun received HTTP 429 `Upload rate limit exceeded. Try again later.` instead of the expected HTTP 400.
- P9 rerun is partially blocked only by the live 10/hour upload rate limiter.
- Upload limiting is now configurable through `Settings.RATE_LIMIT_UPLOADS` and defaults to 10.
- `render.yaml` sets `RATE_LIMIT_UPLOADS=100`; the Render service still requires a redeploy to apply it.
- Focused API tests passed: `test_upload_rate_limit_allows_ten_requests_then_returns_429` and `test_upload_rate_limit_uses_configured_limit`.

## R0 — Baseline + alignment plan

- `pytest -q` from `backend/` without `PYTHONPATH=.`: collection failed with `ModuleNotFoundError: No module named 'app'` in risk tests.
- `PYTHONPATH=. pytest -q` baseline expected from the project environment, but the R0 rerun will use the exact command once the package import environment is confirmed.
- In-process health: `{'status':'ok','classifier':'keyword'}`.
- Alignment register created with eleven report-items in [docs/ALIGNMENT.md](docs/ALIGNMENT.md).
- Alignment state created in [ALIGN_STATE.md](ALIGN_STATE.md); next phase R1.

## R1 — Taxonomy, rule base, and /rules

- Replaced the active category export with the ten report categories; candidate labels contain nine values excluding Other.
- Added `backend/app/risk/rules.json` with 16 report-aligned rule entries and loader-backed finding detection.
- Added `Rule` persistence, `Risk.rule_id`, startup seeding, migration `0002_report_rules`, and isolated-test rule seeding.
- `/rules` GET returned 200 with 16 rules; invalid PUT weight returned 400.
- Gate: category count `10`, candidate count `9`, rule count `16`, full backend suite `63 passed`.
- R1 passed; next phase R2.

## R2 — Report scoring model

- Implemented clause score `1 - product(1-w)` with 0.30/0.60 three bands and 0–1 output.
- Implemented document weighted average with liability, indemnity, and termination importance 2.0; tier counts now low/medium/high only.
- Removed CRITICAL from backend application code and frontend types/pages.
- Exact gate: LIAB-01 + LIAB-02 `0.74/high`; TERM-01 `0.40/medium`; CONF-02 `0.25/low`; no rules `0.0/low`.
- Backend: `63 passed`; frontend: `npx tsc -b` and `npm run build` passed.
- R2 passed; next phase R3.

## R3 — TF-IDF Logistic Regression classifier

- Added 120 labelled clause examples across ten report categories in `app/aiml/training_data.py`.
- Added `TfidfClassifier`, low-confidence `Other / Needs review`, and default `tfidf-logreg` classifier mode.
- Trained and committed `backend/models/clause_model.joblib` at 23 KB.
- Cross-validation macro F1: `0.53`; accuracy: `0.53` across 120 examples.
- R3 gate: health `{'status':'ok','classifier':'tfidf-logreg'}`; MSA `tfidf-logreg`, 14 clauses, six categories.
- Backend: `63 passed`; R3 passed; next phase R4.

## R4 — DOCX + file privacy

- Added `app/aiml/docx_extract.py` for DOCX paragraphs and tables in document order with one synthetic page per 40 paragraphs.
- `/analyze` and `/contracts/upload` now accept PDF or DOCX and reject unsupported types with `Unsupported file type. Upload a PDF or DOCX contract.`
- Successful uploads delete temporary files; `backend/uploads` is empty after the R4 gate.
- Added DB-based duplicate filename suffixing and a clause-text fallback for reanalysis after temp deletion.
- Health and classifier naming use `tfidf-logreg`; the UI reads `classifier_used` dynamically.
- R4 gate: `64 passed`, frontend build passed, zero temp files, health `{'status':'ok','classifier':'tfidf-logreg'}`.
- R4 passed; next phase R5.

## R5 — Download + missing protections

- Added `GET /download/{contract_id}` as printable HTML with inline CSS, contract name/date, 0–1 score and band, three tier counts, risk table, rule IDs, explanations, recommendations, high-risk clauses, and missing protections.
- Added `GET /report/{contract_id}` as an alias for the canonical nested report route.
- Added missing-protection derivation for liability, indemnity, confidentiality, termination, and payment in accepted analyses and saved reports.
- R5 gate: download test passed with HTML content, attachment disposition, rule ID text, and missing-protection section; backend `65 passed`; frontend build passed.
- R5 passed; next phase R6.

## R6 — Report-conformant UI

- Updated the report gauge and clause scores to 0–1, with Low/Medium/High text and colour bands.
- Added category and severity dropdown filters, live clause count, clear control, and expandable clause rows with rule IDs and recommendations.
- Added a horizontal Low/Medium/High risk distribution chart, download button, and missing-protections card.
- R6 gate: `npx tsc -b` and `npm run build` passed; no `critical` references; no legacy `/ 100` score labels.
- Backend compatibility: `65 passed`; R6 passed; next phase R7.

## R7 — Acceptance tests + traceability

- Added eleven acceptance cases TC-1 through TC-11 under `backend/tests/acceptance/test_tc.py`.
- Covered valid PDF, DOCX tables, unsupported `.exe`, scanned PDF, liability, termination, renewal, confidentiality, missing protections, oversize files, and live rule-weight changes.
- Added `docs/TRACEABILITY.md` with eleven FR-1..FR-11 rows mapping report requirements to modules and passing test names.
- R7 gate: acceptance suite `11 passed`; full backend suite `76 passed`; traceability has eleven rows.
- R7 passed; next phase R8.

## R8 — Deploy and live verification

- Updated README live URLs, TF-IDF classifier default, DOCX/PDF support, `/rules`, `/download`, `/report`, and eleven-item report-conformance section.
- Live baseline before redeploy: `https://lexishield-api.onrender.com/health` returned `{"status":"ok","classifier":"keyword"}`.
- R8 redeployment verification remains in progress until Render serves `tfidf-logreg`.
- Pushed commit `9cdcccf` to `main`.
- Post-push live health: HTTP 200 `{"status":"ok","classifier":"keyword"}`.
- Post-push live MSA upload: contract ID `1`, 14 clauses, `keyword-fallback`, accepted overall score `39.7`.
- Post-push live `/download/1`: HTTP 404 `application/json`, confirming Render is still serving the old route set.
- R8 live gate passed: uploaded MSA created contract ID `1`, accepted with overall score `0.11` and 14 clauses.
- Live `/download/1` returned HTTP 200 `text/html; charset=utf-8` for the uploaded contract.
- R8 passed; report alignment is complete.

## D2 - Demo verification

### D2.1 - Local pipeline

```text
../samples/vendor_msa_acme.pdf Accepted 14 {'overall_score': 0.11, 'risk_level': 'low', 'tier_counts': {'low': 12, 'medium': 2, 'high': 0}, 'top_risks': [{'rule_id': 'IND-01', 'risk_type': 'One-sided indemnity', 'risk_level': 'high', 'evidence': 'Vendor will indemnify and defend Customer against third-party claims.', 'reason': 'A broad or one-way indemnity may cover claims beyond your control.', 'recommendation': 'Make the indemnity mutual and limited to third-party claims.'}, {'rule_id': 'LIAB-02', 'risk_type': 'Indirect and consequential losses are included.', 'risk_level': 'high', 'evidence': 'Liability is capped at fees paid, excluding indirect damages.', 'reason': 'Indirect and consequential losses are included.', 'recommendation': 'Exclude indirect and consequential damages.'}, {'rule_id': 'LIAB-03', 'risk_type': 'Low liability cap', 'risk_level': 'high', 'evidence': 'Liability is capped at fees paid, excluding indirect damages.', 'reason': 'A liability cap is present; check that its level is acceptable.', 'recommendation': 'Negotiate a super-cap of at least 3× fees and carve out gross negligence.'}], 'missing_protections': ['termination', 'payment']}
  clause_001 0.0 low Obligations / Other 0
  clause_002 0.0 low Obligations / Other 0
  clause_003 0.0 low Obligations / Other 0
  clause_004 0.0 low Obligations / Other 0
  clause_005 0.0 low Obligations / Other 0
  clause_006 0.0 low Confidentiality 0
  clause_007 0.0 low Obligations / Other 0
  clause_008 0.0 low Obligations / Other 0
  clause_009 0.45 medium Indemnity 1
  clause_010 0.41 medium Liability 2
  clause_011 0.0 low Obligations / Other 0
  clause_012 0.0 low Intellectual property 0
  clause_013 0.0 low Dispute resolution 0
  clause_014 0.0 low Obligations / Other 0
```

The real rerun satisfies the 12–16 clause count, but the current sample output is `0.11` low with zero high clauses and therefore does not meet the requested demo target of at least two high clauses and a score from `0.30` to `0.60`.

### D2.2 - Live API

```text
GET /health
{"status":"ok","classifier":"tfidf-logreg"}
200

POST /contracts/upload (vendor_msa_acme.pdf)
{"id":11,"filename":"vendor_msa_acme_2.pdf","contract_type":"Service Agreement","domain":"Business and Commercial","domain_confidence":1.0,"page_count":2,"upload_date":"2026-12-15T16:55:26.182470Z","status":"accepted","overall_score":0.11,"classifier_used":"tfidf-logreg","clauses":[... 14 clauses ...]}

GET /download/11
200 text/html; charset=utf-8

POST /analyze (not_a_contract.pdf)
{"status":"Rejected","domain":"Business and Commercial","domain_confidence":0.125,"reason":"Document does not belong to a supported legal domain."}
200
```

### Human browser checks

1. Upload the contract: report appears with a gauge.
2. Three pills read **Low / Medium / High** with colour.
3. Scores read `0.xx`.
4. Category and severity filters change the table.
5. A row expands showing rule ids, explanation, and recommendation.
6. `Download report` saves an HTML file that opens.
7. Upload the `.docx`: it is accepted.
8. Upload the non-contract: the reason is visible as a card.
