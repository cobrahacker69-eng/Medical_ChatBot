"""Generated only. Use an unused label for every run."""
import io
import json
import sys
from pathlib import Path
from time import perf_counter
from hashlib import sha256

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from tests.reading_fixtures import report

OUT = Path("docs/phase10")
HEADER = ["Test", "Value", "Unit", "Range", "Flag"]
DEV = [
    ["Albumin", "-2.80", "mg/L", "-4.0-0", ""],
    ["WBC", "0.006", "µg/L", "<2", ""],
    ["ALT", ">15.02", "IU/L", "8-12", "H"],
    ["Iron", "10.30", "µmol/L", "4-14", ""],
    ["PLT", "4.0", "10^3/L", "2-8", ""],
]
FINAL = [
    ["Glucose", "<0.030", "mmol/L", "0.2-2", "L"],
    ["Ferritin", "-7.01", "µg/mL", "-8.2-0", ""],
    ["Ferritin", "1.42E-3", "ng/mL", "<3", ""],
    ["Sodium", "012.60", "mEq/L", "10-17", ""],
    ["RBC", "5.91", "×10³/µL", "3-7", ""],
    ["Calcium", "12,345.00", "mg/dL", "2-6", "H"],
]


def page(rows, font, size, kind):
    im = Image.new("L", (1320, 525), 239 if kind == "dim" else 255)
    face = ImageFont.truetype(font, size)
    pen = ImageDraw.Draw(im)
    for i, row in enumerate([HEADER]+rows):
        if not i and kind == "headerless":
            continue
        for x, text in zip((42, 372, 700, 968, 1210), row):
            pen.text((x, 23+66*i), text, font=face, fill=201 if kind == "dim" else 0)
    if kind == "photo":
        return im.transform(im.size, Image.Transform.PERSPECTIVE,
                            (1, .025, -6, -.018, 1, 7, .00002, -.00001),
                            Image.Resampling.BICUBIC, fillcolor=255)
    if kind == "rotated":
        return im.transpose(Image.Transpose.ROTATE_90)
    if kind == "blur":
        return im.filter(ImageFilter.GaussianBlur(4))
    return im


def compare():
    from medical_reports.ocr import English
    engine = English()
    result = {}
    try:
        for font, size, kind in (("arial.ttf", 21, "plain"), ("times.ttf", 33, "dim"),
                                 ("arial.ttf", 29, "photo"), ("times.ttf", 26, "plain")):
            im = page(DEV, font, size, kind)
            for key, variant, mode in (
                    ("original", im, 6), ("columns", im, 4), ("sparse", im, 11),
                    ("contrast", ImageOps.autocontrast(im), 6),
                    ("binary", im.point(lambda p: 255 if p > sum(im.getextrema())/2 else 0), 6),
                    ("smooth", im.filter(ImageFilter.GaussianBlur(.55)), 6),
                    ("large", im.resize((1980, 788), Image.Resampling.LANCZOS), 6),
                    ("small", im.resize((1056, 420), Image.Resampling.LANCZOS), 6),
                    ("crop", im, 7)):
                start = perf_counter()
                fields = [r[i] for r in DEV for i in (1, 2)]
                if mode == 7:
                    hit = [engine.recognize(im.crop((x, y, x+246, y+63)), 7)[0].strip() == s
                           for y, r in zip(range(87, 418, 66), DEV)
                           for x, s in zip((360, 688), r[1:3])]
                else:
                    tokens = engine.recognize(variant, mode)[0].split()
                    hit = [s in tokens for s in fields]
                result.setdefault(key, []).append([sum(hit[::2]), sum(hit[1::2]),
                                                   round(1000*(perf_counter()-start))])
    finally:
        engine.close()
    return result


def evaluate():
    from tests.precision_eval import measure
    from tests.precision_summary import score
    records = []
    for i, kind in enumerate(("native", "scan", "dim", "rotated", "headerless", "photo", "plain", "blur")):
        im = page(FINAL, "calibri.ttf" if i % 2 else "georgia.ttf", 27+i%3, kind)
        buf = io.BytesIO()
        ext = "jpeg" if kind == "photo" else "png"
        im.save(buf, format=ext)
        body = buf.getvalue()
        if kind == "native":
            body = report(("\n".join("|".join(r) for r in [HEADER]+FINAL),))
            ext = "pdf"
        if kind == "scan":
            buf = io.BytesIO()
            im.save(buf, format="jpeg")
            from unittest.mock import patch
            with patch("tests.reading_fixtures.photo", return_value=buf.getvalue()):
                body = report(("",), images=(1,))
            ext = "pdf"
        start = perf_counter()
        rec = measure(dict(id=i, kind=kind, rows=FINAL, angle=90 if kind == "rotated" else 0), body, ext)
        rec.update(sha=sha256(body).hexdigest(), total_ms=round(1000*(perf_counter()-start)))
        records.append(rec)
    return dict(metrics=score(records), records=records)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    tag = sys.argv[1]
    assert tag in ("before", "after", "variants", "holdout")
    if tag == "holdout":
        from tests import final_matrix
        final_matrix.OUT = OUT
        (OUT/"digest.txt").write_bytes((final_matrix.FROZEN.parent/"digest.txt").read_bytes())
        final_matrix.evaluate(tag)
    else:
        results = compare() if tag == "variants" else evaluate()
        print(results.get("metrics", results))
        (OUT/(tag+".json")).write_text(json.dumps(results, indent=2)+"\n")
