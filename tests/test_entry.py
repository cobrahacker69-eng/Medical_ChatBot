"""No live provider calls. Google tests simulate PKCE callbacks."""
import base64
import hashlib
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

from app import app
from local_demo import Window
from tests.test_accounts import Fixture, fake_profile


class EntryTests(TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.provider = Fixture()
        self.provider.host = "fixture.supabase.co"
        self.enterContext(patch.dict(app.extensions, auth=self.provider, auth_limit=Window(12),
                                     requests=Window(40)))
        self.enterContext(patch.dict(app.config, BASE_URL="http://localhost:5000",
                                     GOOGLE_ENABLED=True))
        self.enterContext(patch("accounts.profile", side_effect=fake_profile))
        self.base = "http://localhost:5000"
        self.get("/")

    def get(self, path):
        return self.client.get(path, base_url=self.base)

    def post(self, path, **data):
        with self.client.session_transaction(base_url=self.base) as current:
            data["csrf_token"] = current["csrf"]
        return self.client.post(path, data=data, base_url=self.base)

    def test_landing_requires_choice(self):
        self.assertEqual(self.get("/dashboard").location, "/sign-in")
        html = self.get("/").text
        self.assertIn("Welcome to MedInsight", html)
        self.assertIn('action="/sign-in"', html)
        self.assertNotIn('id="composer"', html)
        self.assertEqual(self.post("/api/new").status_code, 403)
        self.assertEqual(self.client.post("/guest", base_url=self.base).status_code, 403)
        self.assertEqual(self.get("/emergency").status_code, 200)
        self.assertIn('action="/guest"', self.get("/").text)

    def test_explicit_guest_refresh_and_settings(self):
        self.assertEqual(self.post("/guest").location, "/")
        for path in ("/", "/care", "/assessment"):
            html = self.get(path).text
            self.assertIn('href="/sign-in"', html)
            self.assertNotIn('href="/register"', html)
        self.assertIn('id="composer"', self.get("/").text)
        html = self.get("/preferences").text
        for item in ("Guest account", 'href="/sign-in"', 'href="/register"'):
            self.assertIn(item, html)
        self.assertEqual(self.get("/account").location, "/sign-in")

    def test_identity_switch(self):
        self.post("/guest")
        with self.client.session_transaction(base_url=self.base) as previous:
            token = previous["csrf"]
        self.post("/sign-in", email="demo@example.org", password="fixture-only")
        with self.client.session_transaction(base_url=self.base) as current:
            self.assertNotEqual(token, current["csrf"])
            self.assertFalse(current.guest)
        self.assertIn('id="composer"', self.get("/").text)
        for item in ("Verified", "demo@example.org", "Privacy &amp; consent", "Sign out", "Signed in with Email"):
            self.assertIn(item, self.get("/settings").text)
        self.assertEqual(self.post("/logout").location, "/sign-in")
        self.assertNotIn('id="composer"', self.get("/").text)

    def test_invalid_auth_no_guest(self):
        self.provider.failure = 400
        self.assertEqual(self.post("/sign-in", email="a@example.org", password="incorrect").status_code,400)
        self.assertIn("Welcome to MedInsight", self.get("/").text)

    def test_google_unconfigured(self):
        with patch.dict(app.config, GOOGLE_ENABLED=False):
            self.assertIn("Google sign-in is not configured", self.get("/").text)
            self.assertEqual(self.post("/auth/google").status_code,503)

    def test_public_tour(self):
        welcome = self.get("/")
        for anchor in ("about","features","steps","demo"):
            self.assertIn(f'id="{anchor}"', welcome.text)
        self.assertEqual(welcome.text.count("<summary>"), 10)
        self.assertIn("Compare a sample reading", welcome.text)
        self.assertIn("Fictional example", welcome.text)
        self.assertIn("Review does not establish clinical accuracy", welcome.text)
        self.assertFalse(self.provider.calls)
        self.assertEqual(welcome.headers["Cache-Control"], "no-store")
        with self.get("/access.css") as css:
            self.assertIn("max-age=900", css.headers["Cache-Control"])
        self.assertEqual(self.get("/auth/callback").headers["Cache-Control"], "no-store")

    def test_callback_client_navigates_only_once(self):
        with self.get("/callback.js") as script:
            self.assertEqual(script.text.count('location.replace("/dashboard")'),1)
            self.assertIn("authenticated !== true", script.text)
        self.assertNotIn("authenticated", self.post("/auth/callback", code="invalid").text)

    def check_emergency(self, provider=None, guest=False):
        with self.client.session_transaction(base_url=self.base) as before:
            sid = before.sid
            uid = before.get("identity", {}).get("uid")
        # Public guidance must render independently of Auth and PostgreSQL.
        with patch.object(self.provider, "verified", side_effect=AssertionError()), patch(
                "accounts.profile", side_effect=AssertionError()):
            for _ in range(2):
                response = self.get("/emergency")
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.cache_control.no_store)
                html = response.text
                for marker in ('id="rail"', 'href="/emergency" aria-current="page"',
                               'href="/care"', 'href="tel:112"',
                               'Get immediate help', 'Warning signs', 'While waiting for help'):
                    self.assertIn(marker, html)
                for secret in ("demo@example.org", "fake-access", "fake-refresh"):
                    self.assertNotIn(secret, html)
                self.assertEqual('id="new" hidden' in html, not (guest or provider))
                self.assertEqual('class="history" hidden' in html, not (guest or provider))
                self.assertEqual("Guest Mode" in html, not provider)
                self.assertEqual('href="/sign-in"' in html, not provider)
                self.assertEqual('href="/settings"' in html, bool(provider))
                self.assertEqual('href="/reports"' in html, bool(provider))
                if provider:
                    self.assertIn("<strong>Demo</strong>", html)
                    self.assertIn("Signed in with " + provider, html)
                else:
                    self.assertNotIn("Signed in with", html)
        with self.client.session_transaction(base_url=self.base) as after:
            self.assertEqual(after.sid, sid)
            self.assertEqual(after.guest, guest)
            self.assertEqual(after.get("identity", {}).get("uid"), uid)
        if provider:
            self.assertIsNotNone(uid)
            self.assertIn("Signed in with " + provider, self.get("/settings").text)
            self.assertEqual(self.get("/account").status_code, 200)

    def test_emergency_signed_out_and_guest(self):
        self.check_emergency()
        self.post("/guest")
        self.check_emergency(guest=True)

    def assert_private_pages_denied(self):
        for path in ("/dashboard", "/reports", "/settings", "/account", "/change-password"):
            response = self.get(path)
            self.assertEqual((response.status_code, response.location), (302, "/sign-in"), path)
            self.assertNotIn("demo@example.org", response.text)
        self.assertEqual(self.post("/account", action="profile", name="Other").location, "/sign-in")

    def test_emergency_does_not_grant_workspace_or_private_routes(self):
        self.assertIn('href="/emergency"', self.get("/sign-in").text)
        self.get("/emergency")
        self.assert_private_pages_denied()
        self.assertEqual(self.get("/preferences").location, "/sign-in")
        for path in ("/api/conversations", "/api/restore"):
            self.assertEqual(self.get(path).status_code, 403)
        for path in ("/api/new", "/api/chat", "/api/rename", "/api/reset"):
            self.assertEqual(self.post(path).status_code, 403)
        self.post("/guest")
        self.get("/emergency")
        self.assert_private_pages_denied()
        self.assertIn("Guest account", self.get("/preferences").text)

    def test_logout_emergency_cannot_reopen_member_threads(self):
        self.post("/sign-in", email="demo@example.org", password="fixture-only")
        for path in ("/dashboard", "/reports", "/settings"):
            self.assertEqual(self.get(path).status_code, 200)
        self.assertIn("hardcoded demonstration data", self.get("/reports").text)
        self.assertNotIn(">68%<", self.get("/reports").text)
        with self.client.session_transaction(base_url=self.base) as member:
            cid = app.extensions["chats"].create(member["csrf"])
        self.post("/logout")
        self.get("/emergency")
        self.assert_private_pages_denied()
        self.assertEqual(self.get("/api/conversations").status_code, 403)
        self.post("/guest")
        self.assertEqual(self.get("/api/conversations").json["items"], [])
        self.assertEqual(self.client.get("/api/restore", base_url=self.base,
                         headers={"X-Conversation": cid}).status_code, 410)

    def test_expired_identity_cannot_open_reports_from_emergency(self):
        self.post("/sign-in", email="demo@example.org", password="fixture-only")
        self.provider.failure = 400
        with self.client.session_transaction(base_url=self.base) as member:
            member["identity"]["exp"] = 0
        self.assertEqual(self.get("/emergency").status_code, 200)
        self.assertEqual(self.get("/reports").location, "/sign-in")
        self.assert_private_pages_denied()

    def test_emergency_email(self):
        self.assertEqual(self.post("/sign-in", email="demo@example.org",
                                   password="synthetic example only").location, "/")
        self.check_emergency("Email")

    def test_emergency_google(self):
        state = self.post("/auth/google").json["state"]
        self.assertTrue(self.post("/auth/callback", state=state, code="a"*36).json["authenticated"])
        self.check_emergency("Google")
        self.post("/logout")
        self.check_emergency()

    def test_google_pkce(self):
        result = self.post("/auth/google").json
        url = urlsplit(result["url"])
        params = parse_qs(url.query)
        self.assertEqual((url.scheme,url.netloc,url.path), ("https","fixture.supabase.co","/auth/v1/authorize"))
        self.assertEqual(params["redirect_to"], [self.base+"/auth/callback"])
        self.assertEqual(params["provider"], ["google"])
        self.assertEqual(params["prompt"], ["select_account"])
        with self.client.session_transaction(base_url=self.base) as current:
            state, verifier, _ = current["oauth"]
        self.assertNotIn(verifier, str(result))
        self.assertEqual(result["state"], state)
        expected = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        self.assertEqual(params["code_challenge"], [expected])
        self.assertEqual(params["code_challenge_method"], ["s256"])
        self.provider.failure = 400
        self.assertEqual(self.post("/auth/callback",state=state,code="a"*36).status_code,400)
        self.assertEqual(self.provider.calls, ["token?grant_type=pkce"])
        self.assertEqual(self.post("/auth/callback",state=state,code="a"*36).status_code,400)
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(self.get("/account").location, "/sign-in")

    def test_callback_rejects_cancel_invalid_expired_and_wrong_tab(self):
        self.assertEqual(self.get("/auth/return-token").status_code,403)
        first = self.post("/auth/google").json["state"]
        self.assertEqual(self.get("/auth/return-token").status_code,200)
        self.assertNotIn("private-code", self.get("/auth/callback?code=private-code").text)
        self.post("/auth/google")
        self.assertEqual(self.post("/auth/callback",state=first,code="a"*36).status_code,400)
        state = self.post("/auth/google").json["state"]
        self.assertEqual(self.post("/auth/callback",state=state,code="").status_code,400)
        state = self.post("/auth/google").json["state"]
        with self.client.session_transaction(base_url=self.base) as current:
            current["oauth"] = (state, "unused", 0)
        self.assertEqual(self.post("/auth/callback",state=state,code="a"*36).status_code,400)
        self.assertFalse(self.provider.calls)
