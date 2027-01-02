"""Literal token boundaries and source warnings. No inferred characters."""
import re

# A comma alone can denote either a decimal or grouping. Only decode grouping
# when a fractional dot supplies independent evidence of separator roles.
GROUPED = r"[0-9]{1,3}(?:,[0-9]{3}){1,6}\.[0-9]{1,16}"
PART = r"[+−-]?(?:[0-9]{1,24}(?:\.[0-9]{1,16})?|\.[0-9]{1,16})"
COMPOUND = re.compile(
    rf"(?:{PART}\s*(?:±|\+/-|/)\s*{PART}|[+−-]?[0-9]{{1,3}}(?:,[0-9]{{3}}){{1,6}})"
    r"(?=\s|$)"
)


def field_notes(value, unit):
    notes = {}
    if COMPOUND.fullmatch(value):
        notes["value"] = "Multiple values or ambiguous separators. Check every component separately."
    elif re.search(r"[Ee×^⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]", value) and re.search("[0-9]", value):
        notes["value"] = "Check the exponent, its sign and the decimal point."
    elif re.search(r"[<>≤≥−+.,-]", value) or value.isdecimal():
        notes["value"] = "Compare the sign, operator, separators and every zero."
    if re.search(r"[µμu]|^[pPnm]g/|[Il1]/|/[Il1]", unit):
        notes["unit"] = "Check the prefix and denominator. Similar letter shapes can change the unit."
    if re.search(r"[×*^³⁶⁹]|10", unit):
        notes["unit"] = "Check the multiplier, raised digits, prefix and denominator separately."
    return notes


def corroborate(fields, evidence, cells, number, unit):
    """Join OCR token gaps only with exact independent crop support.

    Preserve the original spaced reading in source, evidence and review UI.
    Require touching glyph boxes, never join two digit runs or insert symbols.
    """
    from dataclasses import replace
    for key in ("value", "unit"):
        check = evidence["fields"].get(key)
        if not check or check.get("inconclusive") or (check["score"] or 0) < 80:
            continue
        words = cells[key]
        if not 2 <= len(words) <= 5 or min(w[8] for w in words) < 70:
            continue
        if any(not 0 <= b[4]-a[4]-a[6] <= min(a[7], b[7])*.35
               or a[-1][-1].isdigit() and b[-1][0].isdigit()
               for a, b in zip(words, words[1:])):
            continue
        joined = "".join(w[-1] for w in words)
        if joined != check["alternative"] or len(joined)>96:
            continue
        if key == "value":
            if not number.fullmatch(joined) or not re.search(r"[.<>≤≥+−-]", joined):
                continue
        elif not unit(joined) or len(words) != 3 or words[1][-1] != "/":
            continue
        fields = replace(fields, **{key: joined})
        check["joined"] = True
        evidence["signals"].append(key+" spacing joined after crop agreement. Verify against the page.")
    return fields


def margin_ink(crop, left, top, height):
    """Detect unboxed foreground immediately before a token. Never name it."""
    if left < 4 or height < 5:
        return False
    low, high = crop.getextrema()
    if high-low < 20:
        return False
    with crop.crop((0, top, left-1, top+height)) as strip:
        # Require a light background and connected adjacent columns.
        if sum(strip.histogram()[int((high+low)/2):]) < .65*strip.width*height:
            return False
        from PIL import Image
        with strip.resize((strip.width, 1), Image.Resampling.BOX) as profile:
            runs = 0
            for x in range(strip.width):
                runs = runs+1 if profile.getpixel((x, 0)) < high-(high-low)*.055 else 0
                if runs >= 3:
                    return True
    return False
