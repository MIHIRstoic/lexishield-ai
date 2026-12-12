from contextlib import contextmanager
from html import escape
import pymupdf
import json
import logging
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.files import UPLOAD_DIR, save_upload
from app.crud import operations as crud
from app.models.contracts import Clause, Contract, Risk, Rule
from app.risk.categories import CATEGORIES, OTHER
from app.schemas.analysis import (
    AcceptedAnalysisSchema,
    ClauseCreate,
    ClauseSchema,
    ContractSchema,
    ContractUpdate,
    RiskCreate,
    RiskItemSchema,
)

try:
    from app.aiml.pipeline import PipelineError, run_pipeline
except ImportError:
    from app.aiml.pdf_extract import PipelineError
    from app.stubs import run_pipeline


logger = logging.getLogger(__name__)
settings = Settings()
router = APIRouter()
_upload_attempts: dict[str, list[float]] = {}
_upload_attempts_lock = Lock()


@contextmanager
def _database_operation(db: Session, entity: str):
    try:
        yield
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=f"Could not create {entity} due to a database integrity error.",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Database error while handling %s", entity)
        raise HTTPException(
            status_code=500,
            detail="An unexpected database error occurred.",
        ) from error


def _run_pipeline(pdf_bytes: bytes, filename: str) -> dict:
    return run_pipeline(pdf_bytes, filename)


def _check_api_key(api_key: str | None) -> None:
    if settings.DEMO_API_KEY and api_key != settings.DEMO_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing demo API key.")


def _enforce_upload_limit(client_ip: str) -> None:
    now = monotonic()
    with _upload_attempts_lock:
        attempts = [timestamp for timestamp in _upload_attempts.get(client_ip, []) if timestamp > now - 3600]
        if len(attempts) >= settings.RATE_LIMIT_UPLOADS:
            raise HTTPException(status_code=429, detail="Upload rate limit exceeded. Try again later.")
        attempts.append(now)
        _upload_attempts[client_ip] = attempts


async def _read_contract_file(file: UploadFile) -> bytes:
    filename = file.filename or ""
    content_type = file.content_type or "application/octet-stream"
    suffix = Path(filename.lower()).suffix
    docx_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if suffix not in {".pdf", ".docx"}:
        raise HTTPException(status_code=400, detail="Unsupported file type. Upload a PDF or DOCX contract.")
    if suffix == ".pdf" and content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=400, detail="Unsupported file type. Upload a PDF or DOCX contract.")
    if suffix == ".docx" and content_type not in {docx_type, "application/octet-stream", "application/zip"}:
        raise HTTPException(status_code=400, detail="Unsupported file type. Upload a PDF or DOCX contract.")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.MAX_UPLOAD_MB} MB limit.")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if suffix == ".pdf" and not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")
    if suffix == ".docx" and not content.startswith(b"PK"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid DOCX.")
    return content


def _dedupe_contract_filename(db: Session, filename: str) -> str:
    existing_names = {row.filename for row in db.query(Contract.filename).all()}
    if filename not in existing_names:
        return filename
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    version = 1
    while f"{stem}_{version}{suffix}" in existing_names:
        version += 1
    return f"{stem}_{version}{suffix}"


def _get_contract_or_404(db: Session, contract_id: int) -> Contract:
    contract = crud.get_contract(db, contract_id)
    if contract is None:
        raise HTTPException(status_code=404, detail=f"Contract with id={contract_id} not found.")
    return contract


def _get_clause_or_404(db: Session, clause_id: int) -> Clause:
    clause = crud.get_clause(db, clause_id)
    if clause is None:
        raise HTTPException(status_code=404, detail=f"Clause with id={clause_id} not found.")
    return clause


def _get_risk_or_404(db: Session, risk_id: int) -> Risk:
    risk = crud.get_risk(db, risk_id)
    if risk is None:
        raise HTTPException(status_code=404, detail=f"Risk with id={risk_id} not found.")
    return risk


def _analysis_clauses(analysis: dict) -> list[Clause]:
    clauses = []
    if analysis["status"] != "Accepted":
        return clauses
    for item in analysis.get("clauses", []):
        category = item.get("category") or {}
        clause = Clause(
            clause_number=str(item.get("clause_number") or ""),
            clause_type=category.get("key"),
            heading=item.get("heading"),
            text=item["text"],
            page_number=item.get("page_number"),
            confidence=item.get("confidence"),
            risk_score=item.get("risk_score"),
            risk_level=item.get("risk_level"),
        )
        clause.risks = [
            Risk(
                risk_type=risk.get("risk_type"),
                risk_level=risk.get("risk_level"),
                reason=risk.get("reason"),
                evidence=risk.get("evidence"),
                recommendation=risk.get("recommendation"),
                rule_id=risk.get("rule_id"),
            )
            for risk in item.get("risks", [])
        ]
        clauses.append(clause)
    return clauses


REQUIRED_PROTECTIONS = ["liability", "indemnity", "confidentiality", "termination", "payment"]


def missing_protections_for_clauses(clauses) -> list[str]:
    present = {clause.clause_type for clause in clauses if clause.clause_type}
    return [category for category in REQUIRED_PROTECTIONS if category not in present]


def _contract_from_analysis(filename: str, analysis: dict) -> Contract:
    accepted = analysis["status"] == "Accepted"
    contract = Contract(
        filename=filename,
        contract_type=(analysis.get("contract_type") or {}).get("contract_type"),
        domain=(analysis.get("domain") or {}).get("domain") if accepted else analysis.get("domain"),
        domain_confidence=(
            (analysis.get("domain") or {}).get("domain_confidence")
            if accepted
            else analysis.get("domain_confidence")
        ),
        page_count=(analysis.get("document") or {}).get("page_count"),
        status="accepted" if accepted else "rejected",
        overall_score=(analysis.get("summary") or {}).get("overall_score"),
        classifier_used=(analysis.get("meta") or {}).get("classifier_used"),
        clauses=_analysis_clauses(analysis),
    )
    return contract


def _category_payload(category) -> dict:
    return {
        "key": category.key,
        "label": category.label,
        "level": category.level,
        "keywords": list(category.keywords),
        "explanation": category.explanation,
    }


@router.post(
    "/analyze",
    summary="Analyze a PDF or DOCX contract without saving it",
    response_model=AcceptedAnalysisSchema | dict,
)
async def analyze_pdf(request: Request, file: UploadFile = File(...)):
    """Extract and analyze an uploaded PDF or DOCX without persisting its report."""
    _check_api_key(request.headers.get("X-Demo-Key"))
    _enforce_upload_limit(request.client.host if request.client else "unknown")
    contract_bytes = await _read_contract_file(file)
    filename = Path((file.filename or "contract.pdf").replace("\\", "/")).name
    try:
        return _run_pipeline(contract_bytes, filename)
    except PipelineError as error:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {error}") from error


@router.post(
    "/contracts/upload",
    summary="Upload and persist an analyzed contract",
    status_code=201,
)
async def upload_contract(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Validate, analyze, and persist the contract and its nested report atomically."""
    _check_api_key(request.headers.get("X-Demo-Key"))
    _enforce_upload_limit(request.client.host if request.client else "unknown")
    contract_bytes = await _read_contract_file(file)
    original_name = Path((file.filename or "contract.pdf").replace("\\", "/")).name
    original_name = _dedupe_contract_filename(db, original_name)
    try:
        saved_path = save_upload(contract_bytes, original_name)
        analysis = _run_pipeline(contract_bytes, saved_path.name)
    except PipelineError as error:
        if "saved_path" in locals():
            saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {error}") from error
    except OSError as error:
        logger.exception("Could not save uploaded contract")
        raise HTTPException(status_code=500, detail="Could not save uploaded contract.") from error

    contract = _contract_from_analysis(saved_path.name, analysis)
    try:
        with _database_operation(db, "contract"):
            created = crud.create_contract(db, contract)
            report = crud.get_contract_with_report(db, created.id)
    except HTTPException:
        saved_path.unlink(missing_ok=True)
        raise

    saved_path.unlink(missing_ok=True)
    if analysis["status"] == "Rejected":
        return {
            "id": report.id,
            "filename": report.filename,
            "status": "rejected",
            "rejection_reason": analysis["reason"],
            "clauses": [],
        }
    return ContractSchema.model_validate(report)


@router.get(
    "/contracts",
    summary="List contracts",
    response_model=list[ContractSchema],
)
def get_contracts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List saved contracts with bounded pagination."""
    with _database_operation(db, "contract"):
        return crud.list_contracts(db, skip, limit)


@router.get(
    "/contracts/{contract_id}",
    summary="Get a contract",
    response_model=ContractSchema,
)
def get_contract(contract_id: int, db: Session = Depends(get_db)):
    """Get one saved contract."""
    with _database_operation(db, "contract"):
        contract = _get_contract_or_404(db, contract_id)
        return crud.get_contract_with_report(db, contract.id)


@router.patch(
    "/contracts/{contract_id}",
    summary="Update a contract",
    response_model=ContractSchema,
)
def patch_contract(
    contract_id: int,
    update: ContractUpdate,
    db: Session = Depends(get_db),
):
    """Update editable contract metadata."""
    with _database_operation(db, "contract"):
        contract = _get_contract_or_404(db, contract_id)
        updated = crud.update_contract(db, contract, update.model_dump(exclude_unset=True))
        return crud.get_contract_with_report(db, updated.id)


@router.delete(
    "/contracts/{contract_id}",
    summary="Delete a contract",
    status_code=204,
    response_class=Response,
)
def delete_contract(contract_id: int, db: Session = Depends(get_db)):
    """Delete a contract and cascade through its clauses and risks."""
    with _database_operation(db, "contract"):
        contract = _get_contract_or_404(db, contract_id)
        crud.delete_contract(db, contract)
    return Response(status_code=204)


@router.get(
    "/contracts/{contract_id}/report",
    summary="Get a nested contract report",
    response_model=ContractSchema,
)
def get_contract_report(contract_id: int, db: Session = Depends(get_db)):
    """Return a contract with its clauses and each clause's risks."""
    with _database_operation(db, "contract"):
        report = crud.get_contract_with_report(db, contract_id)
        if report is None:
            raise HTTPException(status_code=404, detail=f"Contract with id={contract_id} not found.")
        payload = ContractSchema.model_validate(report).model_dump()
        payload["missing_protections"] = missing_protections_for_clauses(report.clauses)
        return payload


@router.get("/report/{contract_id}", summary="Get an aliased contract report", response_model=ContractSchema)
def get_contract_report_alias(contract_id: int, db: Session = Depends(get_db)):
    """Alias the canonical nested contract report route."""
    with _database_operation(db, "contract"):
        report = crud.get_contract_with_report(db, contract_id)
        if report is None:
            raise HTTPException(status_code=404, detail=f"Contract with id={contract_id} not found.")
        payload = ContractSchema.model_validate(report).model_dump()
        payload["missing_protections"] = missing_protections_for_clauses(report.clauses)
        return payload


@router.get("/download/{contract_id}", summary="Download contract report", response_class=HTMLResponse)
def download_contract_report(contract_id: int, db: Session = Depends(get_db)):
    """Return a printable HTML report for one saved contract."""
    with _database_operation(db, "contract"):
        report = crud.get_contract_with_report(db, contract_id)
        if report is None:
            raise HTTPException(status_code=404, detail=f"Contract with id={contract_id} not found.")

    missing = missing_protections_for_clauses(report.clauses)
    tier_counts = {"low": 0, "medium": 0, "high": 0}
    for clause in report.clauses:
        if clause.risk_level in tier_counts:
            tier_counts[clause.risk_level] += 1

    risk_rows = []
    high_rows = []
    for clause in report.clauses:
        for risk in clause.risks:
            risk_rows.append(
                f"<tr><td>{escape(clause.clause_type or 'other')}</td><td>{escape(risk.rule_id or '')}</td>"
                f"<td>{escape(risk.risk_level or '')}</td><td>{escape(risk.evidence or '')}</td>"
                f"<td>{escape(risk.reason or '')}</td><td>{escape(risk.recommendation or '')}</td></tr>"
            )
            if risk.risk_level == "high":
                high_rows.append(
                    f"<li><strong>{escape(risk.rule_id or '')}</strong>: {escape(risk.reason or '')} "
                    f"Recommendation: {escape(risk.recommendation or '')}</li>"
                )

    missing_html = "" if not missing else "<ul>" + "".join(f"<li>{escape(category)}</li>" for category in missing) + "</ul>"
    score = report.overall_score if report.overall_score is not None else 0.0
    level = "high" if score >= 0.60 else "medium" if score >= 0.30 else "low"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>LexiShield Report</title>
<style>body{{font-family:Arial,sans-serif;color:#0f172a;margin:40px}}table{{width:100%;border-collapse:collapse}}th,td{{border:1px solid #cbd5e1;padding:8px;text-align:left}}th{{background:#f1f5f9}}.low{{color:#047857}}.medium{{color:#b45309}}.high{{color:#be123c}}</style></head>
<body><h1>{escape(report.filename)}</h1><p>Date: {escape(report.upload_date.isoformat() if report.upload_date else '')}</p>
<h2>Overall score: {score:.2f} <span class="{level}">{level}</span></h2>
<p>Tier counts: Low {tier_counts['low']} | Medium {tier_counts['medium']} | High {tier_counts['high']}</p>
<h2>Risk table</h2><table><thead><tr><th>Category</th><th>Rule ID</th><th>Level</th><th>Evidence</th><th>Explanation</th><th>Recommendation</th></tr></thead><tbody>{''.join(risk_rows)}</tbody></table>
<h2>High-risk clauses</h2><ul>{''.join(high_rows)}</ul>
<h2>Missing protections</h2>{missing_html or '<p>No required protections are missing.</p>'}
</body></html>"""
    headers = {"Content-Disposition": f'attachment; filename="lexishield_report_{contract_id}.html"'}
    return HTMLResponse(content=html, headers=headers)


@router.post(
    "/contracts/{contract_id}/clauses",
    summary="Create a clause",
    status_code=201,
    response_model=ClauseSchema,
)
def post_clause(contract_id: int, clause: ClauseCreate, db: Session = Depends(get_db)):
    """Create a clause attached to a contract."""
    with _database_operation(db, "clause"):
        _get_contract_or_404(db, contract_id)
        created = crud.create_clause(
            db,
            Clause(contract_id=contract_id, **clause.model_dump()),
        )
        return crud.get_clause_with_risks(db, created.id)


@router.get(
    "/contracts/{contract_id}/clauses",
    summary="List clauses for a contract",
    response_model=list[ClauseSchema],
)
def get_clauses(contract_id: int, db: Session = Depends(get_db)):
    """List clauses for a contract."""
    with _database_operation(db, "clause"):
        _get_contract_or_404(db, contract_id)
        return crud.list_clauses(db, contract_id)


@router.get(
    "/clauses/{clause_id}",
    summary="Get a clause",
    response_model=ClauseSchema,
)
def get_clause(clause_id: int, db: Session = Depends(get_db)):
    """Get a clause and its risks."""
    with _database_operation(db, "clause"):
        _get_clause_or_404(db, clause_id)
        return crud.get_clause_with_risks(db, clause_id)


@router.delete(
    "/clauses/{clause_id}",
    summary="Delete a clause",
    status_code=204,
    response_class=Response,
)
def delete_clause(clause_id: int, db: Session = Depends(get_db)):
    """Delete a clause and cascade through its risks."""
    with _database_operation(db, "clause"):
        clause = _get_clause_or_404(db, clause_id)
        crud.delete_clause(db, clause)
    return Response(status_code=204)


@router.post(
    "/clauses/{clause_id}/risks",
    summary="Create a clause risk",
    status_code=201,
    response_model=RiskItemSchema,
)
def post_risk(clause_id: int, risk: RiskCreate, db: Session = Depends(get_db)):
    """Create a risk attached to a clause."""
    with _database_operation(db, "risk"):
        _get_clause_or_404(db, clause_id)
        return crud.create_risk(db, Risk(clause_id=clause_id, **risk.model_dump()))


@router.get(
    "/clauses/{clause_id}/risks",
    summary="List risks for a clause",
    response_model=list[RiskItemSchema],
)
def get_clause_risks(clause_id: int, db: Session = Depends(get_db)):
    """List risks attached to a clause."""
    with _database_operation(db, "risk"):
        _get_clause_or_404(db, clause_id)
        return crud.list_risks_for_clause(db, clause_id)


@router.get(
    "/contracts/{contract_id}/risks",
    summary="List risks for a contract",
    response_model=list[RiskItemSchema],
)
def get_contract_risks(contract_id: int, db: Session = Depends(get_db)):
    """List all risks associated with a contract."""
    with _database_operation(db, "risk"):
        _get_contract_or_404(db, contract_id)
        return crud.list_risks_for_contract(db, contract_id)


@router.delete(
    "/risks/{risk_id}",
    summary="Delete a risk",
    status_code=204,
    response_class=Response,
)
def delete_risk(risk_id: int, db: Session = Depends(get_db)):
    """Delete one risk."""
    with _database_operation(db, "risk"):
        risk = _get_risk_or_404(db, risk_id)
        crud.delete_risk(db, risk)
    return Response(status_code=204)


RULES_PATH = Path(__file__).resolve().parents[1] / "risk" / "rules.json"


def _rule_payload(rule: Rule) -> dict:
    return {
        "id": rule.id,
        "category": rule.category,
        "patterns": rule.patterns,
        "condition": getattr(rule, "condition", None),
        "weight": rule.weight,
        "explanation": rule.explanation,
        "recommendation": rule.recommendation,
    }


@router.get("/rules", summary="List configured report rules")
def get_rules(db: Session = Depends(get_db)):
    """List the configured rules in category and id order."""
    return [_rule_payload(rule) for rule in db.query(Rule).order_by(Rule.id).all()]


@router.put("/rules", summary="Replace configured report rules")
def put_rules(rules: list[dict], db: Session = Depends(get_db)):
    """Validate, persist, and reload report rules."""
    for rule in rules:
        if not isinstance(rule.get("weight"), (int, float)) or not 0 <= rule["weight"] <= 1:
            raise HTTPException(status_code=400, detail="Rule weight must be between 0 and 1.")
        if not rule.get("id") or rule.get("category") not in {category.key for category in CATEGORIES}:
            raise HTTPException(status_code=400, detail="Invalid rule id or category.")
        if not isinstance(rule.get("patterns"), list):
            raise HTTPException(status_code=400, detail="Rule patterns must be a list.")
    try:
        RULES_PATH.write_text(json.dumps(rules, indent=2) + "\n", encoding="utf-8")
    except OSError as error:
        raise HTTPException(status_code=500, detail="Could not write rules configuration.") from error
    db.query(Rule).delete()
    for rule in rules:
        db.add(Rule(id=rule["id"], category=rule["category"], patterns=rule["patterns"], condition=rule.get("condition"), weight=rule["weight"], explanation=rule["explanation"], recommendation=rule["recommendation"]))
    db.commit()
    return [_rule_payload(rule) for rule in db.query(Rule).order_by(Rule.id).all()]


@router.get(
    "/risk/categories",
    summary="List risk categories",
)
def get_risk_categories():
    """List the supported risk categories."""
    return [_category_payload(category) for category in CATEGORIES]


@router.post(
    "/contracts/{contract_id}/reanalyze",
    summary="Reanalyze a saved contract",
    response_model=ContractSchema | dict,
)
def reanalyze_contract(
    contract_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    """Re-run analysis on the saved PDF and replace its nested report."""
    _check_api_key(request.headers.get("X-Demo-Key"))
    with _database_operation(db, "contract"):
        contract = _get_contract_or_404(db, contract_id)
        saved_path = Path(UPLOAD_DIR) / contract.filename
        if saved_path.is_file():
            pdf_bytes = saved_path.read_bytes()
        else:
            document_text = "\n\n".join(
                f"{clause.clause_number or index}. {clause.heading or 'Clause'}\n{clause.text}"
                for index, clause in enumerate(contract.clauses, start=1)
                if clause.text
            )
            document = pymupdf.open()
            page = document.new_page()
            page.insert_textbox(pymupdf.Rect(45, 45, 550, 790), document_text, fontsize=10)
            pdf_bytes = document.tobytes()
            document.close()
        try:
            analysis = _run_pipeline(pdf_bytes, contract.filename)
        except PipelineError as error:
            raise HTTPException(status_code=500, detail=f"Analysis failed: {error}") from error
        contract.clauses.clear()
        accepted = analysis["status"] == "Accepted"
        contract.contract_type = (analysis.get("contract_type") or {}).get("contract_type")
        contract.domain = (
            (analysis.get("domain") or {}).get("domain")
            if accepted
            else analysis.get("domain")
        )
        contract.domain_confidence = (
            (analysis.get("domain") or {}).get("domain_confidence")
            if accepted
            else analysis.get("domain_confidence")
        )
        contract.page_count = (analysis.get("document") or {}).get("page_count")
        contract.status = "accepted" if accepted else "rejected"
        contract.overall_score = (analysis.get("summary") or {}).get("overall_score")
        contract.classifier_used = (analysis.get("meta") or {}).get("classifier_used")
        contract.clauses.extend(_analysis_clauses(analysis))
        db.commit()
        report = crud.get_contract_with_report(db, contract_id)
    if analysis["status"] == "Rejected":
        return {
            "id": report.id,
            "filename": report.filename,
            "status": "rejected",
            "rejection_reason": analysis["reason"],
            "clauses": [],
        }
    return ContractSchema.model_validate(report)
