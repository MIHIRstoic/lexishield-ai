# Report Alignment Plan

| # | Report section | Current behaviour | Target behaviour | Phase | Status |
|---|---|---|---|---|---|
| 1 | Table 4.3 | Fifteen risk categories are implemented. | Ten report categories exactly as Table 4.3. | R1 | Complete |
| 2 | Rule specification | Risk rules are hardcoded in Python. | Fifteen rules in `app/risk/rules.json` with id, category, patterns, condition, weight, explanation, and recommendation. | R1 | Complete |
| 3 | Rule API | `GET /rules` and `PUT /rules` are absent. | Add `GET /rules` and `PUT /rules` with weight validation and reload. | R1 | Complete |
| 4 | Finding entity | Findings do not carry `rule_id`, and there is no Rule data entity. | Persist rules and expose `rule_id` on every finding/risk. | R1 | Complete |
| 5 | Clause and document scoring | Clause uses `weight × confidence × 100`; document uses severity mean plus bonus and four tiers. | Clause uses diminishing `1 - product(1-w)` and three Low/Medium/High bands at 0.30/0.60; scores remain 0–1. | R2 | Complete |
| 6 | Document scoring / critical categories | Document uses severity weighting plus a critical bonus. | Weighted average with liability, indemnity, and termination at 2.0, returned with three tier counts. | R2 | Complete |
| 7 | Report §5.2.4 / §5.5 classifier | Keyword or zero-shot classification is used. | TF-IDF word unigram/bigram plus Logistic Regression, committed joblib model, threshold 0.25, and low-confidence Other / Needs review. | R3 | Complete |
| 8 | FR-1, TC-2 / §5.7 | PDF only; uploaded files are retained. | Accept PDF and DOCX, delete temporary files after extraction, keep database rows. | R4 | Baseline |
| 9 | FR-10 | Only JSON report endpoints are available. | Add `GET /download/{contract_id}` returning printable HTML with report findings and attachments. | R5 | Baseline |
| 10 | Missing protections | Missing required protection categories are not exposed. | Return `summary.missing_protections` for liability, indemnity, confidentiality, termination, and payment. | R5 | Baseline |
| 11 | Report §4.8 UI | Four tiers, no category/severity filters, and non-expandable clause rows. | Three colour-and-text bands, category/severity filters, expandable rows, category chart, download, and missing-protections card. | R6 | Baseline |
