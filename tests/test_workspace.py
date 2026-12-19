from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from app import app
from chat import Chats, TTL
from tests.test_accounts import Fixture, Window, fake_profile


class Workspace(TestCase):
    def setUp(self):
        self.store = Chats()
        self.enterContext(patch.dict(app.extensions, auth=Fixture(), auth_limit=Window(40),
                                    requests=Window(100), ai=None, drugs=None, chats=self.store))
        self.enterContext(patch("accounts.profile", side_effect=fake_profile))
        self.client = self.login()
        with self.client.session_transaction() as session:
            self.owner = session["csrf"]
        self.cid = self.store.create(self.owner)

    def login(self):
        client = app.test_client()
        client.get("/sign-in")
        with client.session_transaction() as session:
            csrf = session["csrf"]
        response = client.post("/sign-in", data=dict(email="demo@example.org",
                               password="synthetic example only", csrf_token=csrf))
        self.assertEqual(response.location, "/")
        return client

    def ask(self, message, turn=0):
        response = self.client.post("/api/chat", headers={"X-CSRF-Token": self.owner},
            json=dict(id=str(uuid4()), turn=turn, message=message, conversation=self.cid))
        self.assertEqual(response.status_code, 200)
        return response.json

    def test_choices_and_escalation(self):
        first = self.ask("My ear hurts")
        self.assertEqual(first["choices"], ["Yes", "No"])
        urgent = self.ask("I cannot breathe", 1)
        self.assertNotIn("choices", urgent)
        page = self.client.get("/reports").text
        self.assertIn(urgent["label"], page)
        self.assertIn(urgent["action"], page)
        self.assertNotIn(first["action"], page)

    def test_owner_scope(self):
        self.ask("My ear hurts")
        other = self.login()
        for path in ("/dashboard", "/reports"):
            page = self.client.get(path)
            self.assertTrue(page.cache_control.no_store)
            self.assertIn(self.cid, page.text)
            self.assertNotIn(self.cid, other.get(path).text)

    def test_expiry(self):
        self.ask("My ear hurts")
        state = self.store.entries[self.owner, self.cid]
        before = state.touched
        self.assertIn("ear pain", self.client.get("/reports").text)
        self.assertEqual(state.touched, before)
        state.touched -= TTL + 1
        self.assertNotIn("ear pain", self.client.get("/reports").text)
        self.assertNotIn(self.cid, self.client.get("/dashboard").text)
