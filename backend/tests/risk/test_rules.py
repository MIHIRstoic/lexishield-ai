from app.risk.explanations import explain_risk
from app.risk.rules import detect_risks


def test_rules_apply_confidence_and_severity_gates():
    assert detect_risks("liability cap", "limitation_of_liability", 0.24) == []
    assert detect_risks("termination", "termination", 0.99) == []
    risks = detect_risks("Liability is capped at fees paid.", "limitation_of_liability", 0.25)

    assert len(risks) == 1
    assert risks[0].risk_type == "Low liability cap"
    assert risks[0].risk_level == "high"
    assert risks[0].evidence == "Liability is capped at fees paid."
    assert "3× fees" in risks[0].recommendation


def test_rules_preserve_bounded_verbatim_evidence_and_cover_high_categories():
    source = "A" * 250
    risks = detect_risks(source, "payment_terms", 0.8)

    assert risks[0].risk_level == "medium"
    assert risks[0].evidence == source[:240]
    assert len(risks[0].evidence) == 240
    assert detect_risks("not applicable", "force_majeure", 0.9) == []


def test_explanation_uses_rule_template_without_configured_llm(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)

    explanation = explain_risk("Liability is capped.", "limitation_of_liability", 0.8)

    assert explanation.startswith("Low liability cap:")
    assert "Recommendation:" in explanation
    assert "Confidence 80%." in explanation
