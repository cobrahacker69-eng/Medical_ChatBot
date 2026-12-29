from unittest import TestCase
from concurrent.futures import ThreadPoolExecutor
from tests import test_phase6d as base
from tests.reconstruction_data import raster,make
from medical_reports.labs import FIELDS
from medical_reports.store import IntakeError
from medical_reports.lab_review import apply


class SourceReview(TestCase):
    def setUp(self):
        self.t=t=base.LabAPI()
        self.addCleanup(t.doCleanups)
        t.setUp()
        self.ack=dict(page="1",compared=True)

    def test_unchanged_ocr(self):
        t=self.t
        t.add(raster(next(make())),True)
        self.assertEqual(t.extract().status_code,200)
        t.rev=0
        row=next(r for r in t.post("generate").json["items"] if r["can_acknowledge"])
        key=row["id"]
        self.assertEqual(t.post("confirm",key).status_code,409)
        fields={k:row["original"][k] for k in FIELDS}
        self.assertEqual(t.post("correct",key,fields).status_code,200)
        self.assertEqual(t.post("confirm",key).status_code,409)
        self.assertEqual(t.post("acknowledge",key,self.ack).status_code,200)
        self.assertEqual(t.post("confirm",key).status_code,200)
        self.assertEqual(t.post("correct",key,dict(fields,value="1.25")).status_code,200)
        self.assertEqual(t.post("confirm",key).status_code,409)

    def test_binding(self):
        t=self.t
        a,b,c=t.prepare()
        key=a["id"]
        for page in ("2","",1):
            self.assertEqual(t.post("acknowledge",key,dict(page=page,compared=True)).status_code,409)
        self.assertEqual(t.post("acknowledge",key,dict(self.ack,compared=False)).status_code,409)
        for item in (b,c):
            self.assertEqual(t.post("acknowledge",item["id"],self.ack).status_code,409)
        client,h=t.login()
        self.assertEqual(client.post(base.URL,headers={**h,"X-Document":t.key},
            json=dict(action="acknowledge",revision=t.rev,id=key,fields=self.ack)).status_code,404)
        self.assertEqual(t.post("acknowledge",key,self.ack).status_code,200)
        self.assertEqual(t.post("acknowledge",key,self.ack).status_code,409)
        t.rev-=1
        self.assertEqual(t.post("confirm",key).status_code,409)
        t.rev+=1
        self.assertEqual(t.post("clear").status_code,200)
        t.post("generate")
        self.assertEqual(t.post("confirm",key).status_code,404)

    def test_expired(self):
        t=self.t
        key=t.prepare()[0]["id"]
        t.row.deadline=0
        self.assertEqual(t.post("acknowledge",key,self.ack).status_code,410)
        self.assertEqual(t.post("confirm",key).status_code,404)

    def test_serialization(self):
        t=self.t
        key=t.prepare()[0]["id"]
        def attempt(_):
            with t.vault.sessions.lock:
                try:
                    apply(t.row,dict(action="acknowledge",id=key,revision=t.rev,fields=self.ack))
                except IntakeError as err:
                    return err.status
                return 200
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(attempt,range(2))),[200,409])

    def test_mapping(self):
        from medical_reports.reconstruction import source_point
        from math import radians,cos,sin
        for cardinal in range(0,360,90):
            for skew in (-3,0,2.5):
                a=radians(cardinal+skew)
                info=dict(input_size=(700,300),rotation=cardinal,skew=skew,width=800,height=800)
                for dx,dy in ((0,0),(230,-110),(-280,80)):
                    u,v=source_point(info,400+dx*cos(a)+dy*sin(a),400-dx*sin(a)+dy*cos(a))
                    self.assertAlmostEqual(u,.5+dx/700)
                    self.assertAlmostEqual(v,.5+dy/300)

    def test_preview(self):
        t=self.t
        t.prepare()
        url=base.URL.replace("/labs","/preview")
        headers={**t.headers,"X-View":"source","X-Page":"1"}
        response=t.c.get(url,headers=headers)
        self.assertEqual(response.mimetype,"image/png")
        self.assertIn("no-store",response.headers["Cache-Control"])
        t.remove(t.key)
        self.assertEqual(t.c.get(url,headers=headers).status_code,404)
