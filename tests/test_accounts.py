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
            expected = "123456" if body["type"] == "signup" else "654321"
            if body["token"] in self.used or body["token"] != expected:
                raise AuthError(400)
            self.used.add(body["token"])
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
        for path in ("/", "/assessment", "/emergency", "/care", "/reports", "/settings", "/notice"):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_registration(self):
        self.assertEqual(self.post("/register", **self.fields).status_code, 400)
        valid = dict(**self.fields, confirm=self.fields["password"], notice="yes", name="Demo")
        for key, value in (("name","<script>"),("confirm","wrong"),("email","invalid"),("notice","no")):
            self.assertEqual(self.post("/register", **{**valid,key:value}).status_code, 400)
        self.assertFalse(self.provider.calls)
        self.assertEqual(self.post("/register", **valid).location, "/verify")
        with patch.object(self.provider, "call", side_effect=AuthError(400, duplicate=True)):
            self.assertEqual(self.post("/register", **valid).location, "/verify")
        self.provider.failure = 400
        self.assertEqual(self.post("/register", **valid).status_code, 400)

    def test_confirmation_and_expired(self):
        self.assertEqual(self.post("/verify", **self.fields,code="000000").status_code, 400)
        self.assertEqual(self.post("/verify", **self.fields,code="123456").location, "/")
        self.assertTrue(self.profile.call_args.kwargs["notice"])
        self.assertEqual(self.client.get("/account").status_code, 200)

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
        reset = dict(**self.fields, confirm=self.fields["password"], code="654321")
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
        self.assertIn("Edited", self.post("/account",action="profile",name="Edited").text)
        self.post("/account",action="consent",notice="yes",external_ai="yes")
        self.assertTrue(self.profile.call_args.kwargs["choices"]["external_ai"])
        self.post("/account",action="consent",notice="yes")
        self.assertFalse(self.profile.call_args.kwargs["choices"]["external_ai"])

    def test_csrf_and_limits(self):
        self.assertEqual(self.client.post("/sign-in",data=self.fields).status_code,403)
        app.extensions["auth_limit"] = Window(0)
        self.assertEqual(self.post("/sign-in",**self.fields).status_code,429)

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
        self.assertFalse(self.client.get("/api/conversations").json["items"])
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
