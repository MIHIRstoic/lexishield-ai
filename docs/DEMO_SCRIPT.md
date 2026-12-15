# LexiShield AI — 10-Minute Demo Script

## Pre-demo setup

About 10 minutes before presenting, warm the Render API twice. The free instance can take about 50 seconds to cold-start.

```bash
curl https://lexishield-api.onrender.com/health
curl https://lexishield-api.onrender.com/health
```

Use:

- App: https://lexishield-ai.vercel.app
- API docs: https://lexishield-api.onrender.com/docs
- PDF: `Acme_Vendor_MSA_2026.pdf`
- DOCX: the same contract saved with a `.docx` version
- Non-contract: `team-update.pdf`

| Step | Action | Expected |
|---|---|---|
| 1 | Open https://lexishield-ai.vercel.app | Landing page with the LexiShield AI gradient headline |
| 2 | Sign in with prefilled `alex.rivera@legaltech.io` | Mock-auth dashboard with live contract counts |
| 3 | Upload `Acme_Vendor_MSA_2026.pdf` | Accepted report, 16 clauses, gauge around 0.4–0.5 |
| 4 | Point to the two **High** clauses | Payment Terms and Termination |
| 5 | Open the worst clause | Rule IDs, highlighted evidence, explanation, and recommendation |
| 6 | Use the severity filter | Table narrows to High clauses |
| 7 | Click `Download report` | A printable HTML report downloads and opens |
| 8 | Upload the `.docx` version | Same analysis flow and 0–1 report, proving FR-1 |
| 9 | Upload `team-update.pdf` | Rejected with a visible document-rejection card |
| 10 | Open https://lexishield-api.onrender.com/docs | Interactive API documentation for the 18 endpoints |
