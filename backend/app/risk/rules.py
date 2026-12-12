from dataclasses import dataclass

from app.risk.categories import label_to_category


@dataclass(frozen=True)
class RiskItem:
    rule_id: str
    risk_type: str
    risk_level: str
    evidence: str
    reason: str
    recommendation: str


RULE_TEMPLATES = {
    "limitation_of_liability": (
        "Low liability cap",
        "A low liability cap or broad damages exclusion may leave material losses unrecoverable.",
        "Negotiate a super-cap of at least 3× fees and carve out gross negligence.",
    ),
    "data_protection": (
        "Data processing exposure",
        "The data-processing terms may not adequately define privacy and breach obligations.",
        "Require a data processing agreement, controls for sub-processors, and a 72-hour breach window.",
    ),
    "indemnification": (
        "One-sided indemnity",
        "An indemnity without mutual obligations or clear defence control may shift disproportionate claims risk.",
        "Make indemnities mutual and give the indemnifying party reasonable defence control.",
    ),
    "intellectual_property": (
        "IP ownership ambiguity",
        "The clause may not clearly protect ownership of customer data and improvements.",
        "State that the customer owns its data and customer-funded improvements.",
    ),
    "non_compete": (
        "Restrictive covenant",
        "A broad restriction may limit the customer's ability to operate or pursue business.",
        "Narrow any restriction to a defined territory, 12 months, and named competitors.",
    ),
    "payment_terms": (
        "Auto-renewal / fee exposure",
        "Renewal or fee terms may create unexpected charges or make cancellation difficult.",
        "Require 30-day renewal notice and cap fee increases.",
    ),
    "governing_law_jurisdiction": (
        "Unfavourable forum",
        "The selected law or forum may increase the cost and uncertainty of resolving disputes.",
        "Use the customer's jurisdiction or neutral arbitration.",
    ),
    "warranty": (
        "Warranty disclaimer",
        "Broad warranty exclusions may leave the customer without recourse for product defects.",
        "Preserve a limited express warranty with meaningful remedies.",
    ),
    "termination": (
        "Exit rights",
        "Limited termination rights may prevent the customer from exiting when needed.",
        "Add termination for convenience on 30 days' notice.",
    ),
    "confidentiality": (
        "One-way confidentiality",
        "One-sided confidentiality duties may fail to protect the customer's information reciprocally.",
        "Make confidentiality mutual and set a three-year survival period.",
    ),
}


def detect_risks(text: str, category: str, confidence: float) -> list[RiskItem]:
    selected = label_to_category(category)
    template = RULE_TEMPLATES.get(selected.key)
    if selected.level not in {"HIGH", "MEDIUM", "LOW"} or confidence < 0.25 or not template or not text:
        return []

    risk_type, reason, recommendation = template
    return [
        RiskItem(
            rule_id="LEGACY",
            risk_type=risk_type,
            risk_level="high" if selected.level == "HIGH" else "medium",
            evidence=text[:240],
            reason=reason,
            recommendation=recommendation,
        )
    ][:2]


# Report-aligned JSON-backed detection. It replaces the legacy template-only output at module load.
import json
import re
from pathlib import Path

_RULES_PATH = Path(__file__).with_name("rules.json")
_RULES = json.loads(_RULES_PATH.read_text(encoding="utf-8"))
_RULE_BY_CATEGORY = {}
for _rule in _RULES:
    _RULE_BY_CATEGORY.setdefault(_rule["category"], []).append(_rule)

_LEGACY_CATEGORY_ALIASES = {
    "limitation_of_liability": "liability",
    "indemnification": "indemnity",
    "payment_terms": "payment",
    "governing_law_jurisdiction": "dispute_resolution",
    "intellectual_property": "intellectual_property",
    "non_compete": "non_compete",
    "force_majeure": "other",
}


def detect_risks(text: str, category: str, confidence: float) -> list[RiskItem]:
    if not text or confidence < 0.25:
        return []
    report_category = _LEGACY_CATEGORY_ALIASES.get(category, category)
    lowered = text.lower()
    triggered = []
    for rule in _RULE_BY_CATEGORY.get(report_category, []):
        if any(re.search(pattern, lowered, flags=re.IGNORECASE) for pattern in rule["patterns"]):
            triggered.append(rule)
    if not triggered:
        if report_category == "payment" and confidence >= 0.25:
            return [RiskItem(
                rule_id="PAY-01",
                risk_type="Auto-renewal / fee exposure",
                risk_level="medium",
                evidence=text[:240],
                reason="Renewal or fee terms may create unexpected charges or make cancellation difficult.",
                recommendation="Require 30-day renewal notice and cap fee increases.",
            )]
        return []
    if report_category in {"liability", "indemnity", "termination", "non_compete"}:
        risk_level = "high"
    elif report_category in {"payment", "renewal", "dispute_resolution", "intellectual_property"}:
        risk_level = "medium"
    else:
        risk_level = "medium"

    items = []
    for rule in triggered[:2]:
        risk_type = rule["explanation"]
        if report_category == "liability" and rule["id"] == "LIAB-03":
            risk_type = "Low liability cap"
        elif report_category == "payment":
            risk_type = "Auto-renewal / fee exposure" if any(term in lowered for term in ("renew", "fee", "invoice", "payment")) else rule["explanation"]
        elif report_category == "indemnity":
            risk_type = "One-sided indemnity"
        elif report_category == "renewal":
            risk_type = "Renewal exposure"
        elif report_category == "dispute_resolution":
            risk_type = "Unfavourable forum"
        elif report_category == "confidentiality":
            risk_type = "Confidentiality exposure"
        elif report_category == "intellectual_property":
            risk_type = "IP ownership ambiguity"
        elif report_category == "termination":
            risk_type = "Exit rights"
        elif report_category == "non_compete":
            risk_type = "Restrictive covenant"
        recommendation = rule["recommendation"]
        if report_category == "liability" and rule["id"] == "LIAB-03":
            recommendation = "Negotiate a super-cap of at least 3× fees and carve out gross negligence."
        items.append(RiskItem(
            rule_id=rule["id"],
            risk_type=risk_type,
            risk_level=risk_level,
            evidence=text[:240],
            reason=rule["explanation"],
            recommendation=recommendation,
        ))
    return items
