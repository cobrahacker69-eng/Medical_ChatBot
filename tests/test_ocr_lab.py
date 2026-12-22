"""No optional imports or production data needed for the evaluator contracts."""
from collections import Counter
from unittest import TestCase

from tests.ocr_lab_compare import group, score
from tests.ocr_lab_pages import rows_for, reference


class LabChecks(TestCase):
    def test_raw_is_not_an_association(self):
        rows = rows_for(0)
        source = reference(rows)
        stats = Counter()
        score(stats, rows, source, source.splitlines()[::-1])
        self.assertEqual(stats["numeric_raw"], 3)
        self.assertEqual(stats["numeric_position"], 1)
        # The third synthetic row has no source interval.
        self.assertEqual(rows[2][3], "")
        self.assertEqual(stats["missing_or_unaligned"], 5)

    def test_no_fabricated_boxes(self):
        self.assertEqual(group(["1.5"], []), [])
        boxes = [[[x,y],[x+5,y],[x+5,y+8],[x,y+8]] for x,y in [(5,30),(10,0),(0,1)]]
        self.assertEqual(group(["C","B","A"], boxes), ["A B","C"])

    def test_no_typography_repair(self):
        for altered in ("mg/L", "μg/L", "µg/dL", "µg/l", "g/L"):
            stats = Counter()
            line = "A 080 "+altered+" 0-2"
            score(stats, [("A","-0.80","µg/L","0-2")], line, [line])
            self.assertEqual(stats["units_raw"], 0)
            self.assertEqual(stats["numeric_raw"], 0)
            self.assertEqual(stats["negative_symbol"], 0)
            self.assertEqual(stats["wrong_present"], 2)

    def test_repeated_tokens_count_once(self):
        stats = Counter()
        score(stats, [("A","1","%",""),("B","1","%","")], "A 1 %", ["A 1 %"])
        self.assertEqual(stats["units_raw"], 1)
        self.assertEqual(stats["numeric_raw"], 1)
        self.assertEqual(stats["expected"], 4)
