from tests.reconstruction_data import OUT, raster, sha256, json
from tests.ocr_matrix import Worker, LabAPI, patch, perf_counter, FIELDS
import sys

def run(d):
    data=raster(d)
    assert sha256(data).hexdigest()==d["sha"]
    t=LabAPI()
    t.setUp()
    try:
        row=t.add(data,True)
        Worker.peak=0
        t.rev=0
        start=perf_counter()
        with patch("subprocess.Popen",Worker):
            assert t.extract().status_code==200
        ms=round(1000*(perf_counter()-start))
        items=t.post("generate").json["items"]
        info=getattr(row.results[0],"capture",None)
        matches=[]
        for i,truth in enumerate(d["rows"]):
            x=items[i] if i<len(items) else {}
            exact=[x.get("original",{}).get(k)==v for k,v in zip(FIELDS,truth)]
            matches.append([*exact,all(exact[:2]) and not x.get("association_uncertain",True)])
        return dict(id=d["id"],ms=ms,peak=Worker.peak,info=info,count=len(items),matches=matches)
    finally:
        t.doCleanups()

if __name__=="__main__":
    data=(OUT/"frozen.json").read_bytes()
    assert sha256(data).hexdigest()=="e35ed9ab710c26861bd0124b16fa44a6b8e84ccc6a7735eb50b22e5bffa409c3"
    mode=sys.argv[1]
    rows=json.loads(data)
    results=[]
    for d in (rows[24:] if mode=="holdout" else rows[:24]):
        results.append(run(d))
        print(d["id"],flush=True)
    (OUT/(mode+".json")).write_text(json.dumps(results,indent=2)+"\n")
