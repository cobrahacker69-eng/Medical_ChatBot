"""Local printed vocabulary. Case is significant. No conversions or code inference."""
import re

UNITS=frozenset((
    "mg g kg ng µg mL L 10³/L 10⁶/L 10⁹/L 10¹²/L 10³/µL 10⁶/µL cells/L "
    "mEq/L µIU/mL ×10⁶/µL mg/dL g/dL mg/L g/L mmol/L µmol/L µg/dL µg/L ng/mL pg/mL IU/L "
    "U/L mIU/L mIU/mL fL pg cells/µL ×10³/µL ×10⁹/L ×10¹²/L % µg/mL mm² "
    "mol/L cells/mm³ mm/hr seconds °C °F"
).split())


def candidate(raw):
    token=re.sub(r"\s*([/×])\s*",r"\1",raw.strip().replace("μ","µ"))
    # Require a visible caret and an exact exponent. Never infer a lost
    # superscript, a prefix or a sign from an OCR lookalike.
    explicit = re.fullmatch(r"(×?)10\s*\^\s*(3|6|9|12)/(.+)", token)
    if explicit:
        power = explicit[2].translate(str.maketrans("12369", "¹²³⁶⁹"))
        token = explicit[1]+"10"+power+"/"+explicit[3]
    return token if token in UNITS else None


def describe(raw):
    token=candidate(raw)
    return dict(printed=raw,candidate=token,
                status="missing" if not raw else "unknown" if not token else
                "literal" if token==raw else "typography",
                numerator=token.partition("/")[0] if token else None,
                denominator=token.partition("/")[2] or None if token else None)
