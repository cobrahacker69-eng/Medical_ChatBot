from unittest import TestCase
from medical_reports.spatial import tables
from medical_reports.labs import Result, Fields, HEAD, attach
from medical_reports.geometry import validate_extra


def band(y,*tokens):
    return [[1,1,1,1,x,y,12,12,75,text] for x,text in enumerate(tokens)
            if text for x in [x*100]]


class Geometry(TestCase):
    def test_blank(self):
        rows=tables(band(1,"Test","Result","Unit")+band(31,"RBC","","mg/L"),HEAD)
        self.assertEqual(rows[0][0]["value"],"")

    def test_dual(self):
        words=band(1,"Test","Unit","Result","Test","Unit","Result")
        words+=band(40,"A","mg/L","-3","B","%","<1")
        self.assertEqual([v["value"] for v,_,_ in tables(words,HEAD)],["-3","<1"])

    def test_invalid_preview(self):
        with self.assertRaises(ValueError):
            validate_extra(["",[[0,0,10,5,2,2,"AA=="]]],[10,5])

    def test_disagreement(self):
        r=Result(Fields("A","2","mg/L"),1,"A 2 mg/L","ocr","",False)
        words=band(1,"A","2","mg/L")
        attach(r,[[300,40],words,[0,0,300,40],[],"A 2.5 mg/L"],{"line":words})
        self.assertTrue(r.evidence["disagreements"])
        self.assertEqual(r.public()["state"],"unresolved")
        self.assertFalse(r.public()["interpretation_allowed"])
