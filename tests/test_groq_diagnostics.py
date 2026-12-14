"""Offline transport, response and evidence regressions. No real credentials."""
import json
from unittest import TestCase
from unittest.mock import patch

from app import app
from chat import Conversation, respond
from groq_ai import Groq, configuration_issue
from tests.test_free import CFG


def envelope(content, reason="stop"):
    return {"choices": [{"finish_reason": reason, "message": {"content": content}}]}


def selected(ids, question="", followup=""):
    return envelope(json.dumps(dict(answer=ids, question=question, followup=followup)))


class DiagnosticsTests(TestCase):
    def setUp(self):
        self.enterContext(app.app_context())
        self.enterContext(patch.dict(app.extensions, ai=Groq(CFG), references=None, drugs=None))
        self.post = self.enterContext(patch("groq_ai.post_json"))

    def ask(self, message="Explain migraine"):
        return respond(Conversation(), message)

    def test_short_id_and_optional_question(self):
        self.post.return_value = selected(["E0"])
        result = self.ask()
        self.assertEqual(result["mode"], "ai")
        self.assertIn("Migraine", result["answer"])
        self.assertIn("understand", result["question"])
        self.assertEqual(result["sources"][0]["url"], "https://medlineplus.gov/migraine.html")
        endpoint, request, headers = self.post.call_args.args
        self.assertEqual(endpoint, "https://api.groq.com/openai/v1/chat/completions")
        self.assertTrue(headers["Authorization"].startswith("Bearer "))
        self.assertFalse(request["include_reasoning"])
        schema = request["response_format"]["json_schema"]
        self.assertTrue(schema["strict"])
        self.assertIn("E0", schema["schema"]["properties"]["answer"]["items"]["enum"])
        self.assertEqual(schema["schema"]["properties"]["question"]["enum"], ["focus", ""])

    def test_invalid_answers_and_question(self):
        for ids in (["E9"], ["E0", "E0"], ["invented"], []):
            app.extensions["ai"] = Groq(CFG)
            self.post.return_value = selected(ids)
            result = self.ask()
            self.assertEqual(result["mode"], "local")
            self.assertEqual(result["diagnostic"], "medical_evidence")
        self.post.return_value = selected(["E0"], "inject")
        self.assertEqual(self.ask()["diagnostic"], "structured_output")

    def test_invalid_response_diagnostics(self):
        for response, code in [
            ({}, "invalid_envelope"), (envelope(""), "empty_output"),
            (envelope("partial", "length"), "truncated_output"),
            (envelope("{}", "tool_calls"), "unexpected_finish"),
            (envelope("not JSON"), "invalid_model_json"),
            (envelope('{"urgency":"safe"}'), "structured_output"),
        ]:
            with self.subTest(code=code):
                app.extensions["ai"] = Groq(CFG)
                self.post.return_value = response
                self.assertEqual(self.ask()["diagnostic"], code)

    def test_budget_before_transport(self):
        app.extensions["ai"] = Groq(dict(CFG, AI_TOKENS=30))
        self.assertEqual(self.ask()["diagnostic"], "token_budget")
        app.extensions["ai"] = Groq(dict(CFG, AI_CALLS=0))
        self.assertEqual(self.ask()["diagnostic"], "request_quota")
        self.post.assert_not_called()

    def test_configuration(self):
        for config, expected in [({"AI": "off"}, "provider_disabled"),
                                 ({"GROQ_KEY": " "}, "missing_credentials"),
                                 ({"FREE_CONFIRMED": False}, "free_plan_unconfirmed")]:
            self.assertEqual(configuration_issue({**CFG, **config}), expected)

    def test_internal_errors_redacted(self):
        for error, code in ((RuntimeError("sensitive-marker"), "internal_exception"),
                            (TimeoutError("sensitive-marker"), "timeout")):
            self.post.side_effect = error
            reply = self.ask()
            self.assertEqual(reply["diagnostic"], code)
            self.assertNotIn("sensitive-marker", str(reply))

    def test_followup_changes_evidence(self):
        state = Conversation()
        self.post.return_value = selected(["E0"], "focus", "What symptoms?")
        first = respond(state, "Explain migraine")
        self.post.return_value = selected(["E0"])
        second = respond(state, "What causes it?")
        self.assertNotEqual(first["answer"], second["answer"])
        self.assertIn("Genetics", second["answer"])
        self.assertEqual(first["sources"], second["sources"])
        context = json.loads(self.post.call_args.args[1]["messages"][1]["content"])["context"]
        self.assertEqual(context["focus"], "causes")
        self.assertEqual(context["turn"], 2)
        self.assertEqual(context["topics"], ["migraine"])


class TransportTests(TestCase):
    @patch("providers.http.client.HTTPSConnection")
    def test_http_status_and_timeout(self, connection):
        with app.app_context(), patch.dict(app.extensions, ai=Groq(CFG), references=None, drugs=None):
            client = connection.return_value
            for status, code in [(401, "invalid_credentials"), (403, "access_denied"),
                                 (400, "http_failure"), (503, "http_failure"), (429, "rate_limit")]:
                app.extensions["ai"] = Groq(CFG)
                client.getresponse.return_value.status = status
                result = respond(Conversation(), "Explain migraine")
                self.assertIn(code, result["diagnostic"])
                self.assertIn(str(status), result["diagnostic"])
                self.assertEqual(result["mode"], "local")
            self.assertEqual(client.request.call_count, 5)
            client.getresponse.side_effect = TimeoutError()
            app.extensions["ai"] = Groq(CFG)
            self.assertEqual(respond(Conversation(), "Explain migraine")["diagnostic"], "timeout")
