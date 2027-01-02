"""Literal transcription only. Never derive ranges or infer test meaning."""
from .education import INTERPRETATION_ENABLED
from dataclasses import dataclass, asdict
from decimal import Decimal
import re
from uuid import uuid4
from .transcription import COMPOUND, GROUPED, field_notes
from .units import UNITS, candidate, describe

LIMIT = 80
FIELDS = ("name","value","unit","interval","flag")
ALIASES = {}
for group in (
    "Hemoglobin|Haemoglobin|Hb|HGB","Red blood cell count|RBC","White blood cell count|WBC",
    "Platelet count|PLT","Hematocrit|Haematocrit|HCT","Cholesterol","Fasting blood glucose|Fasting glucose|FBG",
    "Random blood glucose|Random glucose|RBG","Postprandial glucose|PP glucose",
    "Total cholesterol","HDL cholesterol|HDL","LDL cholesterol|LDL","VLDL cholesterol|VLDL",
    "ALT|SGPT","AST|SGOT","Blood urea nitrogen|BUN","Free T3|FT3","Free T4|FT4",
    "Total T3","Total T4","Total bilirubin","Direct bilirubin","Total protein",
    "Vitamin D","Vitamin B12","Specific gravity","Leukocyte esterase",
    *"MCV MCH MCHC RDW HbA1c Triglycerides ALP GGT Albumin Creatinine Urea eGFR Sodium Potassium Chloride TSH T3 T4 Calcium Iron Ferritin pH Glucose Protein Ketones Blood Nitrite".split(),
):
    for alias in group.split("|"):
        ALIASES[alias.casefold()] = group.split("|")[0]
for cell in "Neutrophils Lymphocytes Eosinophils Basophils Monocytes".split():
    for label in (cell+" %","Absolute "+cell,cell+" percentage"):
        ALIASES[label.casefold()] = label

QUAL = r"(?:positive|negative|reactive|non[- ]reactive|not detected|detected|present|absent|trace|indeterminate|inconclusive)"
NUM = r"[+−-]?(?:[0-9]{1,24}(?:\.[0-9]{1,16})?|\.[0-9]{1,16})(?:[Ee][+-]?[0-9]{1,3})?"
OP = r"(?:<=|>=|[<>≤≥])"
NUMBER = re.compile(rf"({OP})?\s*([+−-]?{GROUPED}|{NUM})(?:\s*×\s*10([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]{{1,3}}|\^[+−-]?[0-9]{{1,3}})(?!/))?(%)?")
RANGE = re.compile(rf"({NUM})\s*(?:–|-|to)\s*({NUM})|({OP})\s*({NUM})",re.I)
FLAG = re.compile(r"H|L|High|Low|Abnormal|Critical|\*{1,3}",re.I)
HEAD = {"test":"name","test name":"name","analyte":"name","result":"value","value":"value",
        "units":"unit","unit":"unit","range":"interval","reference":"interval",
        "reference range":"interval","reference interval":"interval","flag":"flag"}


def decimal(s):
    return Decimal(s.replace("−","-"))


@dataclass(frozen=True,slots=True)
class Fields:
    name: str
    value: str = ""
    unit: str = ""
    interval: str = ""
    flag: str = ""

    def parse(self):
        issues=[]
        if not self.name or not any(c.isalpha() for c in self.name):
            issues.append("Missing test name")
        n=NUMBER.fullmatch(self.value)
        q=self.value if re.fullmatch(QUAL,self.value,re.I) else None
        number=lower=upper=operator=None
        unit=candidate(self.unit) or self.unit
        if n and n[3] and "e" in n[2].lower():
            n = None  # Two different exponent conventions on one literal.
        if n:
            operator=n[1]
            number=decimal(n[2].replace(",", ""))
            if n[3]:
                power=int(n[3].removeprefix("^").replace("−","-").translate(str.maketrans("⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹","-+0123456789")))
                sign,digits,exp=number.as_tuple()
                number=Decimal((sign,digits,exp+power))
            if n[4]:
                if unit and unit!="%":
                    issues.append("Conflicting percentage unit")
                unit="%"
        elif not q:
            issues.append("Missing or ambiguous value")
        if unit and unit not in UNITS:
            issues.append("Unknown unit")
        if not unit and not q and self.name.casefold() not in ("ph","specific gravity"):
            issues.append("Missing unit")
        ref=RANGE.fullmatch(self.interval.replace("−", "-"))
        if ref:
            if ref[1]:
                lower,upper=decimal(ref[1]),decimal(ref[2])
                if lower>upper:
                    issues.append("Ambiguous interval order")
            elif ref[3][0] in "<≤":
                upper=decimal(ref[4])
            else:
                lower=decimal(ref[4])
        elif self.interval and not re.fullmatch(QUAL,self.interval,re.I):
            # Labelled descriptions are opaque source strings, never numeric bounds.
            if not re.match(r"(?i)^(?:age|adult|child|male|female|men|women|lab|see|reference)\b",self.interval):
                issues.append("Unrecognized interval")
        if self.flag and not FLAG.fullmatch(self.flag):
            issues.append("Ambiguous flag")
        return dict(**asdict(self),review_notes=field_notes(self.value,self.unit),unit_metadata=describe(self.unit),canonical=ALIASES.get(self.name.casefold()),number=number,
                    operator=operator,qualitative=q,normalized_unit=unit if unit in UNITS else None,
                    lower=lower,upper=upper,issues=issues)


def split_row(line,header):
    cells=[v.strip() for v in re.split(r"[|\t]",line)]
    if len(cells)==1 and re.search(r" {2,}",line):
        columns=re.split(r" {2,}",line)
        keys=[HEAD.get(v.casefold()) for v in columns]
        if "name" in keys and "value" in keys:
            return None,keys,False
        if header and len(columns)==len(header) and "value" in header:
            return split_row("|".join(columns),header)
    if len(cells)>1:
        keys=[HEAD.get(v.casefold()) for v in cells]
        if "name" in keys and "value" in keys:
            return None,keys,False
        if not header and len(cells)==2 and re.fullmatch(r"\d{4}-\d\d-\d\d",cells[1]):
            return None,header,False
        layout=header or FIELDS
        uncertain=(len(cells)!=len(layout) if header else not 2<=len(cells)<=5)
        uncertain |= None in layout or len(set(layout))!=len(layout)
        values={}
        for key,cell in zip(layout,cells):
            if key and key not in values:
                values[key]=cell
        return Fields(**{"name":"",**values}),header,uncertain
    if re.fullmatch(r"(?i)test(?: name)?\s+(?:value|result).*",line):
        return None,[None],False
    match=re.search(rf"(?i)(?<=\s)(?:{QUAL}(?=\s|$)|{OP}?\s*[+−-]?[0-9.]|[-?]{{1,3}}(?=\s|$))",line)
    if not match:
        return None,header,False
    name=line[:match.start()].strip(" :")
    if not name or not name[0].isalpha():
        return None,header,False
    rest=line[match.start():].strip()
    val=re.match(rf"(?i)(?:{QUAL}|{NUMBER.pattern})(?=\s|$)",rest)
    val=COMPOUND.match(rest) or val
    value=val[0] if val else rest.split()[0]
    tail=rest[len(value):].strip()
    flag=tail.split()[-1] if tail and FLAG.fullmatch(tail.split()[-1]) else ""
    if flag:
        tail=tail[:-len(flag)].strip()
    unit=""
    if tail and not RANGE.fullmatch(tail) and not re.fullmatch(QUAL,tail,re.I):
        parts=tail.split()
        stop=next((i for i in range(min(len(parts),6),0,-1)
                   if candidate(" ".join(parts[:i]))),1)
        unit=" ".join(parts[:stop])
        tail=" ".join(parts[stop:])
    ambiguous=bool((header and header!=list(FIELDS[:4])) or not val or re.search(r"\d",unit) and unit not in UNITS
                   or tail and not RANGE.fullmatch(tail) and not re.fullmatch(QUAL,tail,re.I))
    return Fields(name,value,unit,tail,flag),header,ambiguous


@dataclass(slots=True,repr=False)
class Result:
    original: Fields
    page: int | None
    source: str
    method: str
    date: str
    ambiguous: bool
    boxes: tuple = ()
    correction: Fields | None = None
    state: str = "review_required"
    note: str = ""
    evidence: dict | None = None
    acknowledged_revision: int | None = None

    def public(self):
        parsed=(self.correction or self.original).parse()
        issues=parsed["issues"]
        if self.method=="ocr" and self.acknowledged_revision is None:
            issues.append("Compare every field with the original and explicitly acknowledge this row.")
        if self.ambiguous:
            issues.append("Ambiguous row association. Reject and enter separately.")
        state=self.state
        if issues and state!="rejected":
            state="unresolved"
        return dict(original=self.original.parse(),current=parsed,corrected=self.correction is not None,
                    source=self.source,page=self.page,method=self.method,date=self.date,
                    engine={"ocr":"Tesseract","manual":"User","pdf_text":"pypdf"}[self.method],
                    boxes=self.boxes,evidence=self.evidence,association_uncertain=self.ambiguous,note=self.note,
                    confirmed_unit=parsed["unit"] if state=="user_confirmed" else None,
                    state=state,acknowledged_revision=self.acknowledged_revision,
                    can_acknowledge=not self.ambiguous and not (self.correction or self.original).parse()["issues"]
                    and self.acknowledged_revision is None and state!="rejected",interpretation_allowed=INTERPRETATION_ENABLED)


def attach(item,detail,cells):
    group=[w for tokens in cells.values() for w in tokens]
    confidence={key:min((round(w[8],1) for w in tokens),default=None)
                for key,tokens in cells.items()}
    crop=None
    alternatives=[]
    if detail:
        if len(detail)>5:
            second,crops=detail[5][:2]
            hits=[v[4:] for v in crops if group and all(
                v[0]<=w[4] and v[1]<=w[5] and w[4]+w[6]<=v[2] and w[5]+w[7]<=v[3]
                for w in group)]
            if len(hits)==1:
                crop=hits[0]
            name=item.original.name.casefold()
            alternatives=[s[:320] for s in second.splitlines()
                          if name and s.casefold().startswith(name+" ")][:2]
        x,y,r,b=detail[2]
        if detail[4] and any(x<=w[4]<r and y<=w[5]<b for w in group):
            alternatives.append(detail[4].strip())
    literal=" ".join(w[-1] for w in group)
    differences=[s for s in alternatives if s.split()!=literal.split()]
    from .precision import compare
    checks,signals=compare(cells,detail)
    item.evidence=dict(fields=checks,signals=signals,confidence=confidence,preview=crop,disagreements=differences,
                       columns={k:[w[4:8] for w in v] for k,v in cells.items()})
    return item


def generate(pages):
    items={}
    partial=False
    for page in pages:
        for content in (page.content,page.alternate):
            if not content:
                continue
            method=content.source.method.value
            if method=="ocr" and (not page.capture or not page.capture["certain"] or page.capture["clipped"]):
                partial=True
                continue
            header=None
            date=""
            pending=""
            words={}
            if method=="ocr" and page.detail:
                from .precision import layout
                spatial=layout(page.detail[1],page.capture.get("headerless",False))
                if spatial:
                    partial |= len(page.detail[1])==100
                    from .reconstruction import source_point
                    for values,cells,uncertain in spatial:
                        if len(items)>=LIMIT:
                            return items,True
                        fields=Fields(**values)
                        group=[w for tokens in cells.values() for w in tokens]
                        raw=" ".join(w[-1] for w in sorted(group,key=lambda w:w[4]))
                        uncertain |= any(len(v)>96 for v in values.values())
                        item=Result(fields,content.source.page_number,raw,method,date,uncertain,
                                    tuple(w[4:8] for w in group))
                        attach(item,page.detail,cells)
                        from .transcription import corroborate
                        if not uncertain:
                            item.original = corroborate(fields, item.evidence, cells, NUMBER, candidate)
                        if not uncertain:
                            item.evidence["source_polygons"]=[
                                [source_point(page.capture,x+dx,y+dy) for dx,dy in ((0,0),(w,0),(w,h),(0,h))]
                                for x,y,w,h in item.boxes]
                        items[uuid4().hex]=item
                    continue
                partial=True
                continue
            if method=="ocr":
                partial=True
                continue
            history=False
            for raw in content.text.splitlines():
                wrapped=False
                if len(raw)>320:
                    pending=""
                    partial=True
                    continue
                line=raw.strip()
                if not line:
                    header=None
                    pending=""
                    continue
                stamp=re.fullmatch(r"(?i)(?:report\s+)?date\s*:?\s*([0-9./-]{6,12})",line)
                if stamp:
                    pending=""
                    date=stamp[1]
                    continue
                if pending:
                    joined=pending+" "+line
                    # Never silently attach a wrapped fragment to a different assay.
                    if any(joined.casefold().startswith(k+" ") or joined.casefold().startswith(k+"|")
                           for k in ALIASES if k.startswith(pending.casefold()+" ")):
                        raw=pending+"\n"+raw
                        line=joined
                        wrapped=True
                    pending=""
                if len(line)<=40 and any(k.startswith(line.casefold()+" ") for k in ALIASES):
                    pending=line
                    partial=True
                    continue
                if re.search(r"(?i)\b(test|analyte)\b.*\b(result|value|previous|prior)\b",line):
                    history=bool(re.search(r"(?i)\b(previous|prior|historical|history)\b",line))
                fields,header,ambiguous=split_row(line,header)
                ambiguous |= wrapped or history
                if fields is None:
                    continue
                if len(items)>=LIMIT:
                    return items,True
                matches=[group for group in words.values() if [w[-1] for w in group]==line.split()]
                boxes=tuple(w[4:8] for w in matches[0]) if len(matches)==1 else ()
                ambiguous |= len(matches)>1 or any(len(v)>96 for v in asdict(fields).values())
                item=Result(fields,content.source.page_number,raw,method,date,ambiguous,boxes)
                if method=="ocr":
                    attach(item,page.detail,{"line":matches[0] if len(matches)==1 else []})
                items[uuid4().hex]=item
    return items,partial
