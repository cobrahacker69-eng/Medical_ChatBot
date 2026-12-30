"""Literal, position-sensitive scoring. No OCR library or clinical assumptions."""
from collections import Counter
from statistics import median
from math import ceil
import re
from tests.precision_data import OUT,json


def score(records):
    counts=Counter()
    def field(k,same):
        counts[k+"_n"]+=1
        counts[k]+=int(same)
    for d in records:
        counts["extra"]+=max(0,d["count"]-len(d["rows"]))
        counts["auto"]+=d["accepted"]
        if d["kind"]=="negative":
            counts["negative_controls"]+=1
            counts["negative_displayed"]+=int(bool(d["count"]))
        if d["kind"]=="rotated":
            counts["wrong_rotation"]+=int(d["count"]>0 and (d["angle"]+d["rotation"])%360!=0)
        for r in d["rows"]:
            counts["total"]+=1
            e,a=r["expected"],r["actual"]
            if a is None:
                counts["withheld"]+=1
                if d["kind"]!="negative":
                    counts["withheld_outside_negative"]+=1
                continue
            counts["displayed"]+=1
            counts[r["state"]]+=1
            value=e[1]
            wrong=bool(r["errors"])
            counts["complete"]+=int(not wrong)
            counts["wrong"]+=int(wrong)
            warning=bool(r["signals"] or r["issues"] or "layout" in r["errors"])
            field("flag_wrong" if wrong else "flag_right",warning)
            field("name",a[0]==e[0])
            field("association",a[:2]==e[:2] and "layout" not in r["errors"])
            if value:
                field("qual" if value[0].isalpha() else "number",value==a[1])
                if value.startswith("-"):
                    field("minus",a[1].startswith("-"))
                if value[0] in "<>":
                    field("operator",value[0]==a[1][:1])
                if "." in value:
                    field("decimal",a[1].count(".")==1 and a[1].find(".")==value.find("."))
                if "e-" in value:
                    field("scientific",value==a[1])
            if e[2]:
                field("unit",e[2]==a[2])
                if "µ" in e[2]:
                    field("micro_unit",e[2]==a[2])
                if re.search("[³⁶]",e[2]):
                    field("exponent",re.findall("[³⁶]",e[2])==re.findall("[³⁶]",a[2]))
                    field("exponent_unit",e[2]==a[2])
            if e[3]:
                field("interval",e[3]==a[3])
            if d["kind"]=="gaps":
                for i in (1,2):
                    if not e[i] and not (i==2 and value and value[0].isalpha()):
                        field("blank",not a[i])
            for k,c in r["checks"].items():
                i=["name","value","unit","interval","flag"].index(k)
                if c["different"]:
                    counts["conflicts"]+=1
                    counts["alternative_exact"]+=int(c["alternative"]==e[i])
                    counts["primary_exact"]+=int(a[i]==e[i])
    ms=sorted(x["ms"] for x in records)
    counts.update(median_ms=median(ms),p95_ms=ms[ceil(len(ms)*.95)-1],peak=max(d["peak"] for d in records))
    return dict(counts)


if __name__=="__main__":
    results={}
    for name in ("before","development","holdout","audit","audit_after"):
        path=OUT/(name+".json")
        if not path.exists():
            continue
        records=json.loads(path.read_bytes())
        if name.startswith("audit"):
            results[name+"_headerless"]=score(records[-6:])
            records=records[:-6]
        results[name]=score(records)
    (OUT/"summary.json").write_text(json.dumps(results,indent=2)+"\n")
    for k,v in results.items():
        print(k,*(v.get(x,0) for x in ("complete","displayed","total","extra","wrong_rotation","negative_displayed")))
