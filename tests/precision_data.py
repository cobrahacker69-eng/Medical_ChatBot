"""Seeded fictional documents only. Frozen source strings are independent of OCR."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import random
from unittest.mock import patch
from PIL import Image,ImageFont,ImageDraw
from tests.ocr_frozen import NAMES
from tests.reading_fixtures import report

OUT=Path("docs/phase6/phase6d2b")
KINDS="headerless rotated pdf scan photo grid small gaps collision negative".split()
QUAL="Positive|Negative|Detected|Not detected|Reactive|Non-reactive|Present|Absent|Trace|Indeterminate|Inconclusive".split("|")


def render(d):
    rows=d["rows"]
    kind=d["kind"]
    header=["Test","Result","Unit","Range","Flag"]
    if kind=="pdf":
        return report(("\n".join("|".join(r) for r in [header]+rows),)),"pdf"
    im=Image.new("L",(1360,560),255)
    pen=ImageDraw.Draw(im)
    font=ImageFont.truetype("arial.ttf",29)
    for i,row in enumerate([header]+rows):
        if i==0 and kind in ("headerless","rotated","negative"):
            continue
        for j,(x,v) in enumerate(zip([28,390,665,970,1240],row)):
            y=18+76*i
            if kind=="collision" and j==1 and i in (2,3):
                y=208
            pen.text((x,y),v,fill=0,font=font)
            if kind=="grid":
                pen.line((x-10,4,x-10,550),fill=0,width=2)
        if kind=="grid":
            pen.line((18,y-10,1350,y-10),fill=0,width=2)
    if kind=="negative":
        im.paste(im.rotate(180).crop((0,280,1360,560)),(0,280))
    if kind=="small":
        im=im.resize((660,272))
    im=im.rotate(d["angle"],expand=True)
    buf=BytesIO()
    im.save(buf,"JPEG" if kind=="photo" else "PNG",quality=55)
    if kind=="scan":
        with patch("tests.reading_fixtures.photo",return_value=buf.getvalue()):
            return report(("",),(1,)),"pdf"
    return buf.getvalue(),"jpeg" if kind=="photo" else "png"


def create():
    for i in range(60):
        rng=random.Random(620900+i)
        kind=KINDS[i%10]
        rows=[]
        for j,name in enumerate(rng.sample(NAMES,5)):
            v=str(rng.randrange(1,90))+"."+str(rng.randrange(10,99))
            value=["-"+v,"<"+v,">"+v,"."+v[-2:],v+"e-2"][j]
            unit=rng.choice(["µg/dL","µmol/L","µIU/mL","mmol/L","mg/dL","g/dL","U/L","mEq/L","ng/mL"])
            if j==2:
                unit="cells/mm³" if kind=="pdf" else rng.choice(["×10³/µL","×10⁶/µL"])
            if kind=="gaps" and j==0:
                value=""
            if kind=="gaps" and j==1:
                unit=""
            rows.append([name,value,unit,"-9.0-9.0" if j==0 else "1-95","L" if j==3 else ""])
        rows.append(["Nitrite",QUAL[i%len(QUAL)],"","Negative",""])
        d=dict(id=i,kind=kind,rows=rows,angle=(90,180,270)[i//10%3] if kind=="rotated" else 0)
        body,ext=render(d)
        d.update(ext=ext,sha=sha256(body).hexdigest())
        yield d


def documents(holdout):
    raw=(OUT/"frozen.json").read_bytes()
    assert sha256(raw).hexdigest()==(OUT/"digest.txt").read_text().strip()
    for d in json.loads(raw)[30 if holdout else 0:60 if holdout else 30]:
        data,ext=render(d)
        assert sha256(data).hexdigest()==d["sha"]
        yield d,data,ext


if __name__=="__main__":
    raw=json.dumps(list(create()),indent=2).encode()
    with (OUT/"frozen.json").open("xb") as f:
        f.write(raw)
    (OUT/"digest.txt").write_text(sha256(raw).hexdigest()+"\n")
