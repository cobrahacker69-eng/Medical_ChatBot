"""Keep each US label together. Never merge safety sections across products."""
import re
from xml.etree import ElementTree as ET

from providers import SPL, UUID, Unavailable, fetch


def values(data, field):
    items = data.get(field)
    if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
        return []
    return list(dict.fromkeys(x.strip() for x in items if x.strip()))


def daily_link(row, generic):
    """Match the versioned SPL document, not just a name shared by many strengths."""
    set_id, doc_id = row.get("set_id"), row.get("id")
    if not all(isinstance(x, str) and re.fullmatch(UUID, x) for x in (set_id, doc_id)):
        return None
    try:
        raw = fetch(SPL + set_id + ".xml", limit=2097152)
        if re.search(br"<!DOCTYPE|<!ENTITY|\x00", raw, re.I):
            return None
        root = ET.fromstring(raw.decode("utf-8"))
        if (root.find("./{*}id").get("root") != doc_id
                or root.find("./{*}setId").get("root") != set_id
                or root.find("./{*}versionNumber").get("value") != str(row.get("version"))):
            return None
        title = " ".join(" ".join(root.find("./{*}title").itertext()).split())
        if not re.search(r"\b" + re.escape(generic) + r"\b", title, re.I):
            return None
        return "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=" + set_id
    except (Unavailable, TimeoutError, ET.ParseError, AttributeError, ValueError):
        return None


SECTIONS = {
    "General uses": ("indications_and_usage",),
    "Boxed warning": ("boxed_warning",),
    "Warnings": ("warnings", "warnings_and_cautions", "precautions"),
    "When not to use": ("contraindications", "do_not_use"),
    "Pregnancy and nursing": ("pregnancy_or_breast_feeding", "pregnancy", "nursing_mothers", "lactation"),
}


def extract_label(rows, name):
    if not isinstance(rows, list):
        return None
    matches = []
    for row in rows:
        meta = row.get("openfda") if isinstance(row, dict) else None
        if not isinstance(meta, dict) or [s.casefold() for s in values(meta, "generic_name")] != [name]:
            continue
        if len(values(meta, "substance_name")) > 1:
            continue
        matches.append(row)
    if not matches:
        return None
    # Prefer a complete, explicitly identified example. Do not infer the user's product.
    row = max(matches, key=lambda r: (bool(values(r, "active_ingredient")), bool(values(r, "purpose"))))
    meta = row["openfda"]
    fields = {
        "Brand": values(meta, "brand_name"),
        "Drug class": values(meta, "pharm_class_epc") or values(meta, "pharm_class_moa"),
        "Active ingredient": values(row, "active_ingredient") or values(meta, "substance_name"),
        "Route": values(meta, "route"),
        "Labeler": values(meta, "manufacturer_name"),
    }
    sections = {}
    for title, keys in SECTIONS.items():
        lines = list(dict.fromkeys(line for key in keys for line in values(row, key)))
        if lines:
            sections[title] = "\n\n".join(lines)
    purpose = re.sub(r"^purposes?\s+", "", " ".join(values(row, "purpose")), flags=re.I)
    if not purpose and len(sections.get("General uses", "")) <= 340:
        purpose = sections.pop("General uses", "")
    if len(purpose) > 340:
        sections["Purpose"] = purpose
        purpose = ""
    version = str(row.get("version", ""))
    return dict(generic=name, fields={k: " · ".join(v) for k, v in fields.items() if v},
                purpose=purpose, sections=sections, daily=daily_link(row, name),
                version=version if version.isdigit() else "", matches=len(matches))
