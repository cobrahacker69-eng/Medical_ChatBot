import unittest
from unittest.mock import Mock
from flask import Flask
from chat import respond
from conversation import Conversation


class SafetyTests(unittest.TestCase):
    def test_priority(self):
        app = Flask(__name__)
        service = Mock()
        app.extensions.update(ai=service, references=service, knowledge=service)
        with app.app_context():
            for phrase in ("My chest hurts.", "My chest feels tight.", "I am struggling for air.",
                           "My lips are blue.", "I have chset pain", "I cant breethe",
                           "my stomach hurts suddenly and severely", "Her lips are blue",
                           "My brother is struggling for air", "Maybe my chest feels tight"):
                with self.subTest(phrase=phrase):
                    state = Conversation()
                    for message in (phrase, "better now"):
                        reply = respond(state, message)
                        self.assertEqual(reply["level"], "emergency")
                        self.assertIn("emergency services", reply["action"])
                        self.assertFalse(reply["question"] or reply["sources"])
        self.assertEqual(service.mock_calls, [])

    def test_controls(self):
        from chatbot_logic import analyze_symptoms
        for phrase in ("I am not struggling for air", "no chset pain", "my lips are not blue",
                       "my chest does not hurt", "my lips were blue last year",
                       "last year I had chset pain", "I was struggling for air years ago"):
            with self.subTest(phrase=phrase):
                self.assertNotEqual(analyze_symptoms(phrase)["urgency_level"], "emergency")
        self.assertIn("blue lips", analyze_symptoms("my lips were blue last year")["historical_symptoms"])
        self.assertIn("breathing difficulty", analyze_symptoms("I am not struggling for air")["negated_symptoms"])
