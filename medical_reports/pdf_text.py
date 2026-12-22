"""Only invoked inside the resource-limited reading worker."""
from io import BytesIO

from .quality import DOCUMENT_CHARS, PAGE_CHARS


def read_pdf(data, count):
    from pypdf import PdfReader
    reader = PdfReader(BytesIO(data), strict=True)
    if reader.is_encrypted or not 1 <= count <= 10 or len(reader.pages) != count:
        raise ValueError("invalid_document")
    remaining = DOCUMENT_CHARS
    rows = []
    for index in range(count):
        flags = set()

        def visit(op, operands, *_):
            if op in (b"Do", b"INLINE IMAGE", b"BI"):
                flags.add("image")
            if op == b"Tr" and operands and operands[0] in (3, 7):
                flags.add("hidden")

        try:
            page = reader.pages[index]
            if "/Contents" not in page:
                flags.add("empty")
            text = page.extract_text(visitor_operand_before=visit)
            if not text and not flags:
                stream = page.get_contents()
                if stream is None or not stream.operations:
                    flags.add("empty")
            limit = min(remaining, PAGE_CHARS)
            if len(text) > limit:
                text = text[:limit]
                flags.add("truncated")
            # A NUL or lone surrogate cannot be represented in our raw text contract.
            if "\x00" in text:
                raise ValueError("invalid_mapping")
            text.encode("utf-8")
            remaining -= len(text)
            rows.append([text, sorted(flags)])
        except MemoryError:
            raise
        except Exception:
            rows.append(["", ["failed"]])
    return rows
