"""Bounded fit check before comparative scoring. Stop on the first failure."""
from tests.ocr_lab_compare import packet
from tests.ocr_lab_job import launch,OUT
from tests.ocr_lab_pages import corrected,scan
import json
import sys


def probe(engine):
    with corrected() as source:
        image=packet(source)
        with scan(source) as pdf:
            rendered=packet(pdf)
    data={}
    report=OUT/(engine+"-probe.json")
    for key,body in (("single",image),("warm",image*3),("scan",rendered)):
        info,rows=launch(engine,b"L"+body)
        info["recognition_ms"]=[r[-1] for r in rows]
        info["nonempty"]=sum(bool(r[0].strip()) for r in rows)
        data[key]=info
        report.write_text(json.dumps(data,indent=2)+"\n")
        print(key,info,flush=True)
        if (info["status"]!="completed" or not info.get("socket_blocked")
                or info["nonempty"]!=(3 if key=="warm" else 1)
                or info["processes"]!=1 or info["active_after"]):
            raise SystemExit("Gate failed. No additional worker launched.")
    data["cancel_ms"]=launch(engine,b"L",cancel=True)
    report.write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":
    probe(sys.argv[1])
