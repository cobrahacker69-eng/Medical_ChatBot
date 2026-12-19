"""Structured, versioned assessment with backwards-compatible template fields."""

from dataclasses import asdict, dataclass

from emergency_detector import URGENCY_RANK, assess_urgency
from prompts import DISCLAIMER, FALLBACK_QUESTIONS, GENERAL_WARNING, matching_patterns
from symptom_processing import RULES_VERSION, process_symptoms

NEXT_ACTION = {
    "emergency": "Contact local emergency services now. In India, call 112. Elsewhere use your local emergency number. Do not wait for this chat.",
    "urgent": "Contact a healthcare professional or urgent care service today for assessment. If symptoms are severe or rapidly worsening, seek emergency help now.",
    "clinical_review": "Arrange a clinical review to clarify these symptoms. This prototype cannot decide that home care alone is appropriate.",
    "undetermined": "Clarify the symptoms and contact a healthcare professional if concerned. Do not wait for this tool if symptoms are severe, new or worsening.",
}
URGENCY_LABEL = {
    "emergency": "Immediate emergency assessment",
    "urgent": "Urgent assessment today",
    "clinical_review": "Clinical review needed",
    "undetermined": "Urgency undetermined",
}
LIMITATIONS = [
    DISCLAIMER,
    "Only supported English phrases and basic context rules are recognized. Other symptoms may have been missed.",
    "Age, medical history, pregnancy, examination findings and vital signs are not comprehensively evaluated.",
    "Duration and severity are extracted descriptions, not verified measurements or a validated triage score.",
]


@dataclass
class AssessmentResult:
    recognized_symptoms: list[str]
    negated_symptoms: list[str]
    historical_symptoms: list[str]
    uncertain_symptoms: list[str]
    mentions: list[dict]
    reported_duration: list[str]
    reported_severity: list[str]
    urgency_level: str
    urgency_reasons: list[str]
    uncertainty: list[str]
    limitations: list[str]
    recommended_next_action: str
    educational_explanations: list[str]
    follow_up_questions: list[str]
    safety_warnings: list[str]
    rules_version: str
    matched_patterns: list[str]
    selected_pattern: str | None


def analyze_symptoms(symptoms, emergency=False):
    """Always run safety checks; legacy emergency=False never disables them."""
    processed = process_symptoms(symptoms)
    patterns = matching_patterns(processed)
    urgency = assess_urgency(processed, patterns)
    level = urgency.level
    reasons = list(urgency.reasons)
    if emergency and level != "emergency":
        level = "emergency"
        reasons = ["An emergency escalation was supplied by the calling application."]
    # Selection only affects education, never the urgency already established.
    ordered = sorted(patterns, key=lambda p: (-URGENCY_RANK[p.minimum_urgency], -len(p.requires), p.id))
    selected = ordered[0] if ordered else None
    explanations = [p.explanation for p in ordered[:3]]
    questions = list(dict.fromkeys([q for p in ordered for q in p.questions] + FALLBACK_QUESTIONS))
    warnings = list(dict.fromkeys([GENERAL_WARNING] + [w for p in ordered for w in p.warnings]))
    action = NEXT_ACTION[level]
    if level=="urgent" and {"young infant","fever"} <= processed.active:
        action = "Contact an urgent medical service now for assessment of the infant."
    if "self harm thoughts" in processed.active and level != "emergency":
        action = ("You deserve support. Reach out to a trusted person and a mental health professional or crisis service now for support today. "
                  "If you may act on these thoughts, have already harmed yourself, or cannot stay safe, contact local emergency services now.")
    if "reduced fetal movement" in processed.active and level != "emergency":
        action = "Contact your maternity unit or midwife immediately; do not wait until tomorrow. " + action
    if level == "emergency":
        explanations = []
        questions = []
        warnings = ["Do not delay emergency help to answer questions or use this prototype.",
                    "Do not drive yourself if you are faint, breathless or have chest or stroke-like symptoms.",
                    "If possible, ask someone nearby to help and follow emergency service instructions."]
        if processed.uncertainties:
            warnings.append("Some context is unclear. If these symptoms are happening now or recently happened, act now; clarify timing with a clinician, not by waiting for this tool.")
    uncertainty = list(processed.uncertainties)
    if not patterns:
        uncertainty.append("No complete educational pattern matched. Recognized warning signs are still assessed separately.")
    if processed.concepts("uncertain", "historical") and level != "emergency":
        questions.insert(0, "Which symptoms are happening now, and exactly when did the past symptoms stop?")
    result = AssessmentResult(
        recognized_symptoms=sorted(processed.active),
        negated_symptoms=sorted(processed.concepts("negated") - processed.active),
        historical_symptoms=sorted(processed.concepts("historical")),
        uncertain_symptoms=sorted(processed.concepts("uncertain")),
        mentions=processed.as_dict()["mentions"],
        reported_duration=processed.durations,
        reported_severity=processed.severities,
        urgency_level=level,
        urgency_reasons=reasons,
        uncertainty=uncertainty,
        limitations=list(LIMITATIONS),
        recommended_next_action=action,
        educational_explanations=explanations,
        follow_up_questions=questions,
        safety_warnings=warnings,
        rules_version=RULES_VERSION,
        matched_patterns=[p.id for p in ordered],
        selected_pattern=selected.id if selected else None,
    )
    data = asdict(result)
    # Existing route/template consumers still receive these legacy keys.
    data.update({
        "title": "Emergency support recommended" if level == "emergency" else (selected.title if selected else "More information is needed"),
        "risk_level": {"emergency": "Critical", "urgent": "High", "clinical_review": "Needs review", "undetermined": "Undetermined"}[level],
        "urgency": URGENCY_LABEL[level],
        "summary": reasons[0],
        "possible_conditions": [],  # No unsupported diagnosis list or probabilities.
        "care_advice": [action],
        "red_flags": warnings,
        "matched_pattern": "Safety escalation takes precedence" if level == "emergency" else (selected.title if selected else "No complete pattern matched"),
        "disclaimer": DISCLAIMER,
        "input_summary": symptoms,
    })
    return data
