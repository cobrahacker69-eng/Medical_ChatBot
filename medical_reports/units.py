"""Local printed vocabulary. Case is significant. No conversions or code inference."""
import re

UNITS=frozenset((
    "mEq/L µIU/mL ×10⁶/µL mg/dL g/dL mg/L g/L mmol/L µmol/L µg/dL µg/L ng/mL pg/mL IU/L "
    "U/L mIU/L mIU/mL fL pg cells/µL ×10³/µL ×10⁹/L ×10¹²/L % µg/mL mm² "
    "mol/L cells/mm³ mm/hr seconds °C °F"
).split())


def candidate(raw):
    token=re.sub(r"\s*([/×])\s*",r"\1",raw.strip().replace("μ","µ"))
    return token if token in UNITS else None


def describe(raw):
    token=candidate(raw)
    return dict(printed=raw,candidate=token,
                status="missing" if not raw else "unknown" if not token else
                "literal" if token==raw else "typography",
                numerator=token.partition("/")[0] if token else None,
                denominator=token.partition("/")[2] or None if token else None)
