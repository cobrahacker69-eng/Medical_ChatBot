"""Exercise the reading boundary using the existing synthetic sign-in controller."""
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from medical_reports import extraction, reading
from medical_reports.image_processing import prepare
from medical_reports.ocr import available
from medical_reports.quality import decode, PAGE_CHARS, DOCUMENT_CHARS, suspicious
from medical_reports.store import IntakeError
from tests import test_phase6b as intake
from tests.reading_fixtures import report, photo, SAMPLE, PAGES
from tests.reading_evaluation import compare

API = intake.API


class Reading(TestCase):
    setUp = intake.Intake.setUp
    login = intake.Intake.login
    start = intake.Intake.start
    send = intake.Intake.send
    upload = intake.Intake.upload
    remove = intake.Intake.remove

    def add(self, body=None, image=False):
        r = self.upload(body or report(), "Example.png" if image else "Example.pdf",
                        "image/png" if image else "application/pdf")
        self.assertEqual(r.status_code,201)
        self.key = r.json["id"]
        self.headers = {**self.h,"X-Document":self.key}
        return self.vault.records[self.key]

    def extract(self):
        return self.c.post(API+"/extract",headers=self.headers)

    def page(self, number=1):
        return self.c.get(API+"/page",headers={**self.headers,"X-Page":str(number)})

    def test_pages(self):
        row = self.add(report(PAGES,(4,5),(4,)))
        r = self.extract()
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json["state"],"review_required")
        self.assertNotIn(b"FICTIONAL", r.data)
        self.assertNotIn(b"FICTIONAL", self.c.get(API).data)
        self.assertEqual(self.page().json["text"],SAMPLE)
        self.assertEqual(self.page(2).json["text"],PAGES[1])
        self.assertEqual(self.page(3).json["quality"],"blank")
        self.assertEqual(self.page(4).json["method"],"mixed" if available() else "pdf_text")
        self.assertEqual(self.page(5).json["method"],"ocr" if available() else None)
        self.assertEqual(self.page(6).status_code,400)
        self.assertEqual(self.page().json["document_id"],self.key)
        self.assertIn("no-store",self.page().headers["Cache-Control"])
        self.assertEqual(self.extract().status_code,409)
        self.remove(self.key)
        self.assertFalse(row.results)
        self.assertIsNone(row.body)
        self.assertEqual(self.page().status_code,404)
        self.assertEqual(self.extract().status_code,404)

    def test_notice_and_state(self):
        key=self.start().json["id"]
        self.assertEqual(self.c.post(API+"/extract",headers={**self.h,"X-Document":key}).status_code,409)
        row = self.add()
        row.acknowledged=False
        self.assertEqual(self.extract().status_code,409)
        self.assertEqual(self.page().status_code,409)

    def test_access(self):
        self.add()
        self.assertEqual(self.extract().status_code,200)
        for other_account in (False,True):
            if other_account:
                self.auth.uid=uuid4()
            other, h=self.login()
            h.update({"X-Document":self.key,"X-Page":"1"})
            self.assertEqual(other.get(API+"/page",headers=h).status_code,404)
            for action in ("/extract","/cancel"):
                self.assertEqual(other.post(API+action,headers=h).status_code,404)
        guest=intake.app.test_client()
        guest.get("/sign-in")
        with guest.session_transaction() as s:
            h={"X-CSRF-Token":s["csrf"]}
        self.assertEqual(guest.post(API+"/extract",headers=h).status_code,401)
        guest.post("/guest",headers=h)
        with guest.session_transaction() as s:
            h={"X-CSRF-Token":s["csrf"]}
        self.assertEqual(guest.post(API+"/extract",headers=h).status_code,401)
        self.assertEqual(guest.get(API+"/page").status_code,401)

    def test_csrf_origin(self):
        self.add()
        for h in ({"X-CSRF-Token":"bad"},{"Origin":"https://example.org"}):
            self.assertEqual(self.c.post(API+"/extract",headers={**self.headers,**h}).status_code,403)

    def test_crash_retry_limit(self):
        self.add()
        with patch("medical_reports.extraction.run",side_effect=RuntimeError("private-canary")):
            for _ in range(2):
                r=self.extract()
                self.assertEqual(r.status_code,503)
                self.assertNotIn(b"private-canary",r.data)
            self.assertEqual(self.extract().status_code,409)
        self.assertEqual(self.page().status_code,409)

    def test_timeout_and_retry(self):
        self.add()
        with patch("medical_reports.extraction.run",side_effect=IntakeError(504,"Extraction timed out.")):
            self.assertEqual(self.extract().status_code,504)
        self.assertEqual(self.extract().status_code,200)

    def race(self,action):
        row=self.add()
        entered=Event()
        responses=[]
        def wait(data,kind,count,stop):
            entered.set()
            stop.wait(8)
            return [[SAMPLE,[], "",None]]
        with patch("medical_reports.extraction.run",side_effect=wait):
            thread=Thread(target=lambda:responses.append(self.extract()))
            thread.start()
            self.assertTrue(entered.wait(4))
            self.assertEqual(self.extract().status_code,409)
            if action=="cancel":
                self.assertEqual(self.c.post(API+"/cancel",headers=self.headers).status_code,202)
            elif action=="delete":
                self.remove(self.key)
            elif action=="logout":
                self.c.post("/logout",headers=self.h)
            else:
                row.deadline=0
                self.vault.sweep()
            thread.join(10)
        self.assertIn(responses[0].status_code,(401,404,409))
        self.assertFalse(row.results)
        self.assertNotEqual(self.page().status_code,200)

    def test_cancel(self):
        self.race("cancel")
        self.assertEqual(self.extract().status_code,200)

    def test_logout(self):
        self.race("logout")

    def test_delete(self):
        self.race("delete")

    def test_expire(self):
        self.race("expire")

    def test_session_expiry(self):
        self.add()
        self.extract()
        with self.c.session_transaction() as s:
            s.last-=1300
        self.assertEqual(self.page().status_code,401)
        self.assertFalse(self.vault.records)

    def test_ocr_unavailable(self):
        self.add(photo(),True)
        with patch("medical_reports.extraction.available",return_value=False):
            self.assertEqual(self.extract().status_code,415)
        with patch("medical_reports.reading.English",side_effect=OSError):
            rows=reading.read(report(("",),(1,)),"pdf",1)
        self.assertIn("unavailable",rows[0][1])

    def test_output_and_partial(self):
        row=self.add(report(("test","")))
        with self.assertRaises(ValueError):
            decode(row.meta,[["X"*(PAGE_CHARS+1),[],"",None]]*2)
        with self.assertRaises(ValueError):
            decode(row.meta,[])
        rows=[[SAMPLE,[],"",None],["",["render"],"",None]]
        with patch("medical_reports.extraction.run",return_value=rows):
            self.assertEqual(self.extract().json["extraction"],"partial")
        self.assertEqual(self.page(2).json["quality"],"failed")
        self.assertIsNone(self.page().json["ocr_confidence"])

    def test_limit_and_crash(self):
        with self.assertRaises(IntakeError) as exc:
            extraction.run(report(),"pdf",1,Event(),timeout=0)
        self.assertEqual(exc.exception.status,504)
        with self.assertRaises(IntakeError):
            extraction.run(b"broken","unsupported",1,Event())
        rows=extraction.run(report(("a"*21000,)*4),"pdf",4,Event())
        self.assertEqual(sum(len(r[0]) for r in rows),DOCUMENT_CHARS)
        self.assertTrue(all("truncated" in r[1] for r in rows))

    def test_rotation(self):
        data=photo("JPEG",rotate=True)
        with prepare(data,"jpeg",denoise=True) as im:
            self.assertEqual(im.size,(960,400))
            self.assertEqual(im.mode,"L")
        with self.assertRaises(Exception):
            prepare(b"bad","png")

    def test_ocr_quality(self):
        row=self.add()
        for changed in ("12", "5", "108", "2.5", ">0.5", "missing"):
            result=decode(row.meta,[[SAMPLE,["image"],changed,92]])[0]
            self.assertEqual(result.quality,"review_required")
            self.assertEqual(result.content.text,SAMPLE)
            self.assertEqual(result.alternate.text,changed)
            self.assertTrue(any("differ" in w for w in result.warnings))
        self.assertTrue(suspicious("a\ufffd"))
        metrics=compare([("1.2 0.5 10.8 -2.5 < µg/mL","12 5 108 2.5 >")])
        for name in ("decimals","negative","inequalities","units"):
            self.assertEqual(metrics[name][0],0)

    def test_render_and_resource_failure(self):
        self.add()
        with patch("medical_reports.extraction.run",side_effect=IntakeError(422,"Resource limit.")):
            self.assertEqual(self.extract().status_code,422)
        with patch("medical_reports.reading.English"), patch("medical_reports.reading.render",side_effect=OSError):
            result=reading.read(report(("",),(1,)),"pdf",1)
        self.assertIn("render",result[0][1])
        self.assertEqual(self.page().status_code,409)

    def test_worker_network_guard(self):
        from medical_reports.probe import local_only
        for event in ("socket.__new__", "socket.getaddrinfo", "socket.connect", "subprocess.Popen"):
            with self.assertRaises(PermissionError):
                local_only(event, ())

    def test_ocr_format_and_template_bounds(self):
        if not available():
            self.skipTest("Local English OCR unavailable")
        row = self.add(photo(),True)
        response = self.extract()
        self.assertEqual(response.json["state"],"review_required")
        page = self.page().json
        self.assertEqual(page["method"],"ocr")
        self.assertTrue(0 <= page["ocr_confidence"] <= 100)
        self.assertIn("1.2",page["text"])
        self.assertEqual(row.results[0].source.page_number,1)
