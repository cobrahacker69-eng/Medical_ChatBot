"""Loopback-free synthetic extraction through authenticated Flask test sessions."""
import ctypes as c
import hashlib
import json
from collections import Counter
from io import BytesIO
from statistics import median
from time import perf_counter
from unittest.mock import patch
from subprocess import Popen
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from tests.ocr_frozen import OUT
from tests.lab_evaluation import LabAPI, report, FIELDS

DIGEST="4bedfef86439b695493d3d66442c72ef27440bbe8120318279b230478f9a77fd"
HEADER=["Test","Result","Unit","Range","Flag"]


def picture(rows, kind):
    dual=kind=="columns"
    im=Image.new("L",(2200 if dual else 1100,500),255)
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype("arial.ttf",27)
    if kind=="shadow":
        for x in range(im.width):
            draw.line((x,0,x,499),fill=145+x//10)
    for block in range(2 if dual else 1):
        for i,row in enumerate([HEADER]+(rows[3*block:3*block+3] if dual else rows)):
            y=18+67*i
            for x,v in zip([25,370,560,790,990],row):
                if kind=="wrapped" and i==1 and x==25:
                    v=v.replace(" ","\n")
                draw.text((block*1100+x,y),v,fill=0,font=font)
                if kind=="grid":
                    draw.line((x-10,5,x-10,475),fill=0,width=2)
            if kind=="grid":
                draw.line((15,y-12,1090,y-12),fill=0,width=2)
    if kind=="sideways":
        im=im.transpose(Image.Transpose.ROTATE_90)
    if kind=="low":
        im=im.resize((530,241))
    if kind=="skew":
        im=im.rotate(3,expand=True,fillcolor=255)
    if kind=="jpeg":
        im=im.transform(im.size,Image.Transform.PERSPECTIVE,(1,0,0,0,1,0,.00002,.00001),fillcolor=255)
        im=im.filter(ImageFilter.GaussianBlur(.75))
    buf=BytesIO()
    im.save(buf,"JPEG" if kind=="jpeg" else "PNG",quality=45)
    return buf.getvalue()


def source(kind,rows):
    def text(rs):
        return "\n".join("|".join(row) for row in [HEADER]+rs)
    if kind in ("pdf","mixed") and "⁶" in text(rows):
        kind="scan" if kind=="pdf" else "repeat"
    if kind=="pdf":
        return report((text(rows),)),"pdf"
    if kind in ("scan","repeat","mixed"):
        chunks=[rows] if kind=="scan" else [rows[:3],rows[3:]]
        with patch("tests.reading_fixtures.photo",side_effect=[picture(g,kind) for g in chunks[int(kind=="mixed"):]]):
            return report(tuple(text(g) if kind=="mixed" and not i else "" for i,g in enumerate(chunks)),
                          tuple(range(1+int(kind=="mixed"),1+len(chunks)))),"pdf"
    return picture(rows,kind),"jpeg" if kind=="jpeg" else "png"


class Worker(Popen):
    peak=0
    def __exit__(self,*args):
        buf=(c.c_size_t*10)()
        size=c.sizeof(buf)
        buf[0]=size
        if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(int(self._handle)),c.byref(buf),size):
            Worker.peak=max(Worker.peak,buf[1])
        return super().__exit__(*args)


def run(doc):
    t=LabAPI()
    t.setUp()
    try:
        data,ext=source(doc["kind"],doc["rows"])
        resp=t.upload(data,"Example."+ext,"application/pdf" if ext=="pdf" else "image/"+ext)
        assert resp.status_code==201,resp.status_code
        t.key=resp.json["id"]
        t.headers={**t.h,"X-Document":t.key}
        t.rev=0
        Worker.peak=0
        start=perf_counter()
        with patch("subprocess.Popen",Worker):
            assert t.extract().status_code==200
        items=t.post("generate").json["items"]
        elapsed=round((perf_counter()-start)*1000)
        scores=Counter()
        failures=[]
        for i,row in enumerate(doc["rows"]):
            page=1+int(i>=3 and doc["kind"] in ("mixed","repeat"))
            item=items[i] if i<len(items) else {}
            got=item.get("original",{})
            errors=[k for k,v in zip(FIELDS,row) if got.get(k)!=v]
            for k,v in zip(FIELDS,row):
                if not v or v=="1O.5":
                    continue
                metric="qual" if k=="value" and v[0].isalpha() else k
                scores[metric+"_total"]+=1
                scores[metric]+=int(k not in errors)
            scores["rows"]+=1
            scores["page"]+=int(item.get("page")==page)
            associated=item.get("page")==page and not item.get("association_uncertain") and not {"name","value"}.intersection(errors)
            scores["association"]+=int(associated)
            scores["complete"]+=int(associated and not errors)
            blocked=not item or item["state"]=="unresolved"
            if not associated or errors:
                scores["errors"]+=1
                scores["caught"]+=int(blocked)
                failures.append([i,errors,blocked,[got.get(k) for k in FIELDS]])
            if row[1] in ("","1O.5") or (i<5 and not row[2]):
                scores["unsafe"]+=1
                scores["withheld"]+=int(blocked)
        scores["extra"]=max(0,len(items)-6)
        scores["accepted"]=sum(x["interpretation_allowed"] or x["state"]=="user_confirmed" for x in items)
        return dict(id=doc["id"],kind=doc["kind"],scores=scores,ms=elapsed,peak=Worker.peak,failures=failures)
    finally:
        t.doCleanups()


if __name__=="__main__":
    raw=(OUT/"fixtures.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==DIGEST
    split=sys.argv[1]
    results=[]
    for doc in json.loads(raw):
        if doc["split"]==split:
            results.append(run(doc))
            print(doc["id"],results[-1]["scores"]["complete"],flush=True)
    (OUT/(sys.argv[2]+".json")).write_text(json.dumps(results,indent=2)+"\n")
