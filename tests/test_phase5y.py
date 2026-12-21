"""Offline integration checks. No provider credentials or hosted sessions."""
from unittest import TestCase
from unittest.mock import patch

from app import app
from docs.phase5y.provider import exercise
from groq_ai import Groq
from tests.test_free import CFG


class ReliabilityTests(TestCase):
    def test_opt_out_emergency_and_fallback(self):
        for mode in ("unavailable", "quota", "invalid"):
            with self.subTest(mode=mode), patch.dict(app.extensions), patch("socket.socket.connect", side_effect=AssertionError):
                result = exercise(mode, Groq(CFG))
                opted, emergency, initial, followup = result["rows"]
                self.assertEqual([opted["calls"], emergency["calls"]], [0, 0])
                self.assertEqual(emergency["level"], "emergency")
                self.assertEqual([initial["mode"], followup["mode"]], ["local", "local"])
                self.assertEqual(initial["sources"], followup["sources"])
                self.assertEqual(initial["calls"], 1)
                self.assertEqual(followup["calls"], 0 if mode == "quota" else 1)
                if mode == "invalid":
                    self.assertEqual(result["stats"]["invalid_model_json"], 2)
