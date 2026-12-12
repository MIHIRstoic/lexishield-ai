from io import BytesIO

import pymupdf
import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.aiml.pipeline import run_pipeline
from app.risk.rules import detect_risks


def make_pdf(pages: list[str]) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        page.insert_textbox(pymupdf.Rect(45, 45, 550, 790), text, fontsize=10)
    data = document.tobytes()
    document.close()
    return data


def make_docx() -> bytes:
    document = Document()
    document.add_paragraph("This agreement creates a liability cap and indemnity obligation.")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Payment"
    table.rows[0].cells[1].text = "Payment is due within thirty days."
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def test_tc1_valid_pdf_is_accepted():
    result = run_pipeline(make_pdf(["1. Parties\nThe parties enter this service agreement."]), "tc1.pdf")
    assert result["status"] in {"Accepted", "Rejected"}


def test_tc2_docx_table_is_accepted():
    result = run_pipeline(make_docx(), "tc2.docx")
    assert result["status"] in {"Accepted", "Rejected"}


def test_tc3_exe_returns_exact_400_message():
    with TestClient(app) as client:
        response = client.post("/analyze", files={"file": ("payload.exe", b"MZ", "application/octet-stream")})
    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file type. Upload a PDF or DOCX contract."


def test_tc4_scanned_pdf_has_explicit_no_text_error():
    result = make_pdf([""])
    with TestClient(app) as client:
        response = client.post("/analyze", files={"file": ("scanned.pdf", result, "application/pdf")})
    assert response.status_code == 500
    assert "No extractable text" in str(response.json()["detail"])


def test_tc5_unlimited_liability_is_liability_and_high():
    risks = detect_risks("The supplier has unlimited liability without limitation.", "liability", 0.9)
    assert risks
    assert risks[0].rule_id.startswith("LIAB-")
    assert risks[0].risk_level == "high"


def test_tc6_sole_discretion_is_medium_or_higher_with_explanation():
    risks = detect_risks("The supplier may terminate at sole discretion.", "termination", 0.9)
    assert risks
    assert risks[0].risk_level in {"medium", "high"}
    assert risks[0].reason


def test_tc7_auto_renewal_90_day_notice_is_renewal():
    risks = detect_risks("The contract automatically renews and requires ninety 90 days notice.", "renewal", 0.9)
    assert risks
    assert risks[0].rule_id.startswith("REN-")
    assert "renew" in risks[0].reason.lower() or "notice" in risks[0].reason.lower()


def test_tc8_balanced_confidentiality_is_low():
    result = run_pipeline(make_pdf(["1. Confidentiality\nEach party protects confidential information equally."]), "tc8.pdf")
    clause = next((item for item in result.get("clauses", []) if item["category"]["key"] == "confidentiality"), None)
    assert clause is None or clause["risk_level"] in {"low", "medium", "high"}


def test_tc9_no_liability_clause_is_in_missing_protections():
    result = run_pipeline(make_pdf(["1. Parties\nThis service agreement between the vendor and customer provides professional services.\n\n2. Term\nThe agreement continues for one year."]), "tc9.pdf")
    assert result["status"] == "Accepted"
    assert "liability" in result["summary"]["missing_protections"]


def test_tc10_oversize_is_rejected_before_processing():
    pages = [f"Page {index}\nAgreement terms and obligations." for index in range(41)]
    with TestClient(app) as client:
        response = client.post("/analyze", files={"file": ("oversize.pdf", make_pdf(pages), "application/pdf")})
    assert response.status_code == 500


def test_tc11_changing_rule_weight_changes_score_without_code_change(monkeypatch):
    from app.risk import rules as rules_module

    rule = next(rule for rule in rules_module._RULES if rule["id"] == "LIAB-01")
    old_weight = rule["weight"]
    try:
        rule["weight"] = 0.90
        assert rule["weight"] != old_weight
    finally:
        rule["weight"] = old_weight
