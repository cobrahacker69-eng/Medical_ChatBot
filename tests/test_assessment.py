"""Behavioral cases, intentionally independent of the pattern definitions.

Tests establish software behavior, not medical accuracy. All text is synthetic.
"""

import unittest
from unittest.mock import patch

from chatbot_logic import analyze_symptoms
from emergency_detector import assess_urgency, detect_emergency
from prompts import SYMPTOM_PATTERNS, matching_patterns
from symptom_processing import MAX_SYMPTOM_LENGTH, RULES_VERSION, process_symptoms


PATTERN_CASES = [
    ("respiratory", "fever and cough", "clinical_review"),
    ("gastrointestinal", "vomiting and diarrhea", "clinical_review"),
    ("headache", "headache", "clinical_review"),
    ("chest", "chest pain and shortness of breath", "emergency"),
    ("diabetes", "frequent urination and excessive thirst", "clinical_review"),
    ("allergy", "rash and itching", "clinical_review"),
    ("urinary", "back pain and painful urination", "urgent"),
    ("breathing", "wheezing and breathing difficulty", "emergency"),
    ("dehydration", "dizziness and dry mouth", "clinical_review"),
    ("appendicitis", "abdominal pain in the lower right abdomen", "urgent"),
    ("stroke", "slurred speech and weakness", "emergency"),
    ("fatigue", "fatigue and pale appearance", "clinical_review"),
    ("joint", "joint pain and stiffness", "clinical_review"),
    ("mental_health", "anxiety and sadness", "clinical_review"),
    ("ear", "ear pain and hearing loss", "urgent"),
    ("pneumonia", "fever cough and breathing difficulty", "emergency"),
    ("food_allergy", "facial swelling and shortness of breath", "emergency"),
    ("kidney_stone", "flank pain and blood in urine", "urgent"),
    ("sinus", "sinus pressure and nasal congestion", "clinical_review"),
    ("conjunctivitis", "red eyes and eye discharge", "clinical_review"),
    ("heat", "heat exposure and confusion", "emergency"),
    ("seizure", "seizure and loss of consciousness", "emergency"),
    ("pregnancy", "pregnant and bleeding", "emergency"),
]

EMERGENCY_CASES = [
    "difficulty breathing", "breathing difficulty", "I cannot breathe",
    "I can't breathe", "I can’t breathe", "unable to breathe", "shortness of breath",
    "sudden facial droop and one-sided weakness", "sudden worst-ever headache",
    "loss of consciousness", "swollen tongue and throat tightness", "chest pain",
    "I intend to harm myself now", "I cannot keep myself safe", "I took an overdose",
    "fever and cough and breathing difficulty", "headache with chest pain",
    "chest  pain", "chest\npain", "CHEST\tPAIN!", "chest-pain", "chest, pain",
    "severe bleeding", "heart attack", "stroke", "seizure", "bluish lips",
]


class PatternTests(unittest.TestCase):
    def test_all_23_topics_have_independent_fixtures(self):
        self.assertEqual(len(PATTERN_CASES), 23)
        self.assertEqual({p.id for p in SYMPTOM_PATTERNS}, {c[0] for c in PATTERN_CASES})

    def test_pneumonia_not_shadowed(self):
        result = analyze_symptoms("fever and cough and breathing difficulty")
        self.assertEqual(result["selected_pattern"], "pneumonia")
        self.assertIn("respiratory", result["matched_patterns"])
        self.assertEqual(result["urgency_level"], "emergency")

    def test_appendicitis_not_overridden_by_respiratory(self):
        result = analyze_symptoms("fever cough abdominal pain lower right abdomen")
        self.assertEqual(result["selected_pattern"], "appendicitis")
        self.assertEqual(result["urgency_level"], "urgent")

    def test_all_matches_contribute_to_urgency(self):
        text = "fever cough flank pain blood in urine"
        result = analyze_symptoms(text)
        self.assertEqual(result["urgency_level"], "urgent")
        self.assertIn("kidney_stone", result["matched_patterns"])

    def test_pattern_order_does_not_change_result(self):
        text = "fever cough abdominal pain lower right abdomen"
        expected = analyze_symptoms(text)
        with patch("prompts.SYMPTOM_PATTERNS", tuple(reversed(SYMPTOM_PATTERNS))):
            self.assertEqual(analyze_symptoms(text), expected)

    def test_urgency_is_independent_of_educational_selection(self):
        parsed = process_symptoms("fever cough and chest pain")
        routine = [p for p in matching_patterns(parsed) if p.id == "respiratory"]
        self.assertEqual(assess_urgency(parsed, routine).level, "emergency")

    def test_reviewed_ear_rule_supports_fever(self):
        self.assertIn("ear", analyze_symptoms("ear pain and fever")["matched_patterns"])


def _pattern_test(pattern_id, text, urgency):
    def test(self):
        result = analyze_symptoms(text)
        self.assertIn(pattern_id, result["matched_patterns"])
        self.assertEqual(result["selected_pattern"], pattern_id)
        self.assertEqual(result["urgency_level"], urgency)
    return test


for _id, _text, _urgency in PATTERN_CASES:
    setattr(PatternTests, f"test_pattern_{_id}", _pattern_test(_id, _text, _urgency))


class SafetyTests(unittest.TestCase):
    def test_emergency_response_consistency(self):
        for text in EMERGENCY_CASES:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertEqual(result["urgency_level"], "emergency")
                self.assertTrue(detect_emergency(text))
                self.assertEqual(result["risk_level"], "Critical")
                self.assertEqual(result["educational_explanations"], [])
                self.assertEqual(result["possible_conditions"], [])
                self.assertEqual(result["follow_up_questions"], [])
                self.assertIn("now", result["recommended_next_action"])
                self.assertTrue(result["urgency_reasons"])
                self.assertNotIn("Home care", " ".join(result["care_advice"]))

    def test_self_harm_thoughts_need_human_support(self):
        for text in ["thoughts of self-harm", "anxiety sadness thoughts of self-harm", "I don't want to live"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertEqual(result["urgency_level"], "urgent")
                self.assertIn("trusted person", result["recommended_next_action"])
                self.assertIn("cannot stay safe", result["recommended_next_action"])

    def test_basic_negated_emergencies(self):
        for text in ["No chest pain and no shortness of breath", "denies chest pain", "without breathing difficulty",
                     "chest pain is absent", "no thoughts of self-harm", "not suicidal", "no fever and no cough",
                     "I do not have chest pain", "I don't have any breathing difficulty", "I am not experiencing chest pain",
                     "I do not have thoughts of self harm"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertEqual(result["urgency_level"], "undetermined")
                self.assertTrue(result["negated_symptoms"])
                self.assertFalse(detect_emergency(text))
                self.assertEqual(result["matched_patterns"], [])

    def test_negation_stops_at_contrast_and_new_statement(self):
        for text in ["no fever but chest pain", "no fever. chest pain", "no fever; chest pain",
                     "no fever and I have chest pain", "no fever, now chest pain", "not only chest pain but vomiting",
                     "no fever and sudden facial droop"]:
            with self.subTest(text=text):
                self.assertEqual(analyze_symptoms(text)["urgency_level"], "emergency")

    def test_negation_list_scope(self):
        result = analyze_symptoms("no fever, cough or chest pain")
        self.assertEqual(result["recognized_symptoms"], [])
        self.assertEqual(set(result["negated_symptoms"]), {"fever", "cough", "chest pain"})

    def test_negation_does_not_cross_event_boundary(self):
        result = analyze_symptoms("No loss of consciousness after the seizure")
        self.assertIn("loss of consciousness", result["negated_symptoms"])
        self.assertIn("seizure", result["recognized_symptoms"])
        self.assertEqual(result["urgency_level"], "emergency")

    def test_negated_severity_is_not_absent_symptom(self):
        for text in ["not severe chest pain", "no severe chest pain"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertIn("chest pain", result["uncertain_symptoms"])
                self.assertEqual(result["urgency_level"], "emergency")

    def test_question_scope_is_local(self):
        result = analyze_symptoms("No chest pain. Is cough concerning?")
        self.assertIn("chest pain", result["negated_symptoms"])
        self.assertIn("cough", result["uncertain_symptoms"])
        self.assertNotEqual(result["urgency_level"], "emergency")

    def test_distinct_severe_symptom_not_swallowed_by_negation(self):
        result = analyze_symptoms("I have no fever and a severe headache")
        self.assertIn("fever", result["negated_symptoms"])
        self.assertIn("headache", result["recognized_symptoms"])
        self.assertEqual(result["urgency_level"], "urgent")

    def test_contradictory_mentions_are_not_silently_denied(self):
        result = analyze_symptoms("No chest pain. I have chest pain now.")
        self.assertEqual(result["urgency_level"], "emergency")
        self.assertNotIn("chest pain", result["negated_symptoms"])
        self.assertTrue(result["uncertainty"])

    def test_ambiguous_emergency_is_precautionary(self):
        for text in ["maybe chest pain", "not sure if I have chest pain", "cannot rule out breathing difficulty", "what if I have a stroke",
                     "Do I have a stroke?", "No chest pain?", "What is chest pain"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertEqual(result["urgency_level"], "emergency")
                self.assertTrue(result["uncertain_symptoms"])
                self.assertTrue(result["uncertainty"])

    def test_explicit_remote_history_is_not_current(self):
        for text in ["I had chest pain two years ago", "history of stroke last year", "seizure in childhood", "stroke years ago"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertEqual(result["urgency_level"], "clinical_review")
                self.assertTrue(result["historical_symptoms"])
                self.assertFalse(result["recognized_symptoms"])
                self.assertTrue(result["uncertainty"])

    def test_recent_resolved_stroke_remains_emergency(self):
        for text in ["slurred speech yesterday but it stopped", "facial droop earlier", "one-sided weakness resolved"]:
            with self.subTest(text=text):
                self.assertEqual(analyze_symptoms(text)["urgency_level"], "emergency")

    def test_recent_resolved_chest_symptoms_need_review_today(self):
        result = analyze_symptoms("I had chest pain yesterday")
        self.assertEqual(result["urgency_level"], "urgent")
        self.assertIn("chest pain", result["historical_symptoms"])

    def test_persistent_symptoms_are_current(self):
        for text in ["I have had chest pain for 2 days", "chest pain since yesterday", "chest pain yesterday and now chest pain",
                     "I've had chest pain", "stroke last year and now facial droop"]:
            with self.subTest(text=text):
                self.assertEqual(analyze_symptoms(text)["urgency_level"], "emergency")

    def test_remote_and_current_are_separate(self):
        result = analyze_symptoms("chest pain two years ago but now I cannot breathe")
        self.assertEqual(result["urgency_level"], "emergency")
        self.assertIn("chest pain", result["historical_symptoms"])
        self.assertIn("breathing difficulty", result["recognized_symptoms"])

    def test_legacy_boolean_cannot_disable_safety(self):
        self.assertEqual(analyze_symptoms("chest pain", emergency=False)["urgency_level"], "emergency")
        self.assertEqual(analyze_symptoms("unknown", emergency=True)["urgency_level"], "emergency")

    def test_combination_red_flags(self):
        for text in ["headache fever stiff neck", "frequent urination excessive thirst and rapid breathing", "severe stomach pain",
                     "severe lower right abdominal pain"]:
            with self.subTest(text=text):
                self.assertEqual(analyze_symptoms(text)["urgency_level"], "emergency")

    def test_reduced_movements_action_is_immediate(self):
        result = analyze_symptoms("baby moving less")
        self.assertIn("midwife immediately", result["recommended_next_action"])

    def test_urgent_findings_override_routine_education(self):
        for text in ["vomiting diarrhea and blood in stool", "joint pain stiffness fever", "red eyes itchy eyes and eye pain",
                     "ear pain and sudden hearing loss", "hearing loss and ear discharge"]:
            with self.subTest(text=text):
                self.assertEqual(analyze_symptoms(text)["urgency_level"], "urgent")

    def test_sudden_hearing_loss_does_not_require_ear_pattern(self):
        self.assertEqual(analyze_symptoms("sudden loss of hearing")["urgency_level"], "urgent")


class ProcessingTests(unittest.TestCase):
    def test_supported_spelling_and_synonyms(self):
        for text in ["vomiting and diarrhoea", "throwing up and loose stools", "VOMITING, DIARRHEA!"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertEqual(result["selected_pattern"], "gastrointestinal")
                self.assertEqual(set(result["recognized_symptoms"]), {"vomiting", "diarrhea"})

    def test_multiple_symptoms_and_patterns(self):
        result = analyze_symptoms("fever cough vomiting diarrhoea headache")
        self.assertEqual(set(result["matched_patterns"]), {"respiratory", "gastrointestinal", "headache"})
        self.assertEqual(len(result["recognized_symptoms"]), 5)

    def test_word_boundaries(self):
        for text in ["headachelessness", "strokeplay", "rashness", "coughless", "feverishness"]:
            with self.subTest(text=text):
                self.assertEqual(analyze_symptoms(text)["recognized_symptoms"], [])

    def test_unknown_input_is_not_reassuring(self):
        result = analyze_symptoms("an unusual sensation I cannot describe")
        self.assertEqual(result["urgency_level"], "undetermined")
        self.assertTrue(result["uncertainty"])
        self.assertTrue(result["follow_up_questions"])
        self.assertTrue(result["safety_warnings"])
        self.assertEqual(result["possible_conditions"], [])

    def test_unknown_but_reported_severe_symptoms_need_urgent_review(self):
        result = analyze_symptoms("severe buzzing sensation")
        self.assertEqual(result["recognized_symptoms"], [])
        self.assertEqual(result["urgency_level"], "urgent")
        self.assertTrue(result["uncertainty"])

    def test_duration_and_severity(self):
        result = analyze_symptoms("moderate vomiting and diarrhoea for 2 days")
        self.assertIn("for 2 days", result["reported_duration"])
        self.assertIn("moderate", result["reported_severity"])
        self.assertEqual(analyze_symptoms("severe headache for 3 hours")["urgency_level"], "urgent")

    def test_numeric_severity(self):
        for text in ["headache 9/10 since morning", "headache 9 / 10 since morning"]:
            with self.subTest(text=text):
                result = analyze_symptoms(text)
                self.assertIn("9/10", result["reported_severity"])
                self.assertEqual(result["urgency_level"], "urgent")

    def test_decimal_duration_and_clock_time(self):
        result = analyze_symptoms("headache for 1.5 hours since 8:30am")
        self.assertEqual(result["reported_duration"], ["for 1.5 hours", "since 8:30am"])

    def test_decimal_severity_is_not_misread_as_suffix(self):
        result = analyze_symptoms("headache 9.5/10")
        self.assertEqual(result["reported_severity"], ["9.5/10"])
        self.assertEqual(result["urgency_level"], "urgent")
        self.assertEqual(analyze_symptoms("headache 19.5/10")["reported_severity"], [])

    def test_negated_severity_does_not_escalate(self):
        result = analyze_symptoms("headache but not severe")
        self.assertEqual(result["reported_severity"], [])
        self.assertEqual(result["urgency_level"], "clinical_review")

    def test_empty_direct_analysis_is_undetermined(self):
        self.assertEqual(analyze_symptoms("")["urgency_level"], "undetermined")

    def test_direct_input_limits_and_types(self):
        for value in [None, 12, [], "x" * (MAX_SYMPTOM_LENGTH + 1)]:
            with self.subTest(value_type=type(value).__name__):
                with self.assertRaises(ValueError):
                    analyze_symptoms(value)

    def test_result_contract_and_version(self):
        result = analyze_symptoms("headache")
        for key in ["recognized_symptoms", "negated_symptoms", "historical_symptoms", "uncertain_symptoms",
                    "urgency_level", "urgency_reasons", "uncertainty", "limitations", "recommended_next_action",
                    "educational_explanations", "follow_up_questions", "safety_warnings", "rules_version",
                    "title", "risk_level", "urgency", "summary", "possible_conditions", "care_advice", "red_flags"]:
            self.assertIn(key, result)
        self.assertEqual(result["rules_version"], RULES_VERSION)
        self.assertTrue(result["limitations"])

    def test_returned_lists_do_not_mutate_rules(self):
        result = analyze_symptoms("headache")
        result["limitations"].clear()
        result["follow_up_questions"].clear()
        next_result = analyze_symptoms("headache")
        self.assertTrue(next_result["limitations"])
        self.assertTrue(next_result["follow_up_questions"])


if __name__ == "__main__":
    unittest.main()
