import logging
import os

from app.risk.categories import label_to_category
from app.risk.rules import RULE_TEMPLATES


logger = logging.getLogger(__name__)


def explain_risk(text: str, category: str, confidence: float = 1.0) -> str:
    selected = label_to_category(category)
    template_key = category if category in RULE_TEMPLATES else selected.key
    if category == "limitation_of_liability":
        template_key = "limitation_of_liability"
    template = RULE_TEMPLATES.get(template_key)
    if template is None:
        return selected.explanation

    risk_type, reason, recommendation = template
    fallback = (
        f"{risk_type}: {reason} Recommendation: {recommendation} "
        f"Confidence {min(1.0, max(0.0, confidence)):.0%}."
    )
    provider = os.getenv("LLM_PROVIDER")
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("LLM_MODEL")
    if provider != "openai" or not api_key or not model:
        return fallback

    try:
        from openai import OpenAI

        response = OpenAI(api_key=api_key).responses.create(
            model=model,
            input=(
                "Explain this contract risk in plain English using no more than two sentences. "
                "Do not give legal advice. "
                f"Risk: {risk_type}. Reason: {reason}. Recommendation: {recommendation}. "
                f"Clause evidence: {text[:240]}"
            ),
        )
        return response.output_text.strip() or fallback
    except Exception as error:
        logger.warning("Risk explanation generation failed; using template: %s", error)
        return fallback
