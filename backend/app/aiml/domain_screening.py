from collections.abc import Sequence


DOMAIN_LABELS = (
    "Business and Commercial",
    "Real Estate and Property",
    "Construction and Engineering",
)
CONTRACT_TYPE_LABELS = (
    "Service Agreement",
    "Employment Contract",
    "Non-Disclosure Agreement (NDA)",
    "Partnership Agreement",
    "Licensing Agreement",
    "Sale",
    "Lease",
    "Rental",
    "Mortgage",
    "Property Management",
    "Construction Contract",
    "Subcontractor Agreement",
    "Design-Build Contract",
    "EPC Contract",
)
CLAUSE_LABELS = (
    "Parties",
    "Effective Date",
    "Termination",
    "Payment",
    "Penalties",
    "Indemnification",
    "Limitation of Liability",
    "Governing Law",
    "Dispute Resolution",
    "Confidentiality",
)

_DOMAIN_KEYWORDS = {
    DOMAIN_LABELS[0]: (
        "agreement", "party", "parties", "fees", "services", "invoice", "indemnity",
        "indemnify", "governing law", "confidentiality", "termination", "vendor", "customer",
    ),
    DOMAIN_LABELS[1]: (
        "lease", "tenant", "landlord", "premises", "rent", "property", "mortgage",
        "dwelling", "security deposit",
    ),
    DOMAIN_LABELS[2]: (
        "contractor", "works", "site", "engineer", "drawings", "epc", "subcontractor",
        "defects liability", "practical completion", "bill of quantities",
    ),
}
_CONTRACT_TYPE_RULES: dict[str, tuple[str, ...]] = {
    "Service Agreement": ("service agreement", "services", "vendor", "customer"),
    "Employment Contract": ("employment", "employee", "employer", "salary"),
    "Non-Disclosure Agreement (NDA)": ("non-disclosure", "confidentiality", "confidential information", "nda"),
    "Partnership Agreement": ("partnership", "partner", "partners", "joint venture"),
    "Licensing Agreement": ("licensing", "license", "licence", "intellectual property"),
    "Sale": ("sale", "seller", "buyer", "purchase price"),
    "Lease": ("lease", "tenant", "landlord", "rent"),
    "Rental": ("rental", "renter", "rental period", "rent"),
    "Mortgage": ("mortgage", "borrower", "lender", "principal"),
    "Property Management": ("property management", "manager", "managed property", "tenant"),
    "Construction Contract": ("construction contract", "contractor", "works", "site"),
    "Subcontractor Agreement": ("subcontractor", "subcontract", "main contractor", "works"),
    "Design-Build Contract": ("design-build", "design and build", "designer", "contractor"),
    "EPC Contract": ("epc", "engineering", "procurement", "construction"),
}
_DOMAIN_CONTRACT_TYPES = {
    DOMAIN_LABELS[0]: CONTRACT_TYPE_LABELS[:5],
    DOMAIN_LABELS[1]: CONTRACT_TYPE_LABELS[5:10],
    DOMAIN_LABELS[2]: CONTRACT_TYPE_LABELS[10:],
}


def _keyword_hits(text: str, keywords: Sequence[str]) -> int:
    lowered = text.lower()
    return sum(keyword in lowered for keyword in keywords)


def screen_domain(text: str, threshold: float = 0.35) -> dict:
    sample = text[:3000].lower()
    scored = [
        (min(1.0, _keyword_hits(sample, keywords) / 8), domain)
        for domain, keywords in _DOMAIN_KEYWORDS.items()
    ]
    confidence, domain = max(scored, key=lambda result: result[0])
    return {
        "accepted": confidence >= threshold,
        "domain": domain,
        "domain_confidence": round(confidence, 4),
        **(
            {}
            if confidence >= threshold
            else {"reason": "Document does not belong to a supported legal domain."}
        ),
    }


def classify_contract_type(text: str, domain: str) -> dict:
    sample = text[:3000].lower()
    candidates = _DOMAIN_CONTRACT_TYPES.get(domain, CONTRACT_TYPE_LABELS)
    ranked = []
    for label in candidates:
        keywords = _CONTRACT_TYPE_RULES[label]
        hits = _keyword_hits(sample, keywords)
        ranked.append((hits / len(keywords), hits, label))
    confidence, hits, contract_type = max(ranked, key=lambda result: (result[0], result[1]))
    return {
        "contract_type": contract_type,
        "contract_type_confidence": round(confidence if hits else 0.0, 4),
    }
