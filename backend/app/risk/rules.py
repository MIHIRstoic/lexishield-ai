from dataclasses import dataclass

from app.risk.categories import label_to_category


@dataclass(frozen=True)
class RiskItem:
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
    if selected.level not in {"HIGH", "CRITICAL"} or confidence < 0.25 or not template or not text:
        return []

    risk_type, reason, recommendation = template
    return [
        RiskItem(
            risk_type=risk_type,
            risk_level="high" if selected.level == "CRITICAL" else "medium",
            evidence=text[:240],
            reason=reason,
            recommendation=recommendation,
        )
    ][:2]
