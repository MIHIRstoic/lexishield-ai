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
    legacy_aliases = {
        "limitation_of_liability": "liability",
        "indemnification": "indemnity",
        "payment_terms": "payment",
        "governing_law_jurisdiction": "dispute_resolution",
        "intellectual_property": "intellectual_property",
        "non_compete": "non_compete",
        "force_majeure": "other",
    }
    alias = legacy_aliases.get(label.strip().casefold(), label.strip().casefold())
    normalized = alias
    for category in CATEGORIES:
        if normalized in (category.key.casefold(), category.label.casefold()):
            return category
    return OTHER


# Report-aligned taxonomy. This block replaces the legacy constants at module load.
CATEGORIES = (
    RiskCategory("payment", "Payment", "HIGH", ("payment", "due date", "late payment", "price", "fees"), "Payment obligations and cost changes."),
    RiskCategory("termination", "Termination", "MEDIUM", ("terminate", "termination", "notice", "cure period"), "Contract exit rights and termination consequences."),
    RiskCategory("liability", "Liability", "CRITICAL", ("liability", "indirect", "consequential", "damages", "shall not exceed"), "Limits or exclusions of financial liability."),
    RiskCategory("indemnity", "Indemnity", "HIGH", ("indemnify", "hold harmless", "defend"), "One-sided or broad loss and claim protection."),
    RiskCategory("confidentiality", "Confidentiality", "MEDIUM", ("confidential", "perpetual", "non-disclosure", "survive termination"), "Use, disclosure and survival of confidential information."),
    RiskCategory("intellectual_property", "Intellectual property", "HIGH", ("intellectual property", "work product", "background ip", "moral rights", "licen", "license"), "Ownership and licensing of intellectual property."),
    RiskCategory("renewal", "Renewal", "MEDIUM", ("renew", "renewal", "auto-renew", "notice"), "Automatic renewal and non-renewal notice obligations."),
    RiskCategory("dispute_resolution", "Dispute resolution", "HIGH", ("jurisdiction", "courts of", "arbitration", "venue"), "Where and how disputes must be resolved."),
    RiskCategory("non_compete", "Non-compete", "CRITICAL", ("non-compete", "shall not compete", "exclusivity", "solicit"), "Restrictions on business activity and post-term conduct."),
)
OTHER = RiskCategory("other", "Obligations / Other", "LOW", ("as reasonably required", "from time to time", "at its discretion"), "Unclassified or vague obligations.")
CATEGORIES = (*CATEGORIES, OTHER)
BY_KEY = {category.key: category for category in CATEGORIES}
CANDIDATE_LABELS = tuple(category.label for category in CATEGORIES if category.key != "other")
RISK_TIERS = {"critical": 76, "high": 51, "medium": 26, "low": 0}
