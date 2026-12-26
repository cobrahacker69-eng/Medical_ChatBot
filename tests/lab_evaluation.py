"""Fictional held-out source rows. Aggregate evidence only."""
import ctypes as c
import json
from collections import Counter,defaultdict
from io import BytesIO
from pathlib import Path
from subprocess import Popen
from time import perf_counter
from unittest.mock import patch

from PIL import Image, ImageDraw
from medical_reports.labs import generate, FIELDS
from tests.ocr_lab_pages import verified_font
from tests.reading_fixtures import report
from tests.test_phase6d import LabAPI,URL

OUT=Path("docs/phase6/phase6d")
GROUPS=[
    [("HGB","13.70","g/dL","11-15","H"),("MCV","81","fL","74-94",""),("WBC","4.5","cells/µL","","")],
    [("Fasting glucose","<89","mg/dL","<98",""),("HbA1c","5.40","%","4-6",""),("LDL","102","mg/dL","<120","")],
    [("SGPT","27","U/L","2-40",""),("Albumin","4.20","g/dL","",""),("Urea","-2.8","mg/L","-4.0 to 1.0","L")],
    [("TSH","0.92","mIU/L","0.1-4.2",""),("Free T4","1.32","ng/mL","",""),("Vitamin D","2.8e-2","ng/mL","<80","")],
    [("Nitrite","Negative","","Negative",""),("Ketones","Trace","","Absent",""),("Blood","Not detected","","Negative","")],
    [("Novel marker","-0.45","µg/L","-1.0-0.0","*"),("Ferritin","005","","",""),("Iron",">42","µg/dL","20-90","High")],
]


def image(group):
    im=Image.new("RGB",(1260,300),"white")
    font=verified_font("arial.ttf",30,"".join("".join(row) for row in group))
    for i,row in enumerate(group):
        ImageDraw.Draw(im).text((36,32+80*i),"   ".join(s for s in row if s),font=font,fill="black")
    out=BytesIO()
    im.save(out,"PNG")
    return out.getvalue()


def compare(counter,truth,items):
    counter["candidates"]+=len(items)
    for index,row in enumerate(truth):
        target=dict(zip(FIELDS,row))
        item=items[index] if index<len(items) else None
        found=item["original"] if item else {}
        counter["rows"]+=1
        match=found.get("name")==row[0]
        counter["associated"]+=int(match and found.get("value")==row[1] and not item["association_uncertain"])
        counter["page"]+=int(bool(item and item["page"]==1))
        counter["complete"]+=int(bool(item and not item["association_uncertain"] and all(found[k]==v for k,v in target.items())))
        for key,expected in target.items():
            if not expected:
                if key in ("unit","interval"):
                    counter["absent_fields"]+=1
                    counter["absent_detected"]+=int(match and found[key]=="")
                continue
            metric="qualitative" if key=="value" and expected[0].isalpha() else key
            counter[metric+"_total"]+=1
            counter[metric+"_exact"]+=int(match and found.get(key)==expected)
        if item:
            counter["incorrect_acceptance"]+=int(item["interpretation_allowed"] or item["state"]=="user_confirmed")


def evaluate():
    times=defaultdict(list)
    counts=defaultdict(Counter)
    def timed(key,fn):
        start=perf_counter()
        result=fn()
        times[key].append(round((perf_counter()-start)*1000,3))
        return result

    class Worker(Popen):
        def __exit__(self,*args):
            class Memory(c.Structure):
                _fields_=[("size",c.c_ulong),("faults",c.c_ulong),("peak",c.c_size_t),("rest",c.c_size_t*7)]
            mem=Memory()
            mem.size=c.sizeof(mem)
            if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(int(self._handle)),c.byref(mem),mem.size):
                times["worker_peak_bytes"].append(mem.peak)
            return super().__exit__(*args)

    for mode in ("direct","ocr"):
        for group in GROUPS:
            case=LabAPI()
            try:
                case.setUp()
                body=image(group) if mode=="ocr" else report(("Report date: 2026-09-18\n"+"\n".join("|".join(row) for row in group),))
                row=case.add(body,mode=="ocr")
                case.rev=0
                with patch("subprocess.Popen",Worker):
                    assert timed(mode+"_extraction",case.extract).status_code==200
                timed(mode+"_parser",lambda:generate(row.results))
                items=timed(mode+"_generation",lambda:case.post("generate")).json["items"]
                compare(counts[mode],group,items)
                assert timed("get",lambda:case.c.get(URL,headers=case.headers)).status_code==200
                for item in items:
                    if item["state"]=="unresolved":
                        assert case.post("confirm",item["id"]).status_code==409
                        counts[mode]["blocked"]+=1
                source=("Zeta","-0.007","mg/L","-1.0-1.0","")
                fields=dict(zip(FIELDS,source),page="1",note="Fictional")
                added=case.post("manual",fields=fields).json["items"][-1]
                compare(counts["manual"],[source],[added])
                assert timed("correct",lambda:case.post("correct",added["id"],dict(zip(FIELDS,source),value="0.02"))).status_code==200
                assert case.post("confirm",added["id"]).json["items"][-1]["interpretation_allowed"] is False
                timed("delete",lambda:case.remove(case.key))
                assert row.labs is None
            finally:
                case.doCleanups()
    print(dict(counts))
    (OUT/"measurements.json").write_text(json.dumps(dict(metrics=counts,samples=times),indent=2)+"\n")


if __name__=="__main__":
    evaluate()
