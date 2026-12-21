"""Private immutable snapshots. Only Metadata.public() is a wire projection."""
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID

from .config import LIMITS
from .lifecycle import Failure, State, validate_transition


def require(ok):
    if not ok:
        raise ValueError("invalid_report_data")


def identifier(value):
    require(type(value) is UUID and value.version == 4)


def string(value):
    require(type(value) is str and bool(value.strip()) and "\x00" not in value)


def strings(values):
    require(type(values) is tuple)
    for value in values:
        string(value)


def number(value):
    require(type(value) is Decimal and value.is_finite())


def page(value, total=LIMITS.max_pages):
    require(type(total) is int and type(value) is int and 1 <= value <= total <= LIMITS.max_pages)


def timestamp(value):
    require(type(value) is datetime and value.utcoffset() is not None)
    return value.astimezone(timezone.utc)


class Review(Enum):
    NONE = "not_available"
    PENDING = "pending"
    UNCERTAIN = "uncertain"
    CONFIRMED = "user_confirmed"


@dataclass(frozen=True, slots=True, repr=False)
class Metadata:
    document_id: UUID
    binding: UUID
    size: int
    created: datetime
    expires: datetime
    kind: str | None = None
    pages: int | None = None
    state: State = State.RECEIVED
    failure: Failure | None = None

    def __post_init__(self):
        identifier(self.document_id)
        identifier(self.binding)
        require(self.binding != self.document_id)
        require(type(self.size) is int and 0 < self.size <= LIMITS.max_bytes)
        duration = timestamp(self.expires) - timestamp(self.created)
        require(0 < duration.total_seconds() <= LIMITS.ttl_seconds)
        require(type(self.state) is State)
        if self.kind is not None:
            require(type(self.kind) is str and self.kind in LIMITS.formats)
        if self.pages is not None:
            page(self.pages)
            require(self.kind == "pdf" or self.kind in ("jpeg", "png") and self.pages == 1)
        if self.state in (State.VALIDATED, State.EXTRACTING, State.REVIEW, State.READY):
            require(self.kind is not None and self.pages is not None)
        if self.state is State.FAILED:
            require(type(self.failure) is Failure)
        else:
            require(self.failure is None)

    @property
    def review(self):
        return {State.REVIEW: Review.PENDING, State.READY: Review.CONFIRMED}.get(self.state, Review.NONE)

    @property
    def extraction_available(self):
        return self.review is not Review.NONE

    @property
    def display_name(self):
        return "Report" + ("." + self.kind if self.kind else "")

    def transition(self, target: State, now: datetime, *, approved=False, failure=None):
        now = timestamp(now)
        require(now >= timestamp(self.created))
        if target is not State.DELETED:
            require((now >= timestamp(self.expires)) == (target is State.EXPIRED))
        validate_transition(self.state, target, approved=approved, failure=failure)
        return replace(self, state=target, failure=failure)

    def public(self, now: datetime):
        require(timestamp(self.created) <= timestamp(now) < timestamp(self.expires) and self.state not in
                (State.DELETED, State.EXPIRED, State.CANCELLED))
        return dict(id=str(self.document_id), filename=self.display_name, kind=self.kind,
                    size=self.size, pages=self.pages, created=self.created.isoformat(),
                    expires=self.expires.isoformat(), state=self.state.value,
                    extraction_available=self.extraction_available, review=self.review.value)


class Method(Enum):
    PDF = "pdf_text"
    OCR = "ocr"


@dataclass(frozen=True, slots=True, repr=False)
class Source:
    document_id: UUID
    page_number: int
    page_count: int
    method: Method
    location: str | None = None

    def __post_init__(self):
        identifier(self.document_id)
        page(self.page_number, self.page_count)
        require(type(self.method) is Method)
        if self.location is not None:
            string(self.location)


@dataclass(frozen=True, slots=True, repr=False)
class ExtractedText:
    source: Source
    text: str
    warnings: tuple[str, ...] = ()
    quality: Decimal | None = None

    def __post_init__(self):
        require(type(self.source) is Source)
        string(self.text)
        strings(self.warnings)
        if self.quality is not None:
            number(self.quality)
            require(0 <= self.quality <= 1)


@dataclass(frozen=True, slots=True, repr=False)
class Result:
    source: Source
    source_text: str
    name: str
    value: str | None
    test_id: str | None = None
    numeric: Decimal | None = None
    comparator: str | None = None
    unit: str | None = None
    normalized_unit: str | None = None
    interval: str | None = None
    lower: Decimal | None = None
    upper: Decimal | None = None
    qualitative_reference: str | None = None
    lab_flag: str | None = None
    review: Review = Review.PENDING
    corrected: bool = False

    def __post_init__(self):
        require(type(self.source) is Source)
        string(self.source_text)
        string(self.name)
        for item in (self.value, self.test_id, self.unit, self.normalized_unit, self.interval,
                     self.qualitative_reference, self.lab_flag, self.comparator):
            if item is not None:
                string(item)
        require(type(self.review) is Review and self.review is not Review.NONE)
        require(type(self.corrected) is bool)
        if self.value is None:
            require(self.numeric is None and self.review is Review.UNCERTAIN)
        if self.numeric is not None:
            number(self.numeric)
        if self.comparator is not None:
            require(self.numeric is not None and self.comparator in ("<", ">", "<=", ">=", "≤", "≥", "="))
        if self.normalized_unit is not None:
            require(self.unit is not None)
        for bound in (self.lower, self.upper):
            if bound is not None:
                number(bound)
                require(self.interval is not None)
        if self.lower is not None and self.upper is not None:
            require(self.lower <= self.upper)


@dataclass(frozen=True, slots=True, repr=False)
class Interpretation:
    original: Result
    explanation: str
    references: tuple[str, ...]
    limitations: tuple[str, ...]
    questions: tuple[str, ...] = ()
    correction: Result | None = None
    range_comparison: str | None = None

    def __post_init__(self):
        require(type(self.original) is Result and not self.original.corrected)
        if self.correction is not None:
            require(type(self.correction) is Result and self.correction.corrected)
            require(self.original.source == self.correction.source and
                    self.original.source_text == self.correction.source_text)
        selected = self.correction or self.original
        require(selected.review is Review.CONFIRMED)
        string(self.explanation)
        strings(self.references)
        strings(self.limitations)
        strings(self.questions)
        require(bool(self.references) and bool(self.limitations))
        if self.range_comparison is not None:
            string(self.range_comparison)
            if self.range_comparison in ("matches", "differs"):
                require(selected.qualitative_reference is not None and selected.numeric is None)
            else:
                require(self.range_comparison in ("below", "within", "above"))
                require(selected.numeric is not None and selected.comparator in (None, "="))
                require(selected.unit is not None)
                if self.range_comparison != "above":
                    require(selected.lower is not None)
                if self.range_comparison != "below":
                    require(selected.upper is not None)


class Compatibility(Enum):
    UNKNOWN = "unknown"
    INCOMPATIBLE = "incompatible"
    COMPATIBLE = "compatible"


@dataclass(frozen=True, slots=True, repr=False)
class Comparison:
    test_id: str
    first: Result
    second: Result
    dates: tuple[date | None, date | None]
    compatibility: Compatibility
    limitations: tuple[str, ...]
    normalized: tuple[Decimal, Decimal] | None = None
    common_unit: str | None = None
    absolute_change: Decimal | None = None
    percentage_change: Decimal | None = None

    def __post_init__(self):
        string(self.test_id)
        strings(self.limitations)
        require(bool(self.limitations))
        require(type(self.dates) is tuple and len(self.dates) == 2)
        require(all(d is None or type(d) is date for d in self.dates))
        require(type(self.compatibility) is Compatibility)
        for row in (self.first, self.second):
            require(type(row) is Result and row.test_id == self.test_id and row.review is Review.CONFIRMED)
        require(self.first.source.document_id != self.second.source.document_id)
        if self.compatibility is Compatibility.COMPATIBLE:
            require(self.first.unit is not None and self.second.unit is not None)
        if self.normalized is None:
            require(self.common_unit is self.absolute_change is self.percentage_change is None)
            return
        require(self.compatibility is Compatibility.COMPATIBLE)
        string(self.common_unit)
        require(type(self.normalized) is tuple and len(self.normalized) == 2)
        for row, value in zip((self.first, self.second), self.normalized):
            require(row.numeric is not None and row.unit is not None and row.comparator in (None, "="))
            number(value)
        if self.absolute_change is not None:
            number(self.absolute_change)
        if self.percentage_change is not None:
            require(self.normalized[0] != 0 and self.absolute_change is not None)
            number(self.percentage_change)
