from unittest import TestCase
from decimal import Decimal
from medical_reports.labs import Fields,Result,split_row
from medical_reports.precision import direction,layout,validate_checks
from medical_reports.units import candidate


def line(y,*parts):
    return [[1,1,1,i,20+i*180,y,60,20,90,v] for i,v in enumerate(parts) if v]


class Precision(TestCase):
    def test_signed_literals(self):
        for raw,value in [("−2.00","-2.00"),("≤.50","0.50"),("1.00","1.00"),
                          ("2.5 × 10⁶","2500000"),("-4.020e-5","-0.00004020")]:
            p=Fields("X",raw,"mg/L").parse()
            self.assertEqual(p["number"],Decimal(value))
            self.assertEqual(p["value"],raw)

    def test_units(self):
        for text in ("mg / dL","× 10³ / μL","µIU/mL","cells/mm³","seconds","mol/L","mm/hr"):
            self.assertIsNotNone(candidate(text))
        for text in ("Mg/dL","mg/dl","ug/L","x10³/µL","×10⁵/µL","g/d1"):
            self.assertIsNone(candidate(text))
        self.assertEqual(split_row("X 2 mg / dL 1-4",None)[0].unit,"mg / dL")

    def test_qualitative(self):
        for v in ("Not detected","Detected","Non-reactive","Reactive","Positive","Negative","Indeterminate","Inconclusive","Trace","Present","Absent"):
            p=Fields("X",v).parse()
            self.assertEqual(p["qualitative"],v)
            self.assertIsNone(p["number"])

    def test_reject_glyphs(self):
        for v in ("1O.5","~3.4","O.5","5..9","B5","1l","S"):
            self.assertTrue(Fields("X",v,"U/L").parse()["issues"])

    def test_direction(self):
        words=sum([line(30*i,name,"3","mg/L","1-8") for i,name in enumerate(("TSH","LDL","ALT"))],[])
        self.assertTrue(direction(words)[1])
        self.assertFalse(direction(words[:8])[1])
        self.assertFalse(direction(line(1,"foo","5","U/L")*3)[1])

    def test_orphan(self):
        words=line(1,"Test","Value","Unit")+line(40,"X","","g/L")+line(75,"","3")+line(115,"Y","","g/L")
        rows=layout(words,False)
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r[2] for r in rows))

    def test_validation(self):
        for item in [["value",[0,0,10,10],"a",101],["bad",[0,0,10,10],"ok",50],
                     ["unit",[0,0,100,20],"x",70]]:
            with self.assertRaises(ValueError):
                validate_checks([item],[20,20])

    def test_reference_description(self):
        f=Fields("X","1.00","U/L","Female 1-2, male 2-3")
        self.assertEqual(f.parse()["interval"],f.interval)
        self.assertIsNone(f.parse()["lower"])
        self.assertIsNone(Result(f,1,"X","ocr","",False).public()["confirmed_unit"])
