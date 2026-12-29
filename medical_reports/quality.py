"""Conservative page descriptions. Never infer lab facts from extracted strings."""
from dataclasses import dataclass
import re
import unicodedata

from .contracts import ExtractedText, Source, Method

PAGE_CHARS = 20000
DOCUMENT_CHARS = 60000
WIRE_BYTES = 512 * 1024
REVIEW = "Check numbers, decimal points, signs, units and row order against the original."


@dataclass(frozen=True, slots=True, repr=False)
class Page:
    source: Source
    quality: str
    warnings: tuple[str, ...]
    content: ExtractedText | None
    alternate: ExtractedText | None = None
    confidence: int | None = None

    detail: tuple | None = None
    capture: dict | None = None

    def public(self):
        return dict(capture=self.capture,document_id=str(self.source.document_id), page=self.source.page_number,
                    method="mixed" if self.alternate else self.source.method.value if self.content else None,
                    ocr_confidence=self.confidence,
                    characters=len(self.content.text) if self.content else 0,
                    quality=self.quality, warnings=self.warnings)


def suspicious(text):
    return ("\ufffd" in text or "(cid:" in text or any(
        unicodedata.category(c) in {"Co", "Cf", "Cc"} and c not in "\r\n\t" for c in text))


def assess(meta, index, item):
    direct, flags, recognized, score = item[:4]
    capture=item[5] if len(item)==6 else None
    text = direct if direct.strip() else recognized
    has_ocr = bool(recognized.strip())
    source = Source(meta.document_id, index, meta.pages,
                    Method.OCR if has_ocr and not direct.strip() else Method.PDF)
    notes = []
    for flag, message in {
            "failed": "Direct PDF reading failed.", "render": "Page rendering failed.",
            "preprocess": "Image preparation failed.", "ocr_failed": "OCR failed.",
            "unreadable": "OCR found no readable text.", "unavailable": "OCR required but unavailable."
    }.items():
        if flag in flags:
            notes.append(message)
    if "truncated" in flags:
        notes.append("Output limit reached. Some text is missing.")
    if has_ocr:
        notes.append("Printed English OCR can lose minus signs and confuse units such as µ and m. Confidence is not clinical accuracy.")
        if score is not None and score < 85:
            notes.append("Lower recognition confidence. Check every field.")
        if direct.strip() and direct != recognized:
            notes.append("PDF text and OCR differ. Compare both with the original.")
    if "hidden" in flags:
        notes.append("An invisible text layer may differ from the printed page.")
    if not text.strip():
        if "unavailable" in flags:
            status = "ocr_required"
        elif any(f in flags for f in ("render", "failed", "preprocess", "ocr_failed")):
            status = "failed"
        elif "empty" in flags:
            status = "blank"
            notes.append("No page content found.")
        else:
            status = "unreadable"
            notes.append("No readable text. Try a clearer source.")
        return Page(source, status, tuple(notes), None,capture=capture)
    if len(text.strip()) < 20:
        notes.append("Very little text detected.")
    if suspicious(text) or suspicious(recognized):
        notes.append("Unusual characters or damaged font mapping. Verify against the original.")
    if re.search(r"(?:\b\w\s+){6}", text):
        notes.append("Fragmented text. Check spacing and column order.")
    status = "partial" if set(flags) - {"image", "hidden"} else (
        "review_required" if notes else "text_extracted")
    warnings = tuple(notes+[REVIEW])
    alternate = None
    if has_ocr and direct.strip():
        other = Source(meta.document_id, index, meta.pages, Method.OCR)
        alternate = ExtractedText(other, recognized, warnings)
    return Page(source, status, warnings, ExtractedText(source, text, warnings), alternate, score, tuple(item[4]) if len(item)>=5 and item[4] else None,capture)


def decode(meta, rows):
    if type(rows) is not list or len(rows) != meta.pages:
        raise ValueError("missing_pages")
    pages = []
    total = 0
    for i, item in enumerate(rows, 1):
        if type(item) is not list or len(item) not in (4, 5, 6):
            raise ValueError("invalid_page")
        text, flags, recognized, score = item[:4]
        if len(item)==6:
            info=item[5]
            if (not isinstance(info,dict) or info.get("rotation") not in (0,90,180,270)
                    or type(info.get("certain")) is not bool or type(info.get("skew")) not in (float,int)
                    or not -5<=info["skew"]<=5 or not isinstance(info.get("warnings"),list)
                    or any(type(s)!=str for s in info["warnings"]) or len(str(info))>1800):
                raise ValueError("invalid_capture")
        if len(item)==5 or len(item)==6 and item[4] is not None:
            from .reliability import validate
            validate(item[4])
        if (type(text) is not str or type(recognized) is not str or len(text)+len(recognized) > PAGE_CHARS
                or type(flags) is not list or len(flags) > 10
                or (score is not None and (type(score) is not int or not 0 <= score <= 100))
                or not set(flags) <= {"failed", "image", "hidden", "empty", "truncated",
                                     "unavailable", "unreadable", "render", "preprocess", "ocr_failed"}):
            raise ValueError("invalid_page")
        total += len(text)+len(recognized)
        if total > DOCUMENT_CHARS:
            raise ValueError("output_limit")
        pages.append(assess(meta, i, item))
    return tuple(pages)
