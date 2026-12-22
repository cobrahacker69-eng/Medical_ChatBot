from unittest import TestCase, skipUnless

from medical_reports.ocr import available
from medical_reports.reading import read
from medical_reports.reliability import review, validate, signals, UNITS
from tests.reading_fixtures import photo


class ReliabilityTests(TestCase):
    def test_units(self):
        for unit in UNITS:
            self.assertFalse(any("Missing unit" in s for s in signals("Alpha 1.20 "+unit)))
        for unit in ("", "Kg/mL", "mmu", "mg/d1", "×10⁸/L"):
            self.assertTrue(any("Missing unit" in s for s in signals("Alpha 1.20 "+unit)))

    def test_no_acceptance(self):
        for value in ("12","1.2","-0.8","0.8","108","1,000","1.000","1e-3","<5",">5","?",""):
            result = review(value,None)
            self.assertFalse(result["interpretation_allowed"])
            self.assertEqual(result["review_status"],"unresolved")

    def test_disagreements(self):
        for a,b in (("1.2","12"),("-0.8","0.8"),("<1",">1"),("1e2","1e3"),("0.5","5")):
            word = [1,1,1,1,0,0,1,1,98,a]
            detail = [[1,1],[word],[0,0,1,1],[1,1,"AA=="],b]
            result = review(a,validate(detail))
            self.assertTrue(any("Numeric disagreement" in s for s in result["issues"]))
            self.assertEqual(result["primary_line"],a)
            self.assertEqual(result["second_reading"],b)
            self.assertFalse(result["interpretation_allowed"])

    def test_bounds(self):
        for preview in ([441,1,"AA=="],[1,1,"AAAA"],[1,1,"invalid"]):
            with self.assertRaises(ValueError):
                validate([[1,1],[],[0,0,1,1],preview,""])

    @skipUnless(available(),"requires approved English runtime")
    def test_original_survives(self):
        row=read(photo("JPEG",small=True),"jpeg",1)[0]
        result=review(row[2],validate(row[4]))
        self.assertIn("-25",row[2])
        self.assertIn("-2.5",result["second_reading"])
        self.assertFalse(result["interpretation_allowed"])
