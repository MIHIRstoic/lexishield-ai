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


def score_clause(text: str, label: str | RiskCategory, confidence: float) -> ClauseScore:
    category = label_to_category(label)
    lowered = text.lower()
    signals = tuple(keyword for keyword in category.keywords if keyword in lowered)
    score = round(category.weight * confidence * 100, 1)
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
        risk_level=risk_level_for(score),
        explanation=explanation,
        signals=signals,
        alternatives=_rank_alternatives(text, category),
    )


def score_document(clauses: Sequence[ClauseScore]) -> DocumentScore:
    tier_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    if not clauses:
        return DocumentScore(overall_score=0.0, risk_level="low", tier_counts=tier_counts)

    weighted_total = 0.0
    total_weight = 0.0
    has_critical = False
    for clause in clauses:
        weight = clause.category.weight
        weighted_total += clause.score * weight
        total_weight += weight
        tier_counts[clause.risk_level] += 1
        has_critical = has_critical or clause.risk_level == "critical"

    overall_score = round(weighted_total / total_weight + (4.0 if has_critical else 0.0), 1)
    return DocumentScore(
        overall_score=overall_score,
        risk_level=risk_level_for(overall_score),
        tier_counts=tier_counts,
    )
