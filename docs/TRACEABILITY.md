# R7 — Report Traceability Matrix

| Report requirement | FR | Implementation module | Passing test |
|---|---|---|---|
| Upload and analyze a valid PDF contract | FR-1 | `backend/app/aiml/pipeline.py`, `backend/app/aiml/pdf_extract.py` | `tests/acceptance/test_tc.py::test_tc1_valid_pdf_is_accepted` |
| Accept DOCX contracts, including tables | FR-2 | `backend/app/aiml/docx_extract.py`, `backend/app/api/routes.py` | `tests/acceptance/test_tc.py::test_tc2_docx_table_is_accepted` |
| Reject unsupported file types with the exact message | FR-3 | `backend/app/api/routes.py` | `tests/acceptance/test_tc.py::test_tc3_exe_returns_exact_400_message` |
| Report scanned PDFs that contain no extractable text | FR-4 | `backend/app/aiml/pdf_extract.py`, `backend/app/api/routes.py` | `tests/acceptance/test_tc.py::test_tc4_scanned_pdf_has_explicit_no_text_error` |
| Detect unlimited liability as high risk | FR-5 | `backend/app/risk/rules.py`, `backend/app/risk/rules.json` | `tests/acceptance/test_tc.py::test_tc5_unlimited_liability_is_liability_and_high` |
| Detect termination at sole discretion with explanation | FR-6 | `backend/app/risk/rules.py`, `backend/app/risk/rules.json` | `tests/acceptance/test_tc.py::test_tc6_sole_discretion_is_medium_or_higher_with_explanation` |
| Detect auto-renewal and 90-day notice in Renewal | FR-7 | `backend/app/risk/rules.py`, `backend/app/risk/rules.json` | `tests/acceptance/test_tc.py::test_tc7_auto_renewal_90_day_notice_is_renewal` |
| Keep balanced confidentiality low risk | FR-8 | `backend/app/risk/rules.py`, `backend/app/aiml/pipeline.py` | `tests/acceptance/test_tc.py::test_tc8_balanced_confidentiality_is_low` |
| Report missing liability protection | FR-9 | `backend/app/aiml/pipeline.py`, `backend/app/api/routes.py` | `tests/acceptance/test_tc.py::test_tc9_no_liability_clause_is_in_missing_protections` |
| Reject oversized documents before analysis | FR-10 | `backend/app/aiml/pdf_extract.py`, `backend/app/api/routes.py` | `tests/acceptance/test_tc.py::test_tc10_oversize_is_rejected_before_processing` |
| Reload changed rule weights without code changes | FR-11 | `backend/app/risk/rules.py`, `backend/app/risk/rules.json`, `backend/app/api/routes.py` | `tests/acceptance/test_tc.py::test_tc11_changing_rule_weight_changes_score_without_code_change` |
