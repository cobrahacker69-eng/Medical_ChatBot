"""Select a text source per page. Never silently merge PDF text and OCR."""
from .image_processing import prepare
from .reliability import inspect
from .ocr import English
from .pdf_text import read_pdf
from .quality import PAGE_CHARS, DOCUMENT_CHARS, suspicious
from .rendering import render


def cost_available(budget,image):
    return budget>18000 and image.width*image.height<=2400000


def read(body, kind, count):
    rows = read_pdf(body, count) if kind == "pdf" else [["", ["image"]]]
    remaining = DOCUMENT_CHARS - sum(len(text) for text, _ in rows)
    engine = None
    result = []
    checks_left=32
    detail_budget = 155000
    try:
        for index, (direct, flags) in enumerate(rows):
            recognized, confidence = "", None
            row = [direct, flags, recognized, confidence]
            result.append(row)
            needs_ocr = ("empty" not in flags and "truncated" not in flags and
                         (not direct.strip() or "image" in flags or "hidden" in flags or suspicious(direct)))
            if not needs_ocr:
                continue
            if remaining <= 0:
                flags.append("truncated")
                continue
            if engine is None:
                try:
                    engine = English()
                except (OSError, AttributeError):
                    engine = False
            if not engine:
                flags.append("unavailable")
                continue
            try:
                image = render(body, index) if kind == "pdf" else prepare(body, kind)
            except MemoryError:
                raise
            except Exception:
                flags.append("render" if kind == "pdf" else "preprocess")
                continue
            try:
                from .geometry import align
                from .reconstruction import orientation,classify
                capture=orientation(image,engine)
                capture["input_size"]=list(image.size)
                with image, align(image,capture) as image:
                    capture["width"],capture["height"]=image.size
                    text, score = engine.recognize(image)
                    classify(capture,engine.words,score,text)
                    if detail_budget > 0 and text.strip():
                        import json
                        try:
                            detail = inspect(engine, image, engine.words)
                            if detail and cost_available(detail_budget, image):
                                from .geometry import evidence
                                extra=evidence(engine,image,detail[1])
                                if capture["certain"] and not capture["clipped"] and checks_left:
                                    from .precision import verify
                                    checks=verify(engine,image,detail[1],capture["headerless"],checks_left)
                                    checks_left-=len(checks)
                                    if len(json.dumps(detail+[extra+[checks]]))<=detail_budget:
                                        extra.append(checks)
                                if len(json.dumps(detail+[extra]))<=detail_budget:
                                    detail.append(extra)
                            elif detail and capture["certain"] and not capture["clipped"] and checks_left:
                                from .precision import verify
                                checks=verify(engine,image,detail[1],capture["headerless"],checks_left)
                                checks_left-=len(checks)
                                if len(json.dumps(detail+[["",[],checks]]))<=detail_budget:
                                    detail.append(["",[],checks])
                            cost = len(json.dumps(detail).encode())
                            if detail and cost <= detail_budget:
                                row.append(detail)
                                detail_budget -= cost
                        except (ValueError, OSError, AttributeError):
                            pass
                if len(row)==4:
                    row.append(None)
                row.append(capture)
                limit = min(remaining, PAGE_CHARS-len(direct))
                if len(text) > limit:
                    flags.append("truncated")
                row[2] = text[:limit]
                row[3] = score
                remaining -= len(row[2])
                if not row[2].strip():
                    flags.append("unreadable")
            except MemoryError:
                raise
            except Exception:
                flags.append("ocr_failed")
        return result
    finally:
        if engine:
            engine.close()
