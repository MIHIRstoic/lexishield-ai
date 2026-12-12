from contextlib import contextmanager
import json
import logging
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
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


async def _read_pdf(file: UploadFile) -> bytes:
    filename = file.filename or ""
    content_type = file.content_type or "application/octet-stream"
    if not filename.lower().endswith(".pdf") or content_type not in {
        "application/pdf",
        "application/octet-stream",
    }:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Invalid file type.",
                "expected": "application/pdf",
                "received": content_type,
            },
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    pdf_bytes = await file.read(max_bytes + 1)
    if len(pdf_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.MAX_UPLOAD_MB} MB limit.")
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if not pdf_bytes.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")
    return pdf_bytes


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
    summary="Analyze a PDF contract without saving it",
    response_model=AcceptedAnalysisSchema | dict,
)
async def analyze_pdf(request: Request, file: UploadFile = File(...)):
    """Extract and analyze an uploaded PDF without persisting its report."""
    _check_api_key(request.headers.get("X-Demo-Key"))
    _enforce_upload_limit(request.client.host if request.client else "unknown")
    pdf_bytes = await _read_pdf(file)
    filename = Path((file.filename or "contract.pdf").replace("\\", "/")).name
    try:
        return _run_pipeline(pdf_bytes, filename)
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
    pdf_bytes = await _read_pdf(file)
    original_name = Path((file.filename or "contract.pdf").replace("\\", "/")).name
    try:
        saved_path = save_upload(pdf_bytes, original_name)
        analysis = _run_pipeline(pdf_bytes, saved_path.name)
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
        return report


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
        if not saved_path.is_file():
            raise HTTPException(
                status_code=404,
                detail=f"Uploaded PDF for contract with id={contract_id} not found.",
            )
        pdf_bytes = saved_path.read_bytes()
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
