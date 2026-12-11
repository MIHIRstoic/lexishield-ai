import pytest

from app.risk.categories import (
    BY_KEY,
    CANDIDATE_LABELS,
    CATEGORIES,
    OTHER,
    RISK_TIERS,
    label_to_category,
    risk_level_for,
)
from app.risk.engine import score_clause, score_document


def test_categories_keep_frozen_keywords_and_candidate_labels():
    assert len(CATEGORIES) == 14
    assert len(CANDIDATE_LABELS) == 14
    assert len(BY_KEY) == 15
    assert "arbitration" in BY_KEY["governing_law_jurisdiction"].keywords
    assert BY_KEY["governing_law_jurisdiction"].keywords.count("arbitration") == 2
    assert "licen" in BY_KEY["intellectual_property"].keywords
    assert "in entire" in BY_KEY["entire_agreement"].keywords
    assert label_to_category("unknown label") == OTHER


@pytest.mark.parametrize(
    ("label", "confidence", "expected_score", "expected_level"),
    [
        ("limitation_of_liability", 0.87, 87.0, "critical"),
        ("termination", 0.87, 43.5, "medium"),
        ("severability", 0.52, 13.0, "low"),
        ("payment_terms", 0.713333, 53.5, "high"),
    ],
)
def test_clause_scores_and_thresholds(label, confidence, expected_score, expected_level):
    score = score_clause("Sample clause language.", label, confidence)

    assert score.score == expected_score
    assert score.risk_level == expected_level
    assert len(score.alternatives) == 4
    assert score.confidence == confidence


def test_clause_evidence_is_plain_substring_and_confidence_is_only_clamped_for_output():
    score = score_clause("The licensor grants a license.", "intellectual_property", 1.2)

    assert score.signals == ("licen", "license")
    assert score.confidence == 1.0
    assert score.score == 90.0
    assert score.explanation.endswith("Evidence: licen + license.")


def test_document_weighted_score_tiers_and_empty_document():
    labels = (
        ["limitation_of_liability"] * 2
        + ["payment_terms"] * 3
        + ["termination"] * 5
        + ["severability"] * 4
    )
    confidences = (
        [0.76] * 2
        + [0.72] * 3
        + [0.778] * 5
        + [0.52] * 4
    )
    clauses = [
        score_clause("clause text", label, confidence)
        for label, confidence in zip(labels, confidences)
    ]
    document = score_document(clauses)

    assert document.overall_score == 53.5
    assert document.risk_level == "high"
    assert document.tier_counts == {"critical": 2, "high": 3, "medium": 5, "low": 4}
    empty = score_document([])
    assert empty.overall_score == 0.0
    assert empty.risk_level == "low"
    assert empty.tier_counts == {"critical": 0, "high": 0, "medium": 0, "low": 0}


def test_risk_level_boundaries():
    assert [risk_level_for(score) for score in (0, 25.9, 26, 50.9, 51, 75.9, 76)] == [
        "low",
        "low",
        "medium",
        "medium",
        "high",
        "high",
        "critical",
    ]
