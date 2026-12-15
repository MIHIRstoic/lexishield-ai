from pathlib import Path

import pytest
from docx import Document
from io import BytesIO

from app.api import routes
from app.models.contracts import Clause, Risk


SAMPLES = Path(__file__).resolve().parents[3] / "samples"
MSA = (SAMPLES / "vendor_msa_acme.pdf").read_bytes()
INVOICE = (SAMPLES / "not_a_contract.pdf").read_bytes()
def make_docx_bytes() -> bytes:
    document = Document()
    document.add_paragraph("This Master Services Agreement is between Acme Vendor and Customer.")
    document.add_heading("Fees", level=1)
    document.add_paragraph("Customer pays annual fees by invoice within thirty days of receipt.")
    document.add_heading("Limitation of Liability", level=1)
    document.add_paragraph("Liability is capped at fees paid, excluding indirect damages.")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Confidentiality"
    table.rows[0].cells[1].text = "Confidential information must remain protected."
    output = BytesIO()
    document.save(output)
    return output.getvalue()


RISK_PAYLOAD = {
    "risk_type": "Manual risk",
    "risk_level": "medium",
    "evidence": "Sample evidence",
    "reason": "A test risk.",
    "recommendation": "Review the clause.",
}


@pytest.mark.parametrize(
    "key",
    [
        "payment",
        "termination",
        "liability",
        "indemnity",
        "confidentiality",
        "intellectual_property",
        "renewal",
        "dispute_resolution",
        "non_compete",
        "other",
    ],
)
def test_risk_category_endpoint_contains_every_category(client, key):
    response = client.get("/risk/categories")

    assert response.status_code == 200
    category = next(item for item in response.json() if item["key"] == key)
    assert category["label"]
    assert category["level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", "/contracts/999", None),
        ("get", "/contracts/999/report", None),
        ("patch", "/contracts/999", {}),
        ("delete", "/contracts/999", None),
    ],
)
def test_missing_contract_routes_return_exact_404(client, method, path, payload):
    response = getattr(client, method)(path, json=payload) if payload is not None else getattr(client, method)(path)

    assert response.status_code == 404
    assert response.json()["detail"] == "Contract with id=999 not found."


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", "/clauses/999", None),
        ("delete", "/clauses/999", None),
        ("get", "/clauses/999/risks", None),
        ("post", "/clauses/999/risks", RISK_PAYLOAD),
    ],
)
def test_missing_clause_routes_return_exact_404(client, method, path, payload):
    response = (
        getattr(client, method)(path, json=payload)
        if payload is not None
        else getattr(client, method)(path)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Clause with id=999 not found."


def test_missing_risk_returns_exact_404(client):
    response = client.delete("/risks/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Risk with id=999 not found."


@pytest.mark.parametrize("query", ["skip=-1", "limit=0", "limit=501", "skip=1.5"])
def test_contract_pagination_rejects_out_of_bounds_values(client, query):
    response = client.get(f"/contracts?{query}")

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("filename", "content_type"),
    [
        ("notes.txt", "text/plain"),
    ],
)
def test_analyze_rejects_non_pdf_with_structured_detail(client, filename, content_type):
    response = client.post(
        "/analyze",
        files={"file": (filename, b"not a pdf", content_type)},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file type. Upload a PDF or DOCX contract."


@pytest.mark.parametrize(
    ("filename", "content_type"),
    [("notes.txt", "text/plain"), ("agreement.pdf.txt", "text/plain")],
)
def test_contract_upload_rejects_non_pdf(client, filename, content_type):
    response = client.post(
        "/contracts/upload",
        files={"file": (filename, b"not a pdf", content_type)},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file type. Upload a PDF or DOCX contract."


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/contracts/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "The uploaded file is empty."


def test_upload_rejects_pdf_without_magic_header(client):
    response = client.post(
        "/contracts/upload",
        files={"file": ("fake.pdf", b"not a pdf document", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "The uploaded file is not a valid PDF."


def test_upload_enforces_configured_file_size_limit(client, monkeypatch):
    monkeypatch.setattr(routes.settings, "MAX_UPLOAD_MB", 1)
    response = client.post(
        "/contracts/upload",
        files={"file": ("large.pdf", b"%PDF" + b"x" * (1024 * 1024), "application/pdf")},
    )

    assert response.status_code == 413


def test_analyze_accepts_pdf_without_persisting(client):
    response = client.post(
        "/analyze",
        files={"file": ("vendor_msa_acme.pdf", MSA, "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Accepted"
    assert response.json()["document"]["total_clauses"] == 14


def test_analyze_rejects_invoice_with_exact_four_keys(client):
    response = client.post(
        "/analyze",
        files={"file": ("invoice.pdf", INVOICE, "application/pdf")},
    )

    assert response.status_code == 200
    assert set(response.json()) == {"status", "domain", "domain_confidence", "reason"}
    assert response.json()["status"] == "Rejected"
    assert response.json()["domain_confidence"] < 0.35


def test_upload_persists_nested_contract_clause_risk_report(client):
    response = client.post(
        "/contracts/upload",
        files={"file": ("vendor_msa_acme.pdf", MSA, "application/pdf")},
    )

    assert response.status_code == 201
    contract = response.json()
    assert contract["status"] == "accepted"
    assert len(contract["clauses"]) == 14
    assert all("risks" in clause for clause in contract["clauses"])
    report = client.get(f"/contracts/{contract['id']}/report")
    assert report.status_code == 200
    assert len(report.json()["clauses"]) == 14


def test_missing_protections_report_alias_and_download(client):
    uploaded = client.post(
        "/contracts/upload",
        files={"file": ("vendor_msa_acme.pdf", MSA, "application/pdf")},
    ).json()
    contract_id = uploaded["id"]

    alias = client.get(f"/report/{contract_id}")
    assert alias.status_code == 200
    assert "missing_protections" in alias.json()

    download = client.get(f"/download/{contract_id}")
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("text/html")
    assert download.headers["content-disposition"] == f'attachment; filename="lexishield_report_{contract_id}.html"'
    body = download.text.lower()
    assert "overall score" in body
    assert "rule id" in body
    assert "missing protections" in body


def test_rejected_upload_is_saved_with_reason_and_empty_clauses(client):
    response = client.post(
        "/contracts/upload",
        files={"file": ("not_a_contract.pdf", INVOICE, "application/pdf")},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "rejected"
    assert response.json()["rejection_reason"]
    assert response.json()["clauses"] == []


def test_duplicate_upload_names_receive_incremental_suffix(client):
    filenames = []
    for _ in range(2):
        response = client.post(
            "/contracts/upload",
            files={"file": ("invoice.pdf", INVOICE, "application/pdf")},
        )
        assert response.status_code == 201
        filenames.append(response.json()["filename"])

    assert filenames == ["invoice.pdf", "invoice_1.pdf"]


def test_crud_round_trip_for_contract_clauses_and_risks(client):
    uploaded = client.post(
        "/contracts/upload",
        files={"file": ("vendor_msa_acme.pdf", MSA, "application/pdf")},
    ).json()
    contract_id = uploaded["id"]

    updated = client.patch(f"/contracts/{contract_id}", json={"contract_type": "Updated Agreement"})
    assert updated.status_code == 200
    assert updated.json()["contract_type"] == "Updated Agreement"
    assert client.get("/contracts?skip=0&limit=1").json()[0]["id"] == contract_id

    created_clause = client.post(
        f"/contracts/{contract_id}/clauses",
        json={"clause_number": "15", "heading": "Manual", "text": "A manually created clause with sufficient text."},
    )
    assert created_clause.status_code == 201
    clause_id = created_clause.json()["id"]
    assert client.get(f"/contracts/{contract_id}/clauses").status_code == 200
    assert client.get(f"/clauses/{clause_id}").status_code == 200

    created_risk = client.post(f"/clauses/{clause_id}/risks", json=RISK_PAYLOAD)
    assert created_risk.status_code == 201
    risk_id = created_risk.json()["id"]
    assert len(client.get(f"/clauses/{clause_id}/risks").json()) == 1
    assert len(client.get(f"/contracts/{contract_id}/risks").json()) >= 1
    assert client.delete(f"/risks/{risk_id}").status_code == 204
    assert client.delete(f"/clauses/{clause_id}").status_code == 204
    assert client.delete(f"/contracts/{contract_id}").status_code == 204


def test_deleting_contract_cascades_through_clauses_and_risks(client):
    contract = client.post(
        "/contracts/upload",
        files={"file": ("invoice.pdf", INVOICE, "application/pdf")},
    ).json()
    clause = client.post(
        f"/contracts/{contract['id']}/clauses",
        json={"clause_number": "1", "text": "A manual clause for cascade verification."},
    ).json()
    client.post(f"/clauses/{clause['id']}/risks", json=RISK_PAYLOAD)

    assert client.delete(f"/contracts/{contract['id']}").status_code == 204
    with client.app.state.test_session_factory() as db:
        assert db.query(Clause).filter(Clause.id == clause["id"]).count() == 0
        assert db.query(Risk).filter(Risk.clause_id == clause["id"]).count() == 0


def test_reanalyze_replaces_a_saved_contract_report(client):
    uploaded = client.post(
        "/contracts/upload",
        files={"file": ("vendor_msa_acme.pdf", MSA, "application/pdf")},
    ).json()

    response = client.post(f"/contracts/{uploaded['id']}/reanalyze")

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    assert len(response.json()["clauses"]) == 14


def test_upload_rate_limit_allows_hundred_requests_then_returns_429(client):
    request_data = {"file": ("invoice.pdf", INVOICE, "application/pdf")}
    for _ in range(100):
        assert client.post("/analyze", files=request_data).status_code == 200

    limited = client.post("/analyze", files=request_data)
    assert limited.status_code == 429


def test_upload_rate_limit_uses_configured_limit(client, monkeypatch):
    monkeypatch.setattr(routes.settings, "RATE_LIMIT_UPLOADS", 100)
    request_data = {"file": ("invoice.pdf", INVOICE, "application/pdf")}

    for _ in range(100):
        assert client.post("/analyze", files=request_data).status_code == 200

    assert client.post("/analyze", files=request_data).status_code == 429


def test_demo_api_key_is_enforced_only_when_configured(client, monkeypatch):
    monkeypatch.setattr(routes.settings, "DEMO_API_KEY", "demo-test-key")
    file_data = {"file": ("invoice.pdf", INVOICE, "application/pdf")}

    assert client.post("/analyze", files=file_data).status_code == 401
    response = client.post("/analyze", files=file_data, headers={"X-Demo-Key": "demo-test-key"})
    assert response.status_code == 200


def test_root_health_and_route_summaries_are_available(client):
    assert client.get("/").status_code == 200
    assert client.get("/health").json() == {"status": "ok", "classifier": "tfidf-logreg"}
    paths = client.get("/openapi.json").json()["paths"]
    assert len(paths) == 17
    assert all(operation.get("summary") for path in paths.values() for operation in path.values())


def test_docx_analysis_and_upload_delete_temp_files(client, tmp_path):
    docx_bytes = make_docx_bytes()
    docx_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    analysis = client.post("/analyze", files={"file": ("msa.docx", docx_bytes, docx_type)})
    assert analysis.status_code == 200
    assert analysis.json()["status"] == "Accepted"

    uploaded = client.post("/contracts/upload", files={"file": ("msa.docx", docx_bytes, docx_type)})
    assert uploaded.status_code == 201
    assert not list(tmp_path.iterdir())


def test_executable_upload_returns_exact_unsupported_message(client):
    response = client.post("/analyze", files={"file": ("payload.exe", b"MZ", "application/octet-stream")})
    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file type. Upload a PDF or DOCX contract."
