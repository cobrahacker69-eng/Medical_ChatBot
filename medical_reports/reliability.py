"""Review signals only. No inferred units, values or row assignments."""
import re
from base64 import b64decode, b64encode

UNITS = frozenset(("mEq/L µIU/mL ×10⁶/µL mg/dL g/dL mg/L g/L mmol/L µmol/L µg/dL µg/L ng/mL pg/mL IU/L "
                   "U/L mIU/L mIU/mL fL pg cells/µL ×10³/µL ×10⁹/L ×10¹²/L % µg/mL mm²").split())
NUMBER = re.compile(r"[<>≤≥]?[+\-−]?(?:\d+(?:[.,]\d+)*|[.,]\d+)(?:[eE][+-]?\d+)?%?")


def signals(text):
    issues = set()
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if "?" in line or "---" in line:
            issues.add("Unreadable or missing value.")
        if not any(c.isdecimal() for c in line):
            continue
        if len(parts) >= 3:
            issues.add("Table alignment uncertain. Check each row.")
        if not any(t.replace("μ", "µ") in UNITS or t.endswith("%") for t in parts):
            issues.add("Missing unit or unrecognized unit. Compare the source.")
        if any("," in t or re.search(r"\d[OoIl]|[OoIl]\d|[.,]{2}|[<>]{2}", t)
               for t in parts):
            issues.add("Suspicious numeric token or ambiguous separator.")
        issues.add("Uncertain measurement. Verify digits, decimal, sign and comparison.")
    return sorted(issues)


def tokens(s):
    return [t for t in s.split() if any(c.isdecimal() for c in t) or t in "<>≤≥+-−"]


def inspect(engine, image, words):
    """One targeted line only. Coordinates refer to the prepared image."""
    if not words:
        return None
    lines = {}
    for w in words:
        lines.setdefault(tuple(w[:3]), []).append(w)
    def priority(line):
        text = " ".join(w[-1] for w in line)
        return (bool(tokens(text)), any(t.startswith("-") for t in tokens(text)), any("Missing unit" in x for x in signals(text)),
                -min(w[-2] for w in line))
    group = max(lines.values(), key=priority)
    # A signed integer can hide a lost point even at high confidence.
    signed = next((w for w in group if re.fullmatch(r"[-−]\d+", w[-1])), None)
    if signed:
        group = [signed]
    pad = 9 if signed else 4
    left = max(0, min(w[4] for w in group)-pad)
    top = max(0, min(w[5] for w in group)-pad)
    right = min(image.width, max(w[4]+w[6] for w in group)+pad)
    bottom = min(image.height, max(w[5]+w[7] for w in group)+pad)
    if not 0 < bottom-top <= 160 or right <= left:
        return None
    box = [left, top, right, bottom]
    with image.crop(box) as crop:
        crop.thumbnail((440, 48))
        preview = [*crop.size, b64encode(crop.tobytes()).decode("ascii")]
    secondary = ""
    if tokens(" ".join(w[-1] for w in group)):
        with image.crop(box) as crop:
            scale = min(2, 2600/crop.width)
            with crop.resize((round(crop.width*scale), round(crop.height*scale))) as enlarged:
                secondary = engine.recognize(enlarged, mode=7)[0][:512]
    return [list(image.size), words, box, preview, secondary]


def validate(detail):
    if len(detail)==6:
        from .geometry import validate_extra
        validate_extra(detail[5],detail[0])
    elif len(detail)!=5:
        raise ValueError("invalid_review")
    size, words, box, preview, secondary = detail[:5]
    width, height = size
    x, y, r, b = box
    pw, ph, data = preview
    if (not all(type(n) is int for n in (*size,*box,pw,ph))
            or not (0 <= x < r <= width <= 2600 and 0 <= y < b <= height <= 2600)
            or not (1 <= pw <= 440 and 1 <= ph <= 48)
            or not isinstance(data,str) or len(b64decode(data,validate=True)) != pw*ph
            or not isinstance(secondary,str) or len(secondary)>512
            or type(words) is not list or not 1 <= len(words) <= 100):
        raise ValueError("invalid_review")
    for w in words:
        if (type(w) is not list or len(w)!=10 or not isinstance(w[9],str) or len(w[9])>80
                or any(type(v) is not int or not 0 <= v <= 100000 for v in w[:8])
                or w[4]+w[6]>width or w[5]+w[7]>height
                or type(w[8]) not in (int,float) or not 0 <= w[8] <= 100):
            raise ValueError("invalid_position")
    return detail


def review(text, detail):
    notes = signals(text)
    result = dict(interpretation_allowed=False, review_status="unresolved", issues=notes)
    if detail:
        size, words, box, preview, secondary = detail[:5]
        x,y,r,b = box
        line = " ".join(w[-1] for w in words if x <= w[4] and w[4]+w[6]<=r
                        and y <= w[5] and w[5]+w[7]<=b)
        if any(w[8]<80 for w in words):
            notes.append("Low-confidence OCR words. Check highlighted text.")
        if len(words)==100:
            notes.append("Partial word positions. Check the full page.")
        if secondary and line.split()!=secondary.split():
            notes.append("Conflicting recognition. Compare both readings with the source.")
            if tokens(line)!=tokens(secondary):
                notes.append("Numeric disagreement. Check signs, decimals and row boundaries.")
        result.update(raster=size, words=words, region=box, preview=preview,
                      primary_line=line, second_reading=secondary)
    return result
