from dataclasses import asdict, replace
import json
from pathlib import Path
from time import perf_counter

from app.aiml.classifiers import KEYWORD_CLASSIFIER_NAME, KeywordClassifier, get_classifier
from app.aiml.clause_segmenter import segment_clauses
from app.aiml.domain_screening import classify_contract_type, screen_domain
from app.aiml.pdf_extract import PipelineError, extract_pdf
from app.aiml.docx_extract import extract_docx
from app.aiml.text_clean import clean_pages
from app.core.config import Settings
from app.risk.categories import OTHER, label_to_category
from app.risk.engine import ClauseScore, clause_score, level, score_clause, score_document
from app.risk.rules import detect_risks


def _assemble_page_starts(pages: tuple[str, ...]) -> list[int]:
    starts = []
    offset = 0
    for page in pages:
        starts.append(offset)
        offset += len(page) + 2
    return starts


def _fallback_to_keyword(classifier):
    return KeywordClassifier() if classifier.classifier_used != KEYWORD_CLASSIFIER_NAME else classifier


_RULE_WEIGHTS = {
    rule["id"]: rule["weight"]
    for rule in json.loads((Path(__file__).parents[1] / "risk" / "rules.json").read_text(encoding="utf-8"))
}


def run_pipeline(pdf_bytes: bytes, filename: str) -> dict:
    started = perf_counter()
    settings = Settings()
    extracted = extract_docx(pdf_bytes, max_pages=settings.MAX_PAGES) if filename.lower().endswith(".docx") else extract_pdf(pdf_bytes, max_pages=settings.MAX_PAGES)
    pages = clean_pages(extracted.pages)
    text = "\n\n".join(page for page in pages if page).strip()
    if not text:
        raise PipelineError("No extractable text found in the PDF.")

    domain_result = screen_domain(text, threshold=settings.DOMAIN_THRESHOLD)
    if not domain_result["accepted"]:
        return {
            "status": "Rejected",
            "domain": domain_result["domain"],
            "domain_confidence": domain_result["domain_confidence"],
            "reason": domain_result["reason"],
        }

    contract_type = classify_contract_type(text, domain_result["domain"])
    clauses = segment_clauses(
        text,
        page_starts=_assemble_page_starts(pages),
    )
    classifier = get_classifier(settings.CLASSIFIER_MODE)
    scored: list[ClauseScore] = []
    results = []

    for clause in clauses:
        try:
            classification = classifier.classify(clause["text"])
        except Exception:
            classifier = _fallback_to_keyword(classifier)
            classification = classifier.classify(clause["text"])

        confidence = float(classification["score"])
        category = label_to_category(classification["label"])
        if confidence < settings.CONFIDENCE_THRESHOLD:
            category = OTHER
        base_score = score_clause(clause["text"], category, confidence)
        risks = [
            asdict(item)
            for item in detect_risks(clause["text"], category.key, confidence)
        ]
        triggered = [{"weight": _RULE_WEIGHTS.get(risk["rule_id"])} for risk in risks if risk.get("rule_id") in _RULE_WEIGHTS]
        formula_score = clause_score(triggered)
        clause_score_result = replace(base_score, score=formula_score, risk_level=level(formula_score))
        scored.append(clause_score_result)
        results.append(
            {
                **clause,
                "category": {
                    "key": category.key,
                    "label": category.label,
                    "level": category.level,
                },
                "confidence": clause_score_result.confidence,
                "risk_score": clause_score_result.score,
                "risk_level": clause_score_result.risk_level,
                "explanation": clause_score_result.explanation,
                "signals": list(clause_score_result.signals),
                "alternatives": classification["alternatives"],
                "risks": risks,
            }
        )

    document_score = score_document(scored)
    required = ["liability", "indemnity", "confidentiality", "termination", "payment"]
    present = {clause["category"]["key"] for clause in results}
    missing_protections = [category for category in required if category not in present]

    top_risks = [
        risk
        for clause in results
        for risk in clause["risks"]
    ][:5]
    return {
        "status": "Accepted",
        "document": {
            "filename": filename,
            "page_count": extracted.page_count,
            "char_count": len(text),
            "total_clauses": len(results),
        },
        "domain": {
            "domain": domain_result["domain"],
            "domain_confidence": domain_result["domain_confidence"],
        },
        "contract_type": contract_type,
        "summary": {
            "overall_score": document_score.overall_score,
            "risk_level": document_score.risk_level,
            "tier_counts": document_score.tier_counts,
            "top_risks": top_risks,
            "missing_protections": missing_protections,
        },
        "clauses": results,
        "meta": {
            "classifier_used": classifier.classifier_used,
            "confidence_threshold": settings.CONFIDENCE_THRESHOLD,
            "domain_threshold": settings.DOMAIN_THRESHOLD,
            "duration_ms": round((perf_counter() - started) * 1000, 2),
        },
    }
