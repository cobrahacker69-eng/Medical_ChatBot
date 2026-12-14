from unittest import TestCase
from unittest.mock import Mock, patch
from app import app
from chat import respond, response_status, Conversation
from labels import extract_label
from groq_ai import Groq
from tests.test_free import CFG, completion

SET = "11111111-1111-1111-1111-111111111111"
DOC = "22222222-2222-2222-2222-222222222222"
XML = f'<document xmlns="urn:hl7-org:v3"><id root="{DOC}"/><setId root="{SET}"/><versionNumber value="2"/><title>IBUPROFEN</title></document>'.encode()


def label():
    return dict(set_id=SET, id=DOC, version="2",
                openfda=dict(generic_name=["IBUPROFEN"], brand_name=["Synthetic example"],
                             pharm_class_epc=["Class A"], route=["ORAL"]),
                active_ingredient=["Ingredient X"], indications_and_usage=["Example use"],
                warnings=["first " * 500, "critical final paragraph"],
                contraindications=["Example exclusion"], pregnancy=["Example precaution"])


class LabelTests(TestCase):
    @patch("labels.fetch", return_value=XML)
    def test_complete_sections_and_verified_link(self, fetch):
        card = extract_label([label()], "ibuprofen")
        self.assertEqual(card["daily"], "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=" + SET)
        self.assertTrue(card["sections"]["Warnings"].endswith("critical final paragraph"))
        self.assertEqual(card["sections"]["Pregnancy and nursing"], "Example precaution")
        self.assertEqual(card["fields"]["Drug class"], "Class A")
        self.assertEqual(card["purpose"], "Example use")
        self.assertEqual(card["sections"]["When not to use"], "Example exclusion")
        self.assertEqual(card["fields"]["Active ingredient"], "Ingredient X")

    @patch("labels.fetch")
    def test_wrong_spl_or_version(self, fetch):
        for raw in (b"bad", XML.replace(DOC.encode(), SET.encode()), XML.replace(b'"2"', b'"3"'),
                    XML.replace(b"IBUPROFEN", b"OTHER")):
            fetch.return_value = raw
            self.assertIsNone(extract_label([label()], "ibuprofen")["daily"])

    def test_missing_fields(self):
        card = extract_label([dict(openfda=dict(generic_name=["IBUPROFEN"]))], "ibuprofen")
        self.assertFalse(card["fields"] or card["sections"] or card["daily"])
        self.assertIsNone(extract_label([None, {}, dict(openfda="bad")], "ibuprofen"))

    @patch("labels.fetch", return_value=XML)
    def test_multiple_products_never_merged(self, fetch):
        wrong = label()
        wrong["openfda"]["generic_name"] = ["OTHER"]
        other = label()
        other.pop("active_ingredient")
        other["warnings"] = ["unrelated"]
        card = extract_label([wrong, other, label()], "ibuprofen")
        self.assertEqual(card["matches"], 2)
        self.assertNotIn("unrelated", str(card))

    @patch("labels.fetch")
    def test_invalid_set_id_not_followed(self, fetch):
        self.assertIsNone(extract_label([dict(label(), set_id="../private")], "ibuprofen")["daily"])
        fetch.assert_not_called()


class PresentationTests(TestCase):
    def setUp(self):
        self.enterContext(app.app_context())
        self.drugs = Mock()
        self.drugs.search.return_value = []
        self.enterContext(patch.dict(app.extensions, ai=None, references=None, drugs=self.drugs))

    def test_history_keeps_both_symptoms(self):
        result = respond(Conversation(), "I take ibuprofen and have a cough and fever")
        self.drugs.search.assert_not_called()
        self.assertEqual({s["title"] for s in result["sources"]}, {"Cough", "Fever"})
        self.assertIn("ibuprofen", result["summary"])
        self.assertIn("start", result["question"])

    def test_topic_change(self):
        state = Conversation()
        respond(state, "Explain ibuprofen")
        result = respond(state, "What is migraine?")
        self.assertEqual(result["sources"][0]["title"], "Migraine")
        self.assertNotIn("ibuprofen", str(result))

    def test_both_emergency_paths(self):
        for prior in ("", "What is ibuprofen?"):
            state = Conversation()
            if prior:
                respond(state, prior)
            with patch.dict(app.extensions, ai=Mock(), references=Mock(), drugs=Mock()):
                result = respond(state, "Severe chest pain and difficulty breathing")
                self.assertEqual(result["status"], "Independent emergency response")
                self.assertIn("emergency services now", result["action"])
                self.assertFalse(result["sources"] or result["question"] or result.get("medications"))
                self.assertNotIn("ibuprofen", str(result))
                for service in ("ai", "references", "drugs"):
                    self.assertFalse(app.extensions[service].mock_calls)

    @patch("labels.fetch", return_value=XML)
    def test_human_sources_and_status(self, fetch):
        card = extract_label([label()], "ibuprofen")
        for origin, status in [("Live US label", "Live medical information"),
                               ("Cached US medication information", "Cached medical information")]:
            self.drugs.search.return_value = [dict(provider="openFDA", card=card, origin=origin)]
            result = respond(Conversation(), "What is ibuprofen?")
            self.assertEqual(result["status"], status)
            self.assertEqual({s["provider"] if "provider" in s else "MedlinePlus" for s in result["sources"]},
                             {"DailyMed", "MedlinePlus"})
            self.assertNotIn("api.fda.gov", str(result))

    @patch("groq_ai.post_json")
    def test_ai_label_only_on_valid_selection(self, post):
        app.extensions["ai"] = Groq(CFG)
        post.return_value = completion("invented treatment")
        result = respond(Conversation(), "Explain migraine")
        self.assertEqual(result["status"], "Local educational fallback")
        self.assertNotIn("invented treatment", str(result))
        post.return_value = completion("E0")
        self.assertIn("Groq-assisted", respond(Conversation(), "Explain migraine")["status"])
