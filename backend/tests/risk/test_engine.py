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
from app.risk.engine import clause_score, level, score_clause, score_document


def test_categories_keep_frozen_keywords_and_candidate_labels():
    assert len(CATEGORIES) == 10
    assert len(CANDIDATE_LABELS) == 9
    assert len(BY_KEY) == 10
    assert "arbitration" in BY_KEY["dispute_resolution"].keywords
    assert "work product" in BY_KEY["intellectual_property"].keywords
    assert "at its discretion" in BY_KEY["other"].keywords
    assert label_to_category("unknown label") == OTHER


@pytest.mark.parametrize(
    ("weights", "expected_score", "expected_level"),
    [
        ([0.60, 0.35], 0.74, "high"),
        ([0.40], 0.40, "medium"),
        ([0.25], 0.25, "low"),
        ([], 0.0, "low"),
    ],
)
def test_clause_scores_and_thresholds(weights, expected_score, expected_level):
    triggered = [{"weight": weight} for weight in weights]
    score = clause_score(triggered)

    assert score == expected_score
    assert level(score) == expected_level


def test_clause_evidence_is_plain_substring_and_confidence_is_only_clamped_for_output():
    score = score_clause("The licensor grants a license.", "intellectual_property", 1.2)

    assert score.signals == ("licen", "license")
    assert score.confidence == 1.0
    assert score.score == 0.75
    assert score.explanation.endswith("Evidence: licen + license.")


def test_document_weighted_score_tiers_and_empty_document():
    labels = (
        ["liability"] * 2
        + ["payment"] * 3
        + ["termination"] * 5
        + ["confidentiality"] * 4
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

    assert document.overall_score == round(document.overall_score, 2)
    assert set(document.tier_counts) == {"low", "medium", "high"}
    assert sum(document.tier_counts.values()) == 14
    assert document.risk_level in {"low", "medium", "high"}
    empty = score_document([])
    assert empty.overall_score == 0.0
    assert empty.risk_level == "low"
    assert empty.tier_counts == {"low": 0, "medium": 0, "high": 0}


def test_risk_level_boundaries():
    assert [risk_level_for(score) for score in (0.0, 0.29, 0.30, 0.59, 0.60, 1.0)] == [
        "low",
        "low",
        "medium",
        "medium",
        "high",
        "high",
    ]
