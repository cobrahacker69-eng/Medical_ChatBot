"""Synthetic controller tests. No external requests or delivery."""
import base64
import json
import time
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from app import app
from auth_provider import AuthError, Supabase
from local_demo import Window


class Fixture:
    def __init__(self):
        self.uid = uuid4()
        self.calls = []
        self.failure = None
        self.used = set()

    def call(self, path, body=None, token=None, method="POST"):
        self.calls.append(path)
        if self.failure:
            raise AuthError(self.failure)
        if path == "verify":
            expected = "123456" if body["type"] == "email" else "654321"
            if body["token"] in self.used or body["token"] != expected:
                raise AuthError(400)
            self.used.add(body["token"])
            return {"access_token": "synthetic-verification-session"}
        return {}

    def verified(self, tokens):
        return dict(uid=self.uid, email="demo@example.org", exp=time.time()+600,
                    metadata={"display_name":"Demo","notice":"demo-1"},
                    access_token="fake-access", refresh_token="fake-refresh")


def fake_profile(db, uid, **kwargs):
    return dict(name=kwargs.get("name", "Demo"), created="Demo", choices={})


class Accounts(TestCase):
    def setUp(self):
        self.provider = Fixture()
        self.enterContext(patch.dict(app.extensions, auth=self.provider, auth_limit=Window(12),
                                     requests=Window(40)))
        self.profile = self.enterContext(patch("accounts.profile", side_effect=fake_profile))
        self.client = app.test_client()
        self.client.get("/sign-in")
        self.fields = dict(email="demo@example.org", password="synthetic example only")

    def post(self, path, **fields):
        with self.client.session_transaction() as store:
            fields["csrf_token"] = store["csrf"]
        return self.client.post(path, data=fields)

    def login(self):
        response = self.post("/sign-in?next=https://example.org", **self.fields)
        self.assertEqual(response.location, "/")

    def test_protected_and_guest(self):
        self.assertEqual(self.client.get("/account").location, "/sign-in")
        self.assertEqual(self.client.get("/preferences").location, "/sign-in")
        self.post("/guest")
        for path in ("/", "/assessment", "/emergency", "/care", "/preferences", "/notice"):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_registration(self):
        self.assertEqual(self.post("/register", **self.fields).status_code, 400)
        valid = dict(**self.fields, confirm=self.fields["password"], notice="yes", name="Demo")
        for key, value in (("name","<script>"),("confirm","wrong"),("email","invalid"),("notice","no")):
            self.assertEqual(self.post("/register", **{**valid,key:value}).status_code, 400)
        self.assertFalse(self.provider.calls)
        self.assertEqual(self.post("/register", **valid).location, "/verify")
        self.post("/verify",action="cancel")
        with patch.object(self.provider, "call", side_effect=AuthError(400, duplicate=True)):
            self.assertEqual(self.post("/register", **valid).location, "/verify")
        self.post("/verify",action="cancel")
        self.provider.failure = 400
        self.assertEqual(self.post("/register", **valid).status_code, 400)

    def test_confirmation_and_expired(self):
        self.post("/verify", action="resume", email=self.fields["email"])
        self.assertEqual(self.post("/verify", code="000000").status_code, 400)
        self.assertEqual(self.post("/verify", code="123456").location, "/")
        self.assertTrue(self.profile.call_args.kwargs["notice"])
        self.assertEqual(self.client.get("/account").status_code, 200)

    def test_verified_settings_isolated_between_clients(self):
        first = self.client
        self.post("/verify", action="resume", email=self.fields["email"])
        self.assertEqual(self.post("/verify", code="123456").location, "/")
        second = self.client = app.test_client()
        second.get("/sign-in")
        other = self.provider.verified({})
        other.update(uid=uuid4(), email="other@example.org", access_token="other-access",
                     refresh_token="other-refresh", metadata={"display_name": "OtherUser"})
        self.profile.side_effect = lambda db, uid, **kw: fake_profile(
            db, uid, name="OtherUser" if uid == other["uid"] else "Demo")
        with patch.object(self.provider, "verified", return_value=other):
            self.assertEqual(self.post("/sign-in", email=other["email"],
                                       password=self.fields["password"]).location, "/")
        original = self.provider.verified
        self.enterContext(patch.object(self.provider, "verified", side_effect=lambda tokens:
            other if tokens["access_token"] == "other-access" else original(tokens)))
        for client, name, email, excluded, excluded_name in (
                (first, "Demo", self.fields["email"], other["email"], "OtherUser"),
                (second, "OtherUser", other["email"], self.fields["email"], "Demo")):
            settings = client.get("/settings")
            self.assertEqual(settings.status_code, 200)
            for label in (f"<strong>{name}</strong>", email, "Verified", "Signed in with Email",
                          "Edit profile", "Change password", "Privacy &amp; consent", "Sign out"):
                self.assertIn(label, settings.text)
            account = client.get("/account")
            self.assertEqual(account.status_code, 200)
            for field in ("notice", "external_ai", "chat_retention", "health_memory"):
                self.assertIn(f'name="{field}"', account.text)
            for page in (settings, account):
                for private in (excluded, f"<strong>{excluded_name}</strong>", "fake-access",
                                "fake-refresh", "other-access", "other-refresh", self.fields["password"], "123456"):
                    self.assertNotIn(private, page.text)

    def test_pending_isolation_and_expiry(self):
        self.post("/verify",action="resume",email="  demo@EXAMPLE.org ")
        html = self.client.get("/verify").text
        self.assertIn("d***@example.org",html)
        self.assertNotIn("demo@example.org",html)
        self.assertNotIn("d***@example.org",app.test_client().get("/verify").text)
        for code in ("", "12345", "1234567", "abcdef"):
            self.assertEqual(self.post("/verify",code=code).status_code,400)
        self.assertEqual(self.post("/verify",email="other@example.org",code="123456").status_code,400)
        self.assertEqual(self.post("/reset",code="123456").status_code,400)
        with self.client.session_transaction() as s:
            s["pending"]["expires"] = 0
        self.assertEqual(self.post("/verify",code="123456").status_code,400)
        self.assertFalse(self.provider.calls)

    def test_resend_routes(self):
        for view,path in (("/verify","resend"),("/reset","recover")):
            self.post(view,action="resume",email=self.fields["email"])
            self.assertEqual(self.post(view,action="resend").status_code,429)
            with self.client.session_transaction() as s:
                s["pending"]["retry"] = 0
            self.assertEqual(self.post(view,action="resend").status_code,200)
            self.assertEqual(self.provider.calls[-1],path)
        self.assertEqual(self.provider.calls,["resend","recover"])

    def test_recovery_and_resend_rejections_are_not_success(self):
        with patch.object(self.provider, "call", side_effect=AuthError(400)):
            response = self.post("/forgot", email=self.fields["email"])
            self.assertEqual(response.status_code, 400)
            self.assertIn("rejected the email request", response.text)
        for view in ("/reset", "/verify"):
            self.post(view, action="resume", email=self.fields["email"])
            with self.client.session_transaction() as current:
                current["pending"]["retry"] = 0
                expires = current["pending"]["expires"]
            with patch.object(self.provider, "call", side_effect=AuthError(429, reason="over_email_send_rate_limit")):
                response = self.post(view, action="resend")
                self.assertEqual(response.status_code, 429)
                self.assertIn("Email sending limit", response.text)
                self.assertNotIn("Request processed", response.text)
                with self.client.session_transaction() as current:
                    self.assertEqual(current["pending"]["expires"], expires)
                    self.assertGreater(current["pending"]["retry"], 0)

    def test_mail_codes_are_classified_without_provider_details(self):
        provider = Supabase("https://demo.supabase.co", "sb_publishable_fixture")
        with patch("auth_provider.HTTPSConnection") as conn:
            response = conn.return_value.getresponse.return_value
            for path in ("signup", "resend", "recover"):
                for code, status in (("email_address_not_authorized",502), ("over_email_send_rate_limit",429)):
                    response.status = 400
                    response.read.return_value = ('{"error_code":"'+code+'","message":"private"}').encode()
                    with self.assertRaises(AuthError) as error:
                        provider.call(path, {})
                    self.assertEqual((error.exception.status,error.exception.reason),(status,code))
                    self.assertNotIn("private",str(error.exception))

    def test_mail_failures_are_not_retried(self):
        with patch("auth_provider.HTTPSConnection") as conn:
            provider = Supabase("https://demo.supabase.co","sb_publishable_fixture")
            transport = conn.return_value
            transport.getresponse.side_effect = TimeoutError()
            with self.assertRaises(AuthError) as caught:
                provider.call("recover", {"email":"demo@example.org"})
            self.assertEqual(caught.exception.status,504)
            transport.getresponse.side_effect = None
            response = transport.getresponse.return_value
            response.status = 500
            response.read.return_value = b'{"error_code":"unexpected_failure"}'
            with self.assertRaises(AuthError) as caught:
                provider.call("resend",{"type":"signup"})
            self.assertEqual(caught.exception.status,502)
            self.assertEqual(transport.request.call_count,2)

    def test_signup_transport_trace_is_sanitized(self):
        import os
        import io
        app.extensions["auth"] = Supabase("https://demo.supabase.co", "sb_publishable_fixture")
        fields = dict(**self.fields, confirm=self.fields["password"], notice="yes", name="Demo")
        output = io.StringIO()
        with patch.dict(os.environ, MEDINSIGHT_TRACE_SIGNUP="1"), patch("sys.stdout",output), \
                patch("auth_provider.HTTPSConnection") as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 422
            response.read.return_value = b'{"error_code":"validation_failed","message":"private-detail"}'
            self.assertEqual(self.post("/register", **fields).status_code,400)
            self.assertEqual(connection.return_value.request.call_args.args[:2], ("POST","/auth/v1/signup"))
            response.status = 200
            response.read.return_value = b'{"id":"fixture","confirmation_sent_at":"fixture-time"}'
            self.assertEqual(self.post("/register", **fields).location,"/verify")
        trace = output.getvalue()
        for marker in ("CSRF passed","Supabase HTTP 422","validation_failed","confirmation timestamp present"):
            self.assertIn(marker,trace)
        for secret in (*self.fields.values(),"private-detail","sb_publishable_fixture","fixture-time"):
            self.assertNotIn(secret,trace)

    def test_recovery_and_replay(self):
        self.login()
        self.assertEqual(self.post("/forgot", **self.fields).location, "/reset")
        reset = dict(password=self.fields["password"], confirm=self.fields["password"], code="654321")
        self.assertEqual(self.post("/reset", **reset).location, "/recovered")
        self.assertIn("logout?scope=global", self.provider.calls)
        self.assertEqual(self.client.get("/account").status_code, 302)
        self.assertEqual(self.post("/reset", **reset).status_code, 400)

    def test_rotation_logout_and_session_expiry(self):
        key = app.config["SESSION_COOKIE_NAME"]
        old = self.client.get_cookie(key).value
        self.login()
        cookie = self.client.get_cookie(key)
        self.assertNotEqual(old, cookie.value)
        self.assertTrue(cookie.http_only)
        self.assertNotIn("fake",cookie.value)
        self.assertEqual(self.client.get("/account").status_code, 200)
        self.assertEqual(self.post("/logout").location, "/sign-in")
        self.client.set_cookie(key,cookie.value)
        self.assertEqual(self.client.get("/account").status_code, 302)
        self.client.get("/sign-in")
        self.login()
        with self.client.session_transaction() as store:
            store.last -= 1300
        self.assertEqual(self.client.get("/account").status_code, 302)

    def test_refresh_and_forgery(self):
        self.login()
        with self.client.session_transaction() as store:
            store["identity"]["exp"] = 0
        self.assertEqual(self.client.get("/account").status_code, 200)
        self.assertIn("token?grant_type=refresh_token", self.provider.calls)
        self.assertEqual(self.post("/account", user_id=str(uuid4())).status_code, 400)
        self.provider.uid = uuid4()
        self.assertEqual(self.client.get("/account").location, "/sign-in")

    def test_edit_and_withdraw(self):
        self.login()
        saved = self.post("/account",action="profile",name="Edited")
        self.assertEqual(saved.location, "/settings#account")
        self.assertIn("Edited", self.client.get(saved.location).text)
        self.post("/account",action="consent",notice="yes",external_ai="yes")
        self.assertTrue(self.profile.call_args.kwargs["choices"]["external_ai"])
        self.post("/account",action="consent",notice="yes")
        self.assertFalse(self.profile.call_args.kwargs["choices"]["external_ai"])

    def test_profile_navigation_and_persistence(self):
        names = {}
        def repository(db, uid, **changes):
            names.setdefault(uid, changes.get("initial"))
            if "name" in changes:
                names[uid] = changes["name"]
            return fake_profile(db, uid, name=names[uid])
        self.profile.side_effect = repository
        self.login()
        html = self.client.get("/account").text
        for label in ("Cancel", "Back to Settings"):
            self.assertIn(f'href="/settings#account">{label}', html)
        forged = self.post("/account", action="profile", name="Invalid", uid=str(uuid4()))
        self.assertEqual(forged.status_code, 400)
        self.assertEqual(names, {self.provider.uid: "Demo"})
        saved = self.post("/account", action="profile", name="Updated")
        self.assertEqual((saved.status_code, saved.location), (303, "/settings#account"))
        self.assertIn("Profile saved.", self.client.get("/settings").text)
        self.assertNotIn("Profile saved.", self.client.get("/settings").text)
        self.post("/logout")
        self.login()
        self.assertIn("<strong>Updated</strong>", self.client.get("/settings").text)

    def test_password_gate_and_resend(self):
        path = "/change-password"
        self.assertEqual(self.client.get(path).location, "/sign-in")
        self.login()
        self.assertNotIn('name="password"', self.client.get(path).text)
        self.assertEqual(self.post(path, action="send", email="other@example.org").status_code, 400)
        self.assertEqual(self.post(path, action="send").status_code, 303)
        self.assertEqual(self.post(path, action="resend").status_code, 429)
        self.assertEqual(self.provider.calls.count("recover"), 1)
        self.assertEqual(self.post(path, action="update").status_code, 403)
        self.assertEqual(self.post(path, action="verify", code="111111").status_code, 400)
        with self.client.session_transaction() as store:
            store["pending"]["expires"] = 0
        self.assertEqual(self.post(path, action="verify", code="654321").status_code, 400)
        self.assertNotIn("user", self.provider.calls)
        self.assertEqual(self.post(path, action="cancel").location, "/settings#account")
        with self.client.session_transaction() as store:
            store["identity"]["provider"] = "Google"
        self.assertEqual(self.post(path, action="send").location, "/settings#account")
        self.assertIn("Google security", self.client.get("/settings").text)

    def test_password_wrong_owner(self):
        self.login()
        path = "/change-password"
        self.post(path, action="send")
        owner = self.provider.verified({})
        with patch.object(self.provider, "verified", side_effect=[owner, dict(owner, uid=uuid4())]):
            self.assertEqual(self.post(path, action="verify", code="654321").status_code, 403)
        self.assertNotIn("user", self.provider.calls)

    def test_password_change_and_relogin(self):
        self.login()
        path = "/change-password"
        self.post(path, action="send")
        self.assertEqual(self.post(path, action="verify", code="654321").status_code, 303)
        self.assertIn("Confirm new password", self.client.get(path).text)
        self.assertEqual(self.post(path, action="verify", code="654321").status_code, 403)
        new = "different synthetic example"
        for value, confirm in (("short","short"), (new, "different")):
            self.assertEqual(self.post(path, action="update", password=value, confirm=confirm).status_code, 400)
        self.assertNotIn("user", self.provider.calls)
        original = self.provider.call
        changed = False
        def provider(path, body=None, token=None, method="POST"):
            nonlocal changed
            if path == "user":
                self.assertEqual(method, "PUT")
                self.assertEqual(body, {"password": new})
                changed = True
            if path.startswith("token?") and changed and body["password"] != new:
                raise AuthError(400)
            return original(path, body, token, method)
        with patch.object(self.provider, "call", side_effect=provider):
            saved = self.post(path, action="update", password=new, confirm=new)
            self.assertEqual(saved.location, "/recovered")
            self.assertIn("logout?scope=global", self.provider.calls)
            self.assertEqual(self.client.get("/account").location, "/sign-in")
            self.assertEqual(self.post("/sign-in", **self.fields).status_code, 400)
            self.assertEqual(self.post("/sign-in", email=self.fields["email"], password=new).location, "/")

    def test_csrf_and_limits(self):
        self.assertEqual(self.client.post("/sign-in",data=self.fields).status_code,403)
        app.extensions["auth_limit"] = Window(0)
        self.assertEqual(self.post("/sign-in",**self.fields).status_code,429)

    def test_absolute_expiry_even_with_recent_activity(self):
        self.login()
        with self.client.session_transaction() as store:
            store.born -= 8 * 3600 + 1
        self.assertEqual(self.client.get("/settings").location, "/sign-in")
        self.assertEqual(self.client.get("/api/conversations").status_code, 403)
        self.assertEqual(self.client.get("/emergency").status_code, 200)

    def test_profile_output_escaped_and_owner_bound(self):
        self.login()
        self.profile.reset_mock()
        self.profile.side_effect = None
        self.profile.return_value = fake_profile(None, self.provider.uid, name='Demo <Example> "Test"')
        html = self.client.get("/account").text
        self.assertIn("Demo &lt;Example&gt;", html)
        self.assertNotIn("<Example>", html)
        self.assertNotIn("<Example>", self.client.get("/settings").text)
        self.profile.assert_called_once_with(app.extensions["account_db"], self.provider.uid)

    def test_query_values_removed_from_access_logs(self):
        import logging
        from accounts import RedactRequestSecrets
        for path in ("/auth/callback?code=synthetic-private", "/verify?token=synthetic-private",
                     "/reset?email=synthetic-private"):
            record = logging.LogRecord("werkzeug", logging.INFO, "", 0, "GET %s HTTP/1.1",
                                       (path,), None)
            self.assertTrue(RedactRequestSecrets().filter(record))
            self.assertNotIn("synthetic-private", record.getMessage())
            self.assertEqual(record.args, ())

    def test_no_implicit_guest_ai_after_logout(self):
        from accounts import allow_ai
        with self.client:
            self.client.get("/emergency")
            self.assertFalse(allow_ai())
            self.post("/guest")
            self.assertTrue(allow_ai())
            self.login()
            self.post("/logout")
            self.assertFalse(allow_ai())

    def test_consent_cannot_be_granted_by_forged_owner_or_missing_notice(self):
        self.login()
        self.profile.reset_mock()
        self.assertEqual(self.post("/account", action="consent", external_ai="yes",
                                   notice="yes", owner=str(uuid4())).status_code, 400)
        self.profile.assert_not_called()
        self.assertEqual(self.post("/account", action="consent", external_ai="yes").status_code, 400)
        self.profile.assert_called_once_with(app.extensions["account_db"], self.provider.uid)

    def test_signed_in_ai_requires_current_consent(self):
        from accounts import allow_ai
        with self.client:
            self.login()
            self.client.get("/account")
            self.assertFalse(allow_ai())
            self.profile.side_effect = None
            self.profile.return_value = {"choices": {"external_ai": True}}
            self.assertTrue(allow_ai())
            self.profile.side_effect = RuntimeError()
            self.assertFalse(allow_ai())

    def test_guest_threads_not_inherited(self):
        self.assertEqual(self.post("/sign-in", **self.fields).location, "/")
        with self.client.session_transaction() as store:
            key = store["csrf"]
        app.extensions["chats"].create(key)
        self.assertTrue(self.client.get("/api/conversations").json["items"])
        self.post("/logout")
        self.assertEqual(self.client.get("/api/conversations").status_code, 403)
        self.login()
        self.assertFalse(self.client.get("/api/conversations").json["items"])

    def test_credentials_and_outages(self):
        for status in (400,429,503):
            self.provider.failure = status
            self.assertEqual(self.post("/sign-in",**self.fields).status_code,status)
        self.provider.failure = None
        self.profile.side_effect = RuntimeError("sensitive")
        r = self.post("/sign-in",**self.fields)
        self.assertEqual(r.status_code,503)
        self.assertNotIn("sensitive",r.text)
        self.assertEqual(self.client.get("/emergency").status_code,200)

    def test_unverified_expired_and_issuer(self):
        auth = Supabase("https://demo.supabase.co","sb_publishable_fixture")
        uid = str(uuid4())
        user = dict(id=uid, email="demo@example.org", email_confirmed_at="verified")
        claims = dict(sub=uid, role="authenticated", aud="authenticated", session_id=str(uuid4()),
                      iss="https://demo.supabase.co/auth/v1",exp=time.time()+600)
        def verify(data):
            body = base64.urlsafe_b64encode(json.dumps(data).encode()).decode()
            return auth.verified(dict(access_token="header."+body+".fixture",refresh_token="fake"))
        with patch.object(auth,"call",return_value=user):
            self.assertEqual(str(verify(claims)["uid"]),uid)
            for invalid in (dict(exp=1),dict(iss="elsewhere"),dict(aud="other")):
                with self.assertRaises(AuthError):
                    verify({**claims,**invalid})
            user["email_confirmed_at"] = None
            with self.assertRaises(AuthError):
                verify(claims)
        with patch.object(auth,"call",side_effect=AuthError(400)), self.assertRaises(AuthError):
            verify(claims)
