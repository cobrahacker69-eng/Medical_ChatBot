from unittest import TestCase
from tests import test_phase6d as lab
from medical_reports.education import INTERPRETATION_ENABLED, TOPICS
from medical_reports.reconstruction import suppress_grid


class Workspace(TestCase):
    def setUp(self):
        self.api = lab.LabAPI()
        self.api.setUp()
        self.addCleanup(self.api.doCleanups)
        self.url = lab.parent.API+"/comparison"

    def snapshot(self):
        response = self.api.c.get(self.url, headers=self.api.h)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        return response.json["items"]

    def confirm(self, key):
        self.assertFalse(self.snapshot())
        self.assertEqual(self.api.post("acknowledge", key, dict(page="1", compared=True)).status_code, 200)
        self.assertFalse(self.snapshot())
        self.assertEqual(self.api.post("confirm", key).status_code, 200)

    def test_scope(self):
        a = self.api
        key = a.prepare()[0]["id"]
        self.confirm(key)
        item, = self.snapshot()
        self.assertEqual(item["value"], "12.00")
        self.assertNotIn("source", item)
        client, h = a.login()
        self.assertFalse(client.get(self.url, headers=h).json["items"])
        a.post("correct", key, a.values)
        self.confirm(key)
        self.assertEqual(self.snapshot()[0]["value"], "13.00")
        a.row.deadline = 0
        self.assertFalse(self.snapshot())

    def test_distinct_reports_and_deletion(self):
        a = self.api
        first = a.prepare()[0]["id"]
        self.confirm(first)
        original = self.snapshot()[0]
        key = a.prepare("Hb 11.40 g/dL 10-16")[0]["id"]
        self.assertEqual(self.snapshot(), [original])
        self.assertEqual(a.post("acknowledge", key, dict(page="1", compared=True)).status_code, 200)
        self.assertEqual(a.post("confirm", key).status_code, 200)
        records = self.snapshot()
        self.assertEqual(len({r["report"] for r in records}), 2)
        self.assertEqual({r["value"] for r in records}, {"11.40", "12.00"})
        self.assertEqual(a.post("clear").status_code, 200)
        self.assertEqual(self.snapshot(), [original])

    def test_operator(self):
        self.confirm(self.api.prepare("Hb <12.00 g/dL 10-15 H")[0]["id"])
        self.assertFalse(self.snapshot())

    def test_gate(self):
        self.assertFalse(INTERPRETATION_ENABLED)
        self.assertEqual(len(TOPICS), 10)
        self.assertEqual(len({t[-1] for t in TOPICS}), 10)

    def test_grid(self):
        from PIL import Image, ImageDraw
        page = Image.new("L", (100,100), 255)
        pen = ImageDraw.Draw(page)
        for y in (3,50,97):
            pen.line((0,y,99,y), fill=0)
        pen.line((25,35,35,35), fill=0)
        self.assertFalse(suppress_grid(page))
        for x in (2,55,98):
            pen.line((x,0,x,99), fill=0)
        self.assertTrue(suppress_grid(page))
        self.assertEqual(page.getpixel((30,35)), 0)
