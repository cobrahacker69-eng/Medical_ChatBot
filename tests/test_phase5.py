"""Fast isolation contracts. The live PostgreSQL checks run separately."""
import json
from unittest import TestCase
from unittest.mock import patch

from app import app
from conversation import Conversation
from database.workspace import snapshot, unpack
from workspace import enabled


class WorkspaceChecks(TestCase):
    def test_ordinary_runtime_has_no_workspace(self):
        with app.test_request_context("/"), patch.dict(app.config, TESTING=False):
            self.assertFalse(enabled())

    def test_guest_denied(self):
        client = app.test_client()
        for path in ("/health", "/library", "/timeline", "/api/saved/restore"):
            response = client.get(path)
            self.assertEqual(response.status_code, 403)
            self.assertIn("no-store", response.headers["Cache-Control"])

    def test_context_has_no_unrelated_runtime_state(self):
        state = Conversation()
        state.internal = "excluded"
        state.asked.add("duration")
        state.safety[1] = ("urgent", "self", [], "test")
        raw = json.dumps(snapshot(state))
        self.assertNotIn("excluded", raw)
        self.assertNotIn("last_reply", raw)
        restored = unpack(json.loads(raw))
        self.assertEqual(restored.asked, {"duration"})
        self.assertEqual(restored.safety[1][0], "urgent")

    def test_no_unprotected_mutations(self):
        client = app.test_client()
        for path in ("/manage", "/health", "/api/saved/new", "/api/saved/chat", "/api/saved/review"):
            self.assertEqual(client.post(path).status_code, 403)
