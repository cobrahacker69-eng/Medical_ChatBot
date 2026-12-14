"""Mandatory, conservative prototype safety policy. Not clinically validated.

Source mappings and deliberate over-escalation are in docs/medical-safety.md.
Never infer absence of danger from a negative result from detect_emergency().
"""

from dataclasses import dataclass
import re

from prompts import matching_patterns
from symptom_processing import ProcessedSymptoms, process_symptoms

URGENCY_RANK = {"undetermined": 0, "clinical_review": 1, "urgent": 2, "emergency": 3}
EMERGENCY_SIGNALS = {
    "breathing difficulty": "Reported breathing difficulty needs immediate assessment; severity cannot be established here.",
    "chest pain": "Reported chest pain or pressure needs immediate assessment under this precautionary policy.",
    "loss of consciousness": "Loss of consciousness or unresponsiveness needs emergency assessment.",
    "severe bleeding": "Severe or uncontrolled bleeding needs emergency assessment.",
    "heart attack": "A possible heart attack needs emergency assessment.",
    "stroke": "A possible stroke needs emergency assessment.",
    "seizure": "A possible current seizure needs emergency assessment under this precautionary policy.",
    "blue lips": "Blue or grey lips can be a serious warning sign.",
    "facial droop": "Facial drooping can be a stroke warning sign.",
    "one sided weakness": "One-sided weakness can be a stroke warning sign.",
    "speech difficulty": "Speech changes can be a stroke warning sign.",
    "sudden severe headache": "A sudden or worst-ever severe headache needs emergency assessment.",
    "tongue swelling": "Tongue swelling can affect the airway and needs emergency assessment.",
    "throat tightness": "Throat tightness or swelling can affect the airway and needs emergency assessment.",
    "facial swelling": "Lip or facial swelling needs immediate assessment under this precautionary policy.",
    "immediate self harm danger": "Possible immediate self-harm danger needs emergency support now.",
    "severe abdominal pain": "Severe abdominal pain needs emergency assessment.",
    "sudden confusion": "Sudden confusion needs emergency assessment.",
    "vision loss": "Reported loss of vision needs immediate assessment.",
    "low oxygen": "Reported low oxygen needs immediate assessment; measurements cannot be verified here.",
}
STROKE_SIGNALS = {"stroke", "facial droop", "one sided weakness", "speech difficulty"}
URGENT_SIGNALS = {
    "self harm thoughts": "Thoughts of self-harm need prompt human support and a safety assessment today.",
    "blood in urine": "Blood in urine needs urgent clinical assessment.",
    "blood in stool": "Blood in stool needs urgent clinical assessment.",
    "unable to keep fluids": "Inability to keep fluids down needs urgent clinical assessment.",
    "reduced urination": "Reduced urination needs assessment for dehydration or other causes.",
    "severe pain": "Severe pain needs urgent clinical assessment.",
    "reduced fetal movement": "Reduced fetal movement needs immediate contact with maternity care today.",
    "confusion": "Reported confusion needs urgent assessment; if sudden, seek emergency help now.",
    "fainting": "A fainting episode needs urgent assessment; if not fully recovered, seek emergency help now.",
    "eye pain": "Eye pain needs urgent clinical assessment, particularly with redness or vision changes.",
    "sudden hearing loss": "Sudden hearing loss needs urgent clinical assessment today.",
}


@dataclass(frozen=True)
class UrgencyAssessment:
    level: str
    reasons: tuple[str, ...]


def assess_urgency(processed: ProcessedSymptoms, patterns=None):
    """Take the highest applicable safety level across mentions AND all patterns."""
    findings = []
    active = processed.active
    for concept, reason in EMERGENCY_SIGNALS.items():
        if concept in active:
            findings.append(("emergency", reason))
    for concept, reason in URGENT_SIGNALS.items():
        if concept in active:
            findings.append(("urgent", reason))
    # Recently resolved stroke-like symptoms still require emergency assessment.
    # Unclear timing is treated conservatively; explicit remote history is not current.
    for mention in processed.mentions:
        if mention.status != "historical":
            continue
        if mention.symptom in STROKE_SIGNALS and not mention.remote_history:
            findings.append(("emergency", "Recent or unclearly timed stroke-like symptoms need emergency assessment even if they stopped."))
        elif mention.symptom in EMERGENCY_SIGNALS or mention.symptom in URGENT_SIGNALS:
            level = "clinical_review" if mention.remote_history else "urgent"
            findings.append((level, "Past warning symptoms need confirmation of timing, resolution and any previous medical assessment."))
    if {"headache", "fever", "neck stiffness"} <= active:
        findings.append(("emergency", "Headache with fever and neck stiffness needs emergency assessment."))
    if "headache" in active and {"severe", "worst ever"} & set(processed.severities):
        findings.append(("urgent", "A reported severe headache needs urgent clinical assessment."))
    if {"joint pain", "joint stiffness", "fever"} <= active:
        findings.append(("urgent", "Joint symptoms with fever need urgent assessment."))
    if "hearing loss" in active and active & {"ear pain", "ear discharge"}:
        findings.append(("urgent", "Hearing loss with ear pain or discharge needs urgent assessment."))
    if {"excessive thirst", "frequent urination"} <= active and active & {"confusion", "rapid breathing"}:
        findings.append(("emergency", "Thirst and urination changes with confusion or rapid breathing need emergency assessment."))
    severe = any(s in {"severe", "unbearable", "worst ever"} for s in processed.severities)
    for descriptor in processed.severities:
        score = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:/|out of)\s*10", descriptor)
        severe = severe or bool(score and 9 <= float(score.group(1)) <= 10)
    if severe:
        findings.append(("urgent", "Reported severe symptoms need urgent assessment; the severity descriptor is not a clinical measurement."))
        if "abdominal pain" in active:
            findings.append(("emergency", "Abdominal pain with reported severe symptoms needs immediate assessment."))
        if "headache" in active and any(re.search(r"\bsudden(?:ly)?\b", m.context) for m in processed.mentions):
            findings.append(("emergency", "A potentially sudden severe headache needs immediate assessment."))
    for pattern in matching_patterns(processed) if patterns is None else patterns:
        findings.append((pattern.minimum_urgency, pattern.reason))
    if not findings:
        return UrgencyAssessment("undetermined", ("The available description does not establish an urgency level. Absence of a matched warning does not mean it is safe.",))
    level = max((item[0] for item in findings), key=URGENCY_RANK.get)
    # Lower urgency explanations must not dilute an emergency instruction.
    reasons = tuple(dict.fromkeys(reason for candidate, reason in findings if candidate == level))
    return UrgencyAssessment(level, reasons)


def detect_emergency(symptoms):
    """Compatibility boolean; callers needing context should use assess_urgency."""
    return assess_urgency(process_symptoms(symptoms)).level == "emergency"


def chat_warning(turns, assessment):
    """Precautionary cross-turn combinations. Do not infer a diagnosis or timing."""
    active = set(assessment["recognized_symptoms"])
    if "headache" in active and any(re.search(r"\bsudden(?:ly)?\b", t, re.I) for t in turns):
        if any(s in {"severe", "unbearable", "worst ever"} or
               re.fullmatch(r"(?:9(?:\.\d+)?|10)\s*(?:/|out of)\s*10", s)
               for s in assessment["reported_severity"]):
            return "Sudden onset and severe headache were mentioned across the chat. Get emergency help now."
    if any(re.search(r"\bdengue\b", t, re.I) for t in turns):
        if active & {"abdominal pain", "bleeding", "blood in stool", "vomiting"}:
            return "Dengue and a possible warning sign were mentioned. Get emergency assessment now."
    return ""
