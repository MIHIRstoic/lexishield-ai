from dataclasses import dataclass


@dataclass(frozen=True)
class RiskCategory:
    key: str
    label: str
    level: str
    keywords: tuple[str, ...]
    explanation: str

    @property
    def weight(self) -> float:
        return {"LOW": 0.25, "MEDIUM": 0.5, "HIGH": 0.75, "CRITICAL": 1.0}[self.level]


CATEGORIES = (
    RiskCategory(
        "limitation_of_liability",
        "Limitation of Liability",
        "CRITICAL",
        ("liability cap", "cap on liability", "maximum liability", "capped at", "aggregate liability", "total liability", "shall not exceed", "limitation of liability", "limit liabilities", "no liability", "waive", "waiver of liability", "indirect damages", "consequential", "incidental damages", "special damages"),
        "Caps or excludes damages; a low/zero cap exposes the customer to uncapped financial risk.",
    ),
    RiskCategory(
        "indemnification",
        "Indemnification",
        "HIGH",
        ("indemnify", "indemnification", "hold harmless", "defend", "indemnified", "indemnifying party", "third party", "claim arising", "losses", "damages", "liability arising out of"),
        "Obligates one party to cover the other's losses/claims; broad or one-sided clauses create material risk.",
    ),
    RiskCategory(
        "termination",
        "Termination",
        "MEDIUM",
        ("terminate", "termination", "terminate for cause", "termination for", "notice period", "right to terminate", "termination fee", "without cause", "material breach", "cure period", "90 days", "30 days"),
        "Defines exit rights; for-cause-only or long notice periods can trap a customer in a bad contract.",
    ),
    RiskCategory(
        "confidentiality",
        "Confidentiality",
        "MEDIUM",
        ("confidential", "confidentiality", "non-disclosure", "nda", "trade secret", "proprietary", "disclosure", "non-discloser", "exclusions", "publicly known", "permitted disclosure"),
        "Restricts information use/share; overbroad or non-reciprocal terms may restrict the customer's own operations.",
    ),
    RiskCategory(
        "data_protection",
        "Data Protection & Privacy",
        "CRITICAL",
        ("gdpr", "ccpa", "data protection", "personal data", "privacy", "data controller", "data processor", "data subject", "breach", "notification", "subprocessor", "sub-processing", "data transfer", "consent", "retention", "right to deletion", "right to be forgotten"),
        "Regulates handling of personal data; non-compliant processor/controller terms carry large regulatory fines.",
    ),
    RiskCategory(
        "force_majeure",
        "Force Majeure",
        "MEDIUM",
        ("force majeure", "act of god", "events beyond", "not liable", "delay", "failure to perform", "government action", "pandemic", "unforeseeable", "reasonable efforts"),
        "Suspends performance on unforeseeable events; overbroad carve-outs can excuse non-performance entirely.",
    ),
    RiskCategory(
        "governing_law_jurisdiction",
        "Governing Law & Jurisdiction",
        "HIGH",
        ("governing law", "jurisdiction", "venue", "laws of", "courts of", "dispute", "arbitration", "arbitrate", "arbitration", "exclusive", "applicable law", "law governs", "forum", "choice of law"),
        "Picks the legal system; foreign/unfriendly jurisdictions raise cost and uncertainty for the customer.",
    ),
    RiskCategory(
        "payment_terms",
        "Payment Terms",
        "HIGH",
        ("payment", "fee", "fees", "invoice", "billing", "due", "payable", "price", "pricing", "taxes", "vat", "sales tax", "auto-renew", "renewal", "automatic", "subscription", "term", "annual"),
        "Sets price and payment obligations; hidden fees, auto-renewal, or vendor-friendly terms increase cost risk.",
    ),
    RiskCategory(
        "intellectual_property",
        "Intellectual Property",
        "HIGH",
        ("intellectual property", "ip", "patent", "trademark", "copyright", "licen", "license", "right to use", "ownership", "derivative", "infringement", "infringe", "reserved", "all rights reserved"),
        "Defines IP ownership/licensing; vendor retaining ownership of customer improvements is a risk.",
    ),
    RiskCategory(
        "non_compete",
        "Non-Compete / Restrictive Use",
        "CRITICAL",
        ("non-compete", "noncompete", "non-solicitation", "nonsolicit", "restricted", "exclusivity", "exclusive", "compete", "solicits", "customers", "prospects", "employees"),
        "Restricts post-relationship activity; broad non-competes/non-solicits can paralyze a customer's business.",
    ),
    RiskCategory(
        "warranty",
        "Warranty Disclaimer",
        "HIGH",
        ("warranty", "warranties", "disclaim", "as is", "as-is", "merchantability", "fitness for", "non-infringement", "no warranty", "expressly disclaimed", "warranted"),
        "Disclaims promises about the product; disclaimed essential warranties leave the customer with little recourse.",
    ),
    RiskCategory(
        "assignment",
        "Assignment",
        "MEDIUM",
        ("assign", "assignment", "delegate", "transfer", "sublicense", "subcontract", "consents", "prior written consent", "change of control"),
        "Restricts transfer of rights; prohibitions on assignment limit flexibility in corporate transactions.",
    ),
    RiskCategory(
        "severability",
        "Severability",
        "LOW",
        ("severable", "severability", "invalid", "unenforceable", "remainder"),
        "Fallback that saves the rest of the agreement if one provision is struck down; low inherent risk.",
    ),
    RiskCategory(
        "entire_agreement",
        "Entire Agreement",
        "LOW",
        ("entire agreement", "whole agreement", "supersedes", "merging", "merger", "in entire", "this agreement constitutes"),
        "States the contract is the complete deal; usually benign, but can exclude reliance defenses.",
    ),
)

OTHER = RiskCategory(
    "other",
    "Other / Unclassified",
    "LOW",
    (),
    "No specific risk signal matched; treated as low risk by default.",
)

BY_KEY = {category.key: category for category in (*CATEGORIES, OTHER)}
CANDIDATE_LABELS = tuple(category.label for category in CATEGORIES)
RISK_TIERS = {"critical": 76, "high": 51, "medium": 26, "low": 0}


def risk_level_for(score: float) -> str:
    if score >= RISK_TIERS["critical"]:
        return "critical"
    if score >= RISK_TIERS["high"]:
        return "high"
    if score >= RISK_TIERS["medium"]:
        return "medium"
    return "low"


def label_to_category(label: str | RiskCategory) -> RiskCategory:
    if isinstance(label, RiskCategory):
        return label
    normalized = label.strip().casefold()
    for category in (*CATEGORIES, OTHER):
        if normalized in (category.key.casefold(), category.label.casefold()):
            return category
    return OTHER
