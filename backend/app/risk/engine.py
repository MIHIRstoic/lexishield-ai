from dataclasses import dataclass
from typing import Sequence

from app.risk.categories import (
    CATEGORIES,
    RiskCategory,
    label_to_category,
    risk_level_for,
)


@dataclass(frozen=True)
class ClauseScore:
    category: RiskCategory
    confidence: float
    score: float
    risk_level: str
    explanation: str
    signals: tuple[str, ...]
    alternatives: tuple[RiskCategory, ...]


@dataclass(frozen=True)
class DocumentScore:
    overall_score: float
    risk_level: str
    tier_counts: dict[str, int]


def _rank_alternatives(text: str, selected: RiskCategory) -> tuple[RiskCategory, ...]:
    lowered = text.lower()
    remaining = [category for category in CATEGORIES if category != selected]
    ranked = sorted(
        remaining,
        key=lambda category: (
            -sum(keyword in lowered for keyword in category.keywords),
            CATEGORIES.index(category),
        ),
    )
    return tuple(ranked[: min(4, len(ranked))])


def clause_score(triggered) -> float:
    score = 1.0
    for rule in triggered:
        weight = rule.weight if hasattr(rule, "weight") else float(rule.get("weight", 0.0))
        score *= (1.0 - max(0.0, min(1.0, weight)))
    return round(1.0 - score, 2)


def level(score: float) -> str:
    if score >= 0.60:
        return "high"
    if score >= 0.30:
        return "medium"
    return "low"


def score_clause(text: str, label: str | RiskCategory, confidence: float) -> ClauseScore:
    category = label_to_category(label)
    lowered = text.lower()
    signals = tuple(keyword for keyword in category.keywords if keyword in lowered)
    score = round(max(0.0, min(1.0, confidence)) * category.weight, 2)
    explanation = (
        f"{category.explanation} Confidence {confidence:.0%}. Severity {category.level}. "
        + (
            f"Evidence: {' + '.join(signals)}."
            if signals
            else "No keyword evidence; relying on classifier score."
        )
    )
    return ClauseScore(
        category=category,
        confidence=min(1.0, max(0.0, confidence)),
        score=score,
        risk_level=level(score),
        explanation=explanation,
        signals=signals,
        alternatives=_rank_alternatives(text, category),
    )


def score_document(clauses: Sequence[ClauseScore]) -> DocumentScore:
    tier_counts = {"low": 0, "medium": 0, "high": 0}
    if not clauses:
        return DocumentScore(overall_score=0.0, risk_level="low", tier_counts=tier_counts)

    weighted_total = 0.0
    total_weight = 0.0
    importance = {"liability": 2.0, "indemnity": 2.0, "termination": 2.0}
    for clause in clauses:
        weight = importance.get(clause.category.key, 1.0)
        weighted_total += clause.score * weight
        total_weight += weight
        tier_counts[clause.risk_level] += 1

    overall_score = round(weighted_total / total_weight, 2)
    return DocumentScore(
        overall_score=overall_score,
        risk_level=risk_level_for(overall_score),
        tier_counts=tier_counts,
    )
