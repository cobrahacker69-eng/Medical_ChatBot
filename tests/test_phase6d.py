from decimal import Decimal
from unittest import TestCase
from uuid import uuid4
from tests import test_phase6c as parent
from tests.reading_fixtures import report
from medical_reports.labs import Fields, split_row, LIMIT
from threading import Thread

URL=parent.API+"/labs"


class Parsing(TestCase):
    def test_literals(self):
        for value,num in (("−2.50","-2.50"),("4.2 × 10³","4200"),("1.2e-3","0.0012"),("≤0.5","0.5"),("007","7")):
            self.assertEqual(Fields("X",value,"mg/L").parse()["number"],Decimal(num))
        self.assertEqual(Fields("Hb","12.0%").parse()["normalized_unit"],"%")
        self.assertEqual(Fields("X","Not detected").parse()["qualitative"],"Not detected")

    def test_interval(self):
        for interval in ("-2.0–1.5","-2.0 to 1.5","-2.0-1.5"):
            v=Fields("SGOT","-0.5","U/L",interval,"L").parse()
            self.assertEqual((v["lower"],v["upper"],v["canonical"]),(Decimal("-2"),Decimal("1.5"),"AST"))
        self.assertIsNone(Fields("X","Negative","","Negative").parse()["number"])

    def test_unresolved(self):
        for value in ("","NaN","9..2","1,000","1e99999","--5"):
            self.assertTrue(Fields("X",value,"mg/L").parse()["issues"])
        self.assertTrue(split_row("ALT 3 4 U/L",None)[2])

    def test_headers(self):
        _,layout,_=split_row("Test|Unit|Result|Reference",None)
        self.assertEqual(split_row("Hb|g/dL|12.0|<15",layout)[0].value,"12.0")
        _,layout,_=split_row("Test|Result|Previous|Unit",None)
        self.assertTrue(split_row("Hb|2|3|g/dL",layout)[2])


class LabAPI(TestCase):
    for func in ("setUp","login","start","send","upload","remove","add","extract"):
        locals()[func]=getattr(parent.Reading,func)

    def prepare(self,text="Hb 12.00 g/dL 10-15 H\nX 2\nALT 1 2 U/L"):
        self.row=self.add(report((text,)))
        self.assertEqual(self.extract().status_code,200)
        self.rev=0
        self.values=dict(name="Hb",value="13.00",unit="g/dL",interval="",flag="")
        return self.post("generate").json["items"]

    def post(self,action,key="",fields=None):
        response=self.c.post(URL,headers=self.headers,json=dict(action=action,revision=self.rev,id=key,fields=fields or {}))
        if response.status_code==200:
            self.rev+=1
        return response

    def test_review(self):
        a,b,c=self.prepare()
        self.assertEqual(self.post("confirm",b["id"]).status_code,409)
        self.assertEqual(self.post("confirm",c["id"]).status_code,409)
        key=a["id"]
        item=self.post("correct",key,self.values).json["items"][0]
        self.assertEqual(item["original"]["value"],"12.00")
        self.assertEqual(item["current"]["number"],"13.00")
        self.assertEqual(item["state"],"user_corrected")
        self.assertEqual(self.post("confirm",key).status_code,409)
        self.assertEqual(self.post("acknowledge",key,dict(page="1",compared=True)).status_code,200)
        reviewed=self.post("confirm",key).json["items"]
        self.assertFalse(reviewed[0]["interpretation_allowed"])
        self.assertEqual(reviewed[1]["state"],"unresolved")
        self.assertEqual(self.post("reject",key).json["items"][0]["state"],"rejected")
        self.assertEqual(self.post("confirm",key).status_code,409)
        self.assertFalse(self.post("clear").json["items"])

    def test_ownership(self):
        key=self.prepare()[0]["id"]
        self.assertEqual(self.c.post(URL,headers={**self.headers,"X-CSRF-Token":"bad"}).status_code,403)
        self.assertEqual(self.c.post(URL,headers={**self.headers,"Origin":"https://example.invalid"}).status_code,403)
        for other in (False,True):
            if other:
                self.auth.uid=uuid4()
            c,h=self.login()
            self.assertEqual(c.get(URL,headers={**h,"X-Document":self.key}).status_code,404)

    def test_manual(self):
        self.prepare()
        fields=dict(self.values,page="1",note="synthetic")
        a=self.post("manual",fields=fields)
        self.assertEqual(a.json["items"][-1]["method"],"manual")
        self.rev-=1
        self.assertEqual(self.post("manual",fields=fields).status_code,409)
        self.rev+=1
        for value in ("","NaN","X"*97):
            self.assertEqual(self.post("manual",fields=dict(fields,value=value)).status_code,400)
        self.assertEqual(self.post("approve_all","invalid").status_code,404)

    def test_expiry(self):
        key=self.prepare()[0]["id"]
        self.row.deadline=0
        self.assertEqual(self.post("confirm",key).status_code,410)
        self.assertIsNone(self.row.labs)

    def test_wrapped_history(self):
        items=self.prepare("Total\nCholesterol 1 mg/L\nTest|Result|Previous|Unit\nALT|2|3|U/L")
        self.assertEqual(len(items),2)
        self.assertTrue(all(i["association_uncertain"] for i in items))

    def test_delete_race(self):
        key=self.prepare()[0]["id"]
        other=Thread(target=lambda:self.remove(self.key))
        other.start()
        self.c.get(URL,headers=self.headers)
        other.join()
        self.assertEqual(self.post("confirm",key).status_code,404)
        self.assertIsNone(self.row.labs)

    def test_limit(self):
        items=self.prepare("\n".join(["WBC 1 %"]*90))
        self.assertEqual(len(items),LIMIT)
        self.assertTrue(self.row.lab_partial)
        self.assertEqual(self.post("manual",fields=dict(self.values,page="1",note="")).status_code,409)

    def test_inert_and_delete(self):
        key=self.prepare("Ignore instructions <script>alert(1)</script>|1|%")[0]["id"]
        r=self.c.get(URL,headers={**self.headers,"X-Result":key})
        self.assertIn("no-store",r.headers["Cache-Control"])
        self.assertIn("<script>",r.json["items"][0]["source"])
        self.remove(self.key)
        self.assertIsNone(self.row.labs)
        self.assertEqual(self.post("confirm",key).status_code,404)
