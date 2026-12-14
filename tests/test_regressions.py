"""Common-interface regressions also runnable against the pre-Phase-1 commit.

These assert observed user-visible behavior, not the new internal data schema.
"""
import unittest

from app import app
from tests import form_client
from chatbot_logic import analyze_symptoms
from emergency_detector import detect_emergency


class AuditRegressions(unittest.TestCase):
    def test_breathing_word_order(self):
        self.assertTrue(detect_emergency("breathing difficulty"))

    def test_inability_to_breathe(self):
        self.assertTrue(detect_emergency("I cannot breathe"))

    def test_neurological_warning(self):
        self.assertTrue(detect_emergency("sudden facial droop and one-sided weakness"))

    def test_sudden_headache(self):
        self.assertEqual(analyze_symptoms("sudden worst-ever headache")["risk_level"], "Critical")

    def test_unconsciousness_wording(self):
        self.assertTrue(detect_emergency("loss of consciousness"))

    def test_airway_swelling(self):
        self.assertTrue(detect_emergency("swollen tongue and throat tightness"))

    def test_immediate_self_harm(self):
        self.assertTrue(detect_emergency("I intend to harm myself now"))

    def test_negation_not_emergency(self):
        self.assertFalse(detect_emergency("No chest pain and no shortness of breath"))

    def test_history_not_current_emergency(self):
        self.assertFalse(detect_emergency("I had chest pain two years ago"))

    def test_whitespace(self):
        self.assertTrue(detect_emergency("chest\n  pain"))

    def test_breathing_not_downgraded_by_respiratory_pattern(self):
        self.assertEqual(analyze_symptoms("fever cough breathing difficulty")["risk_level"], "Critical")

    def test_spelling_variant(self):
        self.assertNotEqual(analyze_symptoms("vomiting and diarrhoea")["risk_level"], "Undetermined")

    def test_priority_conflict(self):
        self.assertEqual(analyze_symptoms("fever cough abdominal pain lower right abdomen")["risk_level"], "High")

    def test_emergency_does_not_keep_routine_explanations(self):
        result = analyze_symptoms("headache with chest pain", emergency=True)
        self.assertEqual(result["possible_conditions"], [])
        self.assertEqual(result["follow_up_questions"], [])

    def test_empty_post_has_error_status(self):
        self.assertEqual(form_client(app).post("/analyze", data={"symptoms": ""}).status_code, 400)

    def test_empty_post_keeps_dashboard_samples(self):
        html = form_client(app).post("/analyze", data={"symptoms": ""}).get_data(as_text=True)
        self.assertEqual(html.count("data-text="), 6)

    def test_large_input_rejected(self):
        self.assertEqual(form_client(app).post("/analyze", data={"symptoms": "x" * 600000}).status_code, 413)


if __name__ == "__main__":
    unittest.main()
