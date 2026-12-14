import json
from unittest import TestCase
from unittest.mock import patch

from app import app
from chat import respond, Conversation
from conversation import advance
from free_services import RegionalCare, Medicines
from groq_ai import free_ai
from providers import Quota, Unavailable

CFG = dict(AI="groq", GROQ_KEY="fixture", FREE_CONFIRMED=True, AI_TOKENS=100000,
           AI_CALLS=10, GROQ_MODEL="openai/gpt-oss-20b")


def completion(text):
    content = json.dumps(dict(answer=[text], question="focus", followup="What symptoms?"))
    return dict(choices=[dict(finish_reason="stop", message=dict(content=content))])


class FreeTests(TestCase):
    def setUp(self):
        self.enterContext(app.app_context())
        self.enterContext(patch.dict(app.extensions, references=None, drugs=None, ai=free_ai(CFG)))

    def test_provider_lock(self):
        for fields in (dict(AI="openai"), dict(GROQ_KEY=""), dict(FREE_CONFIRMED=False),
                       dict(GROQ_MODEL="unapproved")):
            self.assertIsNone(free_ai(dict(CFG, **fields)))

    @patch("groq_ai.post_json")
    def test_interpret_unknown_abbreviation(self, post):
        from evidence import NOTES
        post.side_effect = [dict(choices=[dict(finish_reason="stop", message=dict(content='{"term":"migraine"}'))]),
                            completion(NOTES["migraine"][1]["overview"])]
        result = respond(Conversation(), "Explain the term mgn")
        self.assertIn("interpreted", result["answer"])
        self.assertEqual(result["mode"], "ai")

    @patch("groq_ai.post_json")
    def test_valid_grounding(self, post):
        from evidence import NOTES
        post.return_value = completion(NOTES["migraine"][1]["overview"])
        result = respond(Conversation(), "Explain migrane")
        self.assertEqual(result["mode"], "ai")
        self.assertEqual(result["sources"][0]["title"], "Migraine")
        self.assertTrue(post.call_args.args[0].startswith("https://api.groq.com/"))
        self.assertNotIn("fixture", repr(result))

    @patch("groq_ai.post_json")
    def test_fabricated(self, post):
        post.return_value = completion("You have migraine with 95% probability. https://invalid.invalid")
        result = respond(Conversation(), "Explain migraine")
        self.assertEqual(result["mode"], "local")
        self.assertNotIn("95%", repr(result))

    @patch("groq_ai.post_json", side_effect=Quota())
    def test_quota(self, post):
        for _ in range(2):
            self.assertIn("quota", respond(Conversation(), "Explain migraine")["notice"])
        post.assert_called_once()

    @patch("groq_ai.post_json", side_effect=TimeoutError())
    def test_timeout(self, post):
        self.assertEqual(respond(Conversation(), "Explain migraine")["mode"], "local")

    @patch("groq_ai.post_json")
    def test_urgent_bypass(self, post):
        state = Conversation()
        for text in ("chest pain", "explain asthma"):
            self.assertEqual(respond(state, text)["level"], "emergency")
        post.assert_not_called()

    def test_vocabulary(self):
        for term, expected in (("hypothyroidism", "hypothyroidism"), ("psoriasis", "psoriasis"),
                               ("vitamin B12 deficiency", "vitamin b12 deficiency"),
                               ("gout", "gout"), ("COPD", "chronic obstructive pulmonary disease"),
                               ("Tylenol", "acetaminophen"), ("arthrits", "arthritis")):
            self.assertIn(expected, advance(Conversation(), "Explain " + term)[1][0]["topics"])

    @patch("free_services.fetch")
    def test_drugs(self, get):
        get.side_effect = [b'{"idGroup":{"rxnormId":["123"]}}', json.dumps(dict(results=[
            dict(openfda=dict(generic_name=["IBUPROFEN"]), warnings=["Synthetic test warning section."],
                 contraindications=["Synthetic contraindication text."])]))]
        service = Medicines()
        results = service.search("ibuprofen")
        self.assertEqual(len(results), 3)
        self.assertIn("Cached", service.search("ibuprofen")[0]["origin"])
        self.assertEqual(get.call_count, 2)
        with self.assertRaises(Unavailable):
            service.search("private address")

    def test_offline_area(self):
        service = RegionalCare([dict(geometry=dict(type="Point", coordinates=[0, 0]),
                                properties={"amenity": "clinic", "name": "Synthetic", "addr:city": "Example"})])
        self.assertEqual(service.find(dict(area="Example"), "medical_clinic")[0]["name"], "Synthetic")
        self.assertFalse(service.find(dict(area="Example"), "hospital"))
        self.assertEqual(service.find(dict(latitude=0, longitude=0), "medical_clinic")[0]["distance"], 0)
