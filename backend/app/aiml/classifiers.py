import math
import re
from typing import Protocol

from app.risk.categories import CANDIDATE_LABELS, CATEGORIES, OTHER, RiskCategory


KEYWORD_CLASSIFIER_NAME = "keyword-fallback"
ZERO_SHOT_CLASSIFIER_NAME = "zero-shot (facebook/bart-large-mnli)"


class ClauseClassifier(Protocol):
    classifier_used: str

    def classify(self, text: str) -> dict:
        ...


class KeywordClassifier:
    classifier_used = KEYWORD_CLASSIFIER_NAME

    @staticmethod
    def _score(category: RiskCategory, lowered: str) -> float:
        if not category.keywords:
            return 0.0
        matched = [
            keyword
            for keyword in category.keywords
            if re.search(r"\b" + re.escape(keyword), lowered)
        ]
        return min(1.0, len(matched) / math.sqrt(len(category.keywords)))

    def classify(self, text: str) -> dict:
        lowered = text.lower()
        ranked = sorted(
            ((self._score(category, lowered), category) for category in CATEGORIES),
            key=lambda result: (-result[0], CATEGORIES.index(result[1])),
        )
        confidence, category = ranked[0]
        if confidence == 0:
            category = OTHER
        alternatives = [
            {"label": item.label, "score": round(score, 4)}
            for score, item in ranked
            if item != category
        ][:3]
        return {
            "label": category.label,
            "score": round(confidence, 4),
            "alternatives": alternatives,
        }


class ZeroShotClassifier:
    classifier_used = ZERO_SHOT_CLASSIFIER_NAME

    def __init__(self):
        from transformers import pipeline

        self._classifier = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
        )

    def classify(self, text: str) -> dict:
        result = self._classifier(
            text[:3000],
            candidate_labels=list(CANDIDATE_LABELS),
            hypothesis_template="This contract clause is about {label}.",
            multi_label=False,
        )
        ranked = list(zip(result["labels"], result["scores"]))
        label, confidence = ranked[0]
        return {
            "label": label,
            "score": round(float(confidence), 4),
            "alternatives": [
                {"label": candidate, "score": round(float(score), 4)}
                for candidate, score in ranked[1:4]
            ],
        }


_keyword_classifier = KeywordClassifier()
_zero_shot_classifier: ZeroShotClassifier | None = None
_zero_shot_unavailable = False


def get_classifier(mode: str = "keyword") -> ClauseClassifier:
    global _zero_shot_classifier, _zero_shot_unavailable
    if mode.casefold() != "zero-shot" or _zero_shot_unavailable:
        return _keyword_classifier
    if _zero_shot_classifier is None:
        try:
            _zero_shot_classifier = ZeroShotClassifier()
        except Exception:
            _zero_shot_unavailable = True
            return _keyword_classifier
    return _zero_shot_classifier
