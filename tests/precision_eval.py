"""Only generated fixtures. Never accept external files or real documents."""
import json,sys
from pathlib import Path
from hashlib import sha256
from tests.ocr_matrix import Worker,LabAPI,patch,perf_counter,FIELDS
from tests import reconstruction_data as old
from tests.lab_evaluation import GROUPS,image

OUT=Path("docs/phase6/phase6d2b")


def measure(d,data,ext):
    t=LabAPI()
    t.setUp()
    try:
        r=t.upload(data,"Synthetic."+ext,"application/pdf" if ext=="pdf" else "image/"+ext)
        assert r.status_code==201
        t.key=r.json["id"]
        t.headers={**t.h,"X-Document":t.key}
        t.rev=0
        Worker.peak=0
        start=perf_counter()
        with patch("subprocess.Popen",Worker):
            assert t.extract().status_code==200
        items=t.post("generate").json["items"]
        elapsed=round(1000*(perf_counter()-start))
        capture=t.vault.records[t.key].results[0].capture
        rows=[]
        for i,target in enumerate(d["rows"]):
            item=items[i] if i<len(items) else {}
            fields=item.get("original",{})
            actual=[fields.get(k) for k in FIELDS]
            errors=[k for k,x,y in zip(FIELDS,actual,target) if x!=y]
            if item.get("association_uncertain"):
                errors.append("layout")
            evidence=item.get("evidence") or {}
            rows.append(dict(expected=target,actual=actual if item else None,errors=errors,
                             state=item.get("state","withheld"),signals=evidence.get("signals",[]),
                             checks=evidence.get("fields",{}),issues=fields.get("issues",[])))
        return dict(id=d["id"],kind=d["kind"],angle=d.get("angle",0),ms=elapsed,peak=Worker.peak,
                    rotation=capture and capture["rotation"],count=len(items),rows=rows,
                    accepted=sum(i["interpretation_allowed"] or i["state"]=="user_confirmed" for i in items))
    finally:
        t.doCleanups()


def cases(mode):
    if mode.startswith("audit"):
        for d in json.loads((old.OUT/"frozen.json").read_bytes())[24:]:
            data=old.raster(d)
            assert sha256(data).hexdigest()==d["sha"]
            yield d,data,"png"
        for i,g in enumerate(GROUPS):
            yield dict(id=i,kind="historical",rows=g),image(g),"png"
    else:
        from tests.precision_data import documents
        yield from documents(mode=="holdout")


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    mode=sys.argv[1]
    records=[]
    for args in cases(mode):
        records.append(measure(*args))
        print(args[0]["id"],flush=True)
    (OUT/(mode+".json")).write_text(json.dumps(records,indent=2)+"\n")
