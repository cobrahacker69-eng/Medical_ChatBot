"""In-memory fictional fixtures through the account controller."""
from io import BytesIO
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from app import app
from local_demo import Window
from tests.test_accounts import Fixture, fake_profile

API = "/api/documents"
MAX = 5 * 1024 * 1024


def image(kind="PNG", size=(4, 4)):
    from PIL import Image
    out = BytesIO()
    Image.new("RGB", size).save(out, kind)
    return out.getvalue()


def pdf(pages=1, encrypted=False):
    from pypdf import PdfWriter
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=100, height=100)
    if encrypted:
        writer.encrypt("fictional")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


class Intake(TestCase):
    def setUp(self):
        from medical_reports.store import Store
        self.vault = Store(app.session_interface)
        self.auth = Fixture()
        self.enterContext(patch.dict(app.extensions, auth=self.auth, documents=self.vault,
                                     requests=Window(500), auth_limit=Window(100)))
        self.enterContext(patch("accounts.profile", side_effect=fake_profile))
        self.c, self.h = self.login()

    def login(self):
        c = app.test_client()
        c.get("/sign-in")
        with c.session_transaction() as s:
            token = s["csrf"]
        r = c.post("/sign-in", data=dict(email="demo@example.org", password="synthetic example",
                                         csrf_token=token))
        self.assertEqual(r.status_code, 302)
        with c.session_transaction() as s:
            return c, {"X-CSRF-Token": s["csrf"]}

    def start(self, **changes):
        data = dict(name="Example.png", size=len(image()), mime="image/png", acknowledged=True)
        return self.c.post(API, json={**data, **changes}, headers=self.h)

    def send(self, key, data, mime="image/png"):
        return self.c.post(API+"/content", headers={**self.h, "X-Document": key},
                           data=data, content_type=mime)

    def upload(self, data=None, name="Example.png", mime="image/png"):
        data = image() if data is None else data
        key = self.start(size=len(data), name=name, mime=mime).json["id"]
        return self.send(key, data, mime)

    def remove(self, key):
        return self.c.post(API+"/delete", headers={**self.h, "X-Document": key})

    def test_guest_csrf_and_notice(self):
        guest = app.test_client()
        self.assertEqual(guest.get(API).status_code, 401)
        self.assertEqual(self.c.post(API, headers={"X-CSRF-Token":"wrong"}).status_code, 403)
        self.assertEqual(self.start(acknowledged=False).status_code, 400)
        self.assertEqual(self.start(owner="invented").status_code, 400)

    def test_owner_session_and_account(self):
        r = self.upload()
        self.assertEqual(r.status_code, 201)
        self.assertNotIn(b"Example", r.data)
        self.assertNotIn(str(self.auth.uid).encode(), r.data)
        self.assertIn("no-store", r.headers["Cache-Control"])
        for different in (False, True):
            if different:
                self.auth.uid = uuid4()
            other, headers = self.login()
            headers["X-Document"] = r.json["id"]
            self.assertEqual(other.get(API).json["items"], [])
            self.assertEqual(other.get(API+"/metadata", headers=headers).status_code, 404)
            self.assertEqual(other.post(API+"/delete", headers=headers).status_code, 404)
            self.assertEqual(other.post(API+"/content", headers=headers, data=image(),
                                        content_type="image/png").status_code, 404)

    def test_names(self):
        for name in ("", "../x.png", "C:\\x.png", "CON.png", "A\u202e.png", "<img>.png",
                     "/a.png", "x.pdf.png", "x"*200+".png", "x.exe", "x.jpg"):
            self.assertIn(self.start(name=name).status_code, (400, 415))
        self.assertEqual(self.start(mime="application/pdf").status_code, 415)

    def test_limits(self):
        self.assertEqual(self.start(size=0).status_code, 400)
        self.assertEqual(self.start(size=MAX+1).status_code, 413)
        self.assertEqual(self.send("unknown", b"x"*(MAX+1)).status_code, 413)
        for url in ("/api/chat", "/sign-in", API):
            self.assertEqual(self.c.post(url, data=b"x"*65537, headers=self.h).status_code, 413)

    def test_valid(self):
        for data, name, mime in ((image(), "A.png", "image/png"),
                                 (image("JPEG"), "A.jpg", "image/jpeg"),
                                 (pdf(), "A.pdf", "application/pdf")):
            r = self.upload(data, name, mime)
            self.assertEqual(r.status_code, 201)
            self.assertFalse(r.json["extraction_available"])
            self.assertEqual(r.json["state"], "validated")

    def test_rejected(self):
        for payload in (b"fictional", image()[:-8], image("JPEG"), image(size=(4097, 1)),
                        image(size=(3500, 3500))):
            self.assertEqual(self.upload(payload).status_code, 422)
        for data in (pdf(11), pdf(encrypted=True), pdf()[:-20], b"%PDF-1.4\n%%EOF"):
            self.assertEqual(self.upload(data, "A.pdf", "application/pdf").status_code, 422)
        self.assertFalse(self.vault.records)

    def test_replay_quota_and_delete(self):
        key = self.upload().json["id"]
        self.assertEqual(self.send(key, image()).status_code, 409)
        self.assertNotEqual(self.upload().json["id"], key)
        self.upload()
        self.assertEqual(self.start().status_code, 429)
        self.assertEqual(self.remove(key).status_code, 200)
        self.assertEqual(self.remove(key).status_code, 404)

    def test_expiry(self):
        self.vault.ttl = 1
        self.upload()
        with patch("medical_reports.store.monotonic", return_value=10**12):
            self.vault.sweep()
        self.assertFalse(self.vault.records)

    def test_session_expiry(self):
        self.upload()
        with self.c.session_transaction() as s:
            s.last -= 1300
        self.assertEqual(self.c.get(API).status_code, 401)
        self.assertFalse(self.vault.records)

    def test_interruption(self):
        key = self.start().json["id"]
        self.assertEqual(self.send(key, b"x").status_code, 400)
        self.assertFalse(self.vault.records)

    def test_delete_during_validation(self):
        key = self.start().json["id"]
        entered, finish = Event(), Event()
        responses = []

        def hold(*args):
            entered.set()
            finish.wait(8)
            return 1

        with patch("medical_reports.api.validate", side_effect=hold):
            worker = Thread(target=lambda: responses.append(self.send(key, image())))
            worker.start()
            try:
                self.assertTrue(entered.wait(4))
                self.assertEqual(self.send(key, image()).status_code, 409)
                other = self.start().json["id"]
                self.assertEqual(self.send(other, image()).status_code, 409)
                self.assertEqual(self.remove(key).status_code, 200)
            finally:
                finish.set()
                worker.join()
        self.assertEqual(responses[0].status_code, 404)
        self.assertFalse(self.vault.records)

    def test_expired_ticket(self):
        key = self.start().json["id"]
        self.vault.records[key].deadline = 0
        self.assertEqual(self.send(key, image()).status_code, 410)
        self.assertFalse(self.vault.records)

    def test_revoke_before_cleanup_error(self):
        from medical_reports.contracts import Metadata
        key = self.upload().json["id"]
        row = self.vault.records[key]
        with patch.object(Metadata, "transition", side_effect=RuntimeError("private-example")):
            response = self.remove(key)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private-example", response.data)
        self.assertIsNone(row.body)
        self.assertFalse(self.vault.records)

    def test_failure_does_not_leak(self):
        with self.assertNoLogs(app.logger, "WARNING"), patch(
                "medical_reports.api.validate", side_effect=OSError("sensitive-canary")):
            response = self.upload(b"sensitive-canary", "sensitive-canary.png")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"sensitive-canary", response.data)
        self.assertFalse(self.vault.records)

    def test_logout_and_restart(self):
        from medical_reports.store import Store
        key = self.upload().json["id"]
        with patch.dict(app.extensions, documents=Store(app.session_interface)):
            self.assertEqual(self.remove(key).status_code, 404)
        self.c.post("/logout", headers=self.h)
        self.assertFalse(self.vault.records)

    def test_origin_headers_and_content(self):
        key = self.start().json["id"]
        headers = {**self.h, "X-Document":key}
        self.assertEqual(self.c.post(API+"/delete", headers={**headers,"Origin":"https://example.org"}).status_code, 403)
        self.assertEqual(self.c.get(API, headers={"X-Length":"a"*16385}).status_code, 400)
        self.assertEqual(self.send(key, image(), "multipart/form-data").status_code, 415)
        self.assertFalse(self.vault.records)

    def test_large_body_and_quota(self):
        data = image(size=(300,300))
        from PIL import Image
        out = BytesIO()
        Image.open(BytesIO(data)).save(out, "PNG", compress_level=0)
        data = out.getvalue()
        self.assertGreater(len(data), 65536)
        self.assertEqual(self.upload(data).status_code, 201)
        self.vault.per_session = len(data)
        self.assertEqual(self.start().status_code, 429)
        self.vault.total = len(data)
        self.c, self.h = self.login()
        self.assertEqual(self.start().status_code, 429)

    def test_expired_verifier(self):
        self.upload()
        self.auth.failure = 400
        with self.c.session_transaction() as s:
            s["identity"]["exp"] = 0
        self.assertEqual(self.c.get(API).status_code, 401)
        self.assertFalse(self.vault.records)

    def test_pdf_interactive_marker(self):
        from pypdf import PdfWriter
        from pypdf.generic import NameObject, DictionaryObject
        writer = PdfWriter()
        writer.add_blank_page(width=10, height=10)
        writer.root_object[NameObject("/OpenAction")] = DictionaryObject()
        out = BytesIO()
        writer.write(out)
        self.assertEqual(self.upload(out.getvalue(), "A.pdf", "application/pdf").status_code, 422)
        self.assertFalse(self.vault.records)
