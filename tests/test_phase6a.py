"""Fictional values only. No storage, providers or document bytes."""
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from unittest import TestCase
from uuid import uuid4

from medical_reports.config import LIMITS, Policy
from medical_reports.contracts import (
    Comparison, Compatibility, ExtractedText, Interpretation, Metadata, Method, Result, Review, Source,
)
from medical_reports.lifecycle import Failure, State, error_response, validate_transition


class Foundation(TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.doc = Metadata(uuid4(), uuid4(), 128, self.now, self.now + timedelta(minutes=8))
        self.source = Source(self.doc.document_id, 1, 2, Method.PDF)
        self.row = Result(self.source, "Example X -2.5 u", "Example X", "-2.5", "x",
                          D("-2.5"), unit="u", review=Review.CONFIRMED)

    def invalid(self, obj, *cases):
        for changes in cases:
            with self.subTest(fields=list(changes)), self.assertRaises(ValueError):
                replace(obj, **changes)

    def test_disabled(self):
        for flag in ("permanent_storage", "processing", "external_processing"):
            self.assertIs(getattr(LIMITS, flag), False)
            with self.assertRaises(ValueError):
                Policy(**{flag: True})
        self.invalid(LIMITS, dict(max_side=True), dict(max_pages=11), dict(concurrency=0),
                     dict(formats=("exe",)), dict(ttl_seconds=-1))

    def test_metadata(self):
        wire = self.doc.public(self.now)
        self.assertIsNone(wire["kind"])
        self.assertEqual(wire["filename"], "Report")
        self.assertNotIn(str(self.doc.binding), json.dumps(wire))
        self.assertNotIn("/", json.dumps(wire))
        self.assertNotIn("\\", json.dumps(wire))
        self.invalid(self.doc, dict(document_id="bad"), dict(binding=self.doc.document_id),
                     dict(kind="../private.pdf"), dict(size=True), dict(size=0),
                     dict(size=LIMITS.max_bytes+1), dict(created=self.now.replace(tzinfo=None)),
                     dict(expires=self.now), dict(expires=self.now+timedelta(hours=1)),
                     dict(kind="png", pages=2), dict(state=State.READY), dict(state=State.FAILED))

    def test_review(self):
        doc = self.doc.transition(State.VALIDATING, self.now)
        doc = replace(doc, kind="pdf", pages=2)
        for target in (State.VALIDATED, State.EXTRACTING, State.REVIEW):
            doc = doc.transition(target, self.now)
        self.assertTrue(doc.extraction_available)
        self.assertEqual(doc.review, Review.PENDING)
        with self.assertRaises(ValueError):
            doc.transition(State.READY, self.now)
        ready = doc.transition(State.READY, self.now, approved=True)
        self.assertEqual(ready.public(self.now)["filename"], "Report.pdf")
        self.assertEqual(ready.review, Review.CONFIRMED)

    def test_every_edge(self):
        chain = [State.RECEIVED, State.VALIDATING, State.VALIDATED, State.EXTRACTING,
                 State.REVIEW, State.READY]
        edges = set(zip(chain, chain[1:]))
        edges.update((s, State.DELETED) for s in State if s != State.DELETED)
        edges.update((s, State.EXPIRED) for s in chain)
        edges.update((s, t) for s in chain[:-1] for t in (State.FAILED, State.CANCELLED))
        for s in State:
            for t in State:
                options = dict(approved=t is State.READY, failure=Failure.TIMEOUT if t is State.FAILED else None)
                with self.subTest(current=s, target=t):
                    if (s, t) in edges:
                        validate_transition(s, t, **options)
                    else:
                        with self.assertRaises(ValueError):
                            validate_transition(s, t, **options)

    def test_expiry(self):
        expiry = self.doc.expires
        with self.assertRaises(ValueError):
            self.doc.transition(State.VALIDATING, expiry)
        with self.assertRaises(ValueError):
            self.doc.transition(State.EXPIRED, self.now)
        expired = self.doc.transition(State.EXPIRED, expiry)
        deleted = expired.transition(State.DELETED, expiry)
        for doc in (self.doc, expired, deleted):
            with self.assertRaises(ValueError):
                doc.public(expiry)

    def test_redaction(self):
        private = "private-example/path"
        self.assertEqual(error_response(private), {"error": "unavailable"})
        with self.assertRaises(ValueError) as exc:
            self.doc.transition(State.FAILED, self.now, failure=private)
        self.assertNotIn(private, str(exc.exception))
        failed = self.doc.transition(State.FAILED, self.now, failure=Failure.EXTRACTION)
        self.assertFalse(failed.extraction_available)
        self.assertEqual(error_response(failed.failure), {"error": "extraction_failed"})

    def test_provenance(self):
        self.invalid(self.source, dict(page_number=0), dict(page_number=3),
                     dict(page_count=11), dict(page_number=True), dict(method="guess"))
        block = ExtractedText(replace(self.source, method=Method.OCR), "Example X", ("unclear",))
        self.assertIsNone(block.quality)
        self.assertNotIn("Example X", repr(block))
        self.invalid(block, dict(text=" "), dict(warnings=["bad"]), dict(quality=D("1.1")),
                     dict(quality=D("NaN")))

    def test_unknown_and_qualitative(self):
        unknown = Result(self.source, "Example Y ?", "Example Y", None, review=Review.UNCERTAIN)
        self.assertIsNone(unknown.unit)
        self.assertIsNone(unknown.interval)
        self.invalid(unknown, dict(numeric=D(0)), dict(review=Review.CONFIRMED),
                     dict(normalized_unit="u"), dict(value=""), dict(comparator="<"))
        for word in ("positive", "negative", "trace"):
            row = replace(unknown, value=word, qualitative_reference="negative")
            self.assertIsNone(row.numeric)

    def test_decimal(self):
        row = replace(self.row, value="<-2.5", comparator="<", interval="-3 to 1",
                      lower=D(-3), upper=D(1), lab_flag="L")
        self.assertEqual(row.numeric, D("-2.5"))
        self.invalid(row, dict(lower=D(2)), dict(interval=None), dict(numeric=D("Infinity")),
                     dict(numeric=1.0), dict(comparator="~"))

    def test_layers(self):
        correction = replace(self.row, corrected=True, value="2", numeric=D(2))
        view = Interpretation(self.row, "Example explanation", ("fixture-id",), ("Example only",),
                              correction=correction)
        self.invalid(view, dict(range_comparison="above"), dict(references=()),
                     dict(correction=replace(correction, source_text="other")),
                     dict(original=correction))

    def test_reference_requirements(self):
        row = replace(self.row, interval="-4 to 3", lower=D(-4), upper=D(3))
        view = Interpretation(row, "Example", ("fixture",), ("Synthetic",), range_comparison="within")
        self.invalid(view, dict(original=replace(row, lower=None)), dict(original=replace(row, unit=None)),
                     dict(original=replace(row, comparator="<")), dict(range_comparison="matches"))

    def test_unknown_units(self):
        second = replace(self.row, unit=None, source=replace(self.source, document_id=uuid4()))
        pair = Comparison("x", self.row, second, (None, None), Compatibility.UNKNOWN, ("Unit absent",))
        self.invalid(pair, dict(compatibility=Compatibility.COMPATIBLE), dict(absolute_change=D(0)))

    def test_comparison(self):
        second = replace(self.row, source=replace(self.source, document_id=uuid4()))
        pair = Comparison("x", self.row, second, (None, None), Compatibility.COMPATIBLE,
                          ("Dates unknown",), (D("-2.5"), D("-2.5")), "u", D(0))
        self.invalid(pair, dict(second=self.row), dict(compatibility=Compatibility.UNKNOWN),
                     dict(second=replace(second, comparator="<")), dict(test_id="other"),
                     dict(normalized=(D(0), D(1)), percentage_change=D(1)))
