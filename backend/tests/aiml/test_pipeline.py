import pymupdf
import pytest

from app.aiml.classifiers import (
    KEYWORD_CLASSIFIER_NAME,
    TFIDF_CLASSIFIER_NAME,
    KeywordClassifier,
    get_classifier,
)
from app.aiml.clause_segmenter import segment_clauses, snippet
from app.aiml.domain_screening import classify_contract_type, screen_domain
from app.aiml.pdf_extract import PipelineError, extract_pdf
from app.aiml.pipeline import run_pipeline
from app.aiml.text_clean import clean_text


MSA_CLAUSES = (
    ("Parties", "This Master Services Agreement is between Acme Vendor and Customer."),
    ("Services", "Vendor provides professional services to Customer under this agreement."),
    ("Term", "The agreement starts on the effective date and continues for one year."),
    ("Fees", "Customer pays annual fees by invoice within thirty days of receipt."),
    ("Renewal", "The subscription automatically renews unless either party gives notice."),
    ("Confidentiality", "Each party protects confidential information and trade secrets."),
    ("Data Processing", "Vendor processes personal data under GDPR and a data processing agreement."),
    ("Sub-processors", "Vendor gives notice before appointing a subprocessor to process data."),
    ("Indemnification", "Vendor will indemnify and defend Customer against third-party claims."),
    ("Limitation of Liability", "Liability is capped at fees paid, excluding indirect damages."),
    ("Warranty", "Vendor warrants the services and disclaims implied warranties."),
    ("Intellectual Property", "Customer retains ownership of its data and intellectual property."),
    ("Governing Law", "This agreement is governed by the laws of New York, with disputes in its courts."),
    ("Entire Agreement", "This agreement supersedes prior agreements and constitutes the entire agreement."),
)


def make_pdf(pages: list[str]) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        page.insert_textbox(pymupdf.Rect(45, 45, 550, 790), text, fontsize=10)
    data = document.tobytes()
    document.close()
    return data


def make_msa_pdf() -> bytes:
    sections = [f"{number}. {heading}\n{body}" for number, (heading, body) in enumerate(MSA_CLAUSES, 1)]
    return make_pdf(["\n\n".join(sections[:7]), "\n\n".join(sections[7:])])


def test_pdf_extraction_page_numbers_limits_and_errors():
    extracted = extract_pdf(make_pdf(["Agreement between two parties.", "The second page has terms."]))

    assert extracted.page_count == 2
    assert len(extracted.pages) == 2
    assert "Agreement" in extracted.text
    with pytest.raises(PipelineError, match="page limit"):
        extract_pdf(make_pdf(["Page one", "Page two"]), max_pages=1)
    with pytest.raises(PipelineError, match="could not be read"):
        extract_pdf(b"not a PDF")
    with pytest.raises(PipelineError, match="No extractable text"):
        extract_pdf(make_pdf([""]))


def test_cleaning_normalizes_text_and_removes_repeated_headers():
    cleaned = clean_text(
        "unused",
        pages=[
            "MASTER AGREEMENT\r\nRepre-\nsentation “A”—B\nx",
            "MASTER AGREEMENT\r\nServices – fees\nx",
        ],
    )

    assert "MASTER AGREEMENT" not in cleaned
    assert "Representation \"A\"-B" in cleaned
    assert "Services - fees" in cleaned
    assert "\nx" not in cleaned


def test_domain_and_contract_type_screening_accepts_contract_and_rejects_invoice():
    contract = "This services agreement is between vendor and customer. " * 3
    screened = screen_domain(contract)

    assert screened["accepted"]
    assert screened["domain"] == "Business and Commercial"
    assert classify_contract_type(contract, screened["domain"])["contract_type"] == "Service Agreement"

    invoice = screen_domain("Invoice #42\nAmount due: $120.00\nPayment due in 30 days.")
    assert not invoice["accepted"]
    assert invoice["domain_confidence"] < 0.35


def test_clause_segmentation_skips_short_bodies_without_merging():
    text = (
        "1. Parties\nThe parties agree this provision establishes the full legal relationship.\n\n"
        "2. Short\nBrief.\n\n"
        "3. Termination\nEither party may terminate after giving written notice."
    )
    clauses = segment_clauses(text)

    assert [clause["clause_id"] for clause in clauses] == ["clause_001", "clause_002"]
    assert [clause["heading"] for clause in clauses] == ["Parties", "Termination"]
    assert snippet("a" * 130) == "a" * 120


def test_keyword_classifier_fallback_is_singleton_and_leading_boundary_match():
    classifier = get_classifier("keyword")
    result = classifier.classify("The licensor grants a license for intellectual property.")

    assert classifier is get_classifier("keyword")
    assert classifier.classifier_used == KEYWORD_CLASSIFIER_NAME
    assert result["label"] == "Intellectual property"
    assert 0.25 <= result["score"] <= 1.0
    assert len(result["alternatives"]) == 3
    assert isinstance(classifier, KeywordClassifier)


def test_pipeline_accepts_msa_with_scored_clauses_under_five_seconds():
    result = run_pipeline(make_msa_pdf(), "vendor_msa_acme.pdf")

    assert result["status"] == "Accepted"
    assert 12 <= result["document"]["total_clauses"] <= 16
    assert all(clause["risk_score"] is not None for clause in result["clauses"])
    assert result["clauses"][0]["page_number"] == 1
    assert result["clauses"][-1]["page_number"] == 2
    assert result["meta"]["classifier_used"] in {KEYWORD_CLASSIFIER_NAME, TFIDF_CLASSIFIER_NAME}
    assert result["meta"]["duration_ms"] < 5000


def test_pipeline_rejects_invoice_with_exact_four_key_payload():
    invoice = make_pdf(["Invoice #42\nAmount due: $120.00\nPayment due in 30 days."])
    result = run_pipeline(invoice, "not_a_contract.pdf")

    assert result["status"] == "Rejected"
    assert set(result) == {"status", "domain", "domain_confidence", "reason"}
    assert result["domain_confidence"] < 0.35
