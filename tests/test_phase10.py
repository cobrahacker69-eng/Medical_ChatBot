from decimal import Decimal
from unittest import TestCase
from PIL import Image, ImageDraw

from medical_reports.labs import Fields, Result, split_row, NUMBER, HEAD
from medical_reports.spatial import tables
from medical_reports.transcription import corroborate, margin_ink
from medical_reports.units import candidate
from tests.test_phase6d2b import line


class TranscriptionTests(TestCase):
    def test_grouping(self):
        f = Fields("X", "≤12,340.050", "kg").parse()
        self.assertEqual((f["number"], f["operator"]), (Decimal("12340.050"), "≤"))
        self.assertEqual(f["value"], "≤12,340.050")
        for s in ("1,000", "12,34.0", "1.2e3 × 10⁴", "1.000,25"):
            self.assertIsNone(Fields("X", s, "kg").parse()["number"])

    def test_explicit_power(self):
        self.assertEqual(Fields("X", "2.50 × 10^−2", "g").parse()["number"], Decimal(".025"))
        self.assertEqual(candidate("10^3/μL"), "10³/µL")
        for u in ("10*3/µL", "10³/uL", "103/µL", "kg/l", "ug/L"):
            self.assertIsNone(candidate(u))

    def test_composite(self):
        for value in ("2.5 ± 0.2", "5 +/- 1", "90 / 54", "1,000"):
            f = split_row("X "+value+" mg/L 1-8", None)[0]
            self.assertEqual((f.value, f.unit, f.interval), (value, "mg/L", "1-8"))
            self.assertFalse(Result(f, 1, "", "ocr", "", False).public()["can_acknowledge"])

    def test_native_columns(self):
        header = split_row("Test  Result  Unit  Range", None)[1]
        f = split_row("X  2.00 ± 0.01  mg/dL  1-3", header)[0]
        self.assertEqual(f.value, "2.00 ± 0.01")
        self.assertIsNone(f.parse()["number"])

    def test_detached_range(self):
        words = (line(0, "Test", "Value", "Unit", "Range")+line(40, "ALT", "3", "U/L")
                 +line(80, "", "", "", "2-4")+line(120, "ALT", "4", "U/L"))
        rows = tables(words, HEAD)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(uncertain and not fields["interval"] for fields, _, uncertain in rows))

    def test_ink(self):
        image = Image.new("L", (70, 40), 255)
        self.assertFalse(margin_ink(image, 20, 5, 20))
        ImageDraw.Draw(image).rectangle((3, 14, 15, 16), fill=0)
        self.assertTrue(margin_ink(image, 20, 5, 20))

    def test_join_requires_evidence(self):
        for parts, alt, score, expected in [
            (("-", "0.40"), "-0.40", 90, "-0.40"),
            (("-", "0.40"), "0.40", 95, "- 0.40"),
            (("-", "0.40"), "-0.40", 30, "- 0.40"),
            (("12", "3.45"), "123.45", 99, "12 3.45")]:
            words = line(20, *parts)
            words[1][4] = 82
            evidence = dict(fields={"value": dict(alternative=alt, score=score)}, signals=[])
            f = Fields("X", " ".join(parts), "mg/L")
            new = corroborate(f, evidence, {"value": words}, NUMBER, candidate)
            self.assertEqual(new.value, expected)
            self.assertEqual(f.value, " ".join(parts))
            public = Result(new, 1, "", "ocr", "", False).public()
            self.assertFalse(public["interpretation_allowed"])
            self.assertNotEqual(public["state"], "user_confirmed")
