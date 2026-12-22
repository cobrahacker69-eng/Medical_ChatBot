"""Fixed synthetic cases. No text, images or identifiers in output."""
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import re
from time import perf_counter

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from medical_reports.image_processing import prepare
from medical_reports.ocr import English
from medical_reports.reading import read
from medical_reports.reliability import inspect, review, validate
from medical_reports.rendering import render
from tests.reading_evaluation import distance
from tests.reading_fixtures import report

OUT = Path("docs/phase6/phase6c1")
UNITS = "mg/dL g/dL mg/L g/L mmol/L µmol/L µg/dL µg/L ng/mL pg/mL IU/L U/L mIU/L mIU/mL fL pg cells/µL ×10³/µL ×10⁹/L ×10¹²/L %".split()
VALUES = "1.2 -0.8 0.50 <10.8 >.5 1,000 1.000 2.1e-3 007 12 5,2 -2.5".split()


def sample(i, direct=False):
    rows = []
    for j, name in enumerate(("Alpha","Beta","Gamma")):
        n = i*3+j
        unit = UNITS[n%len(UNITS)]
        if direct and any(ord(c)>255 for c in unit):
            unit = "mg/L"
        value = VALUES[n%len(VALUES)]
        interval = "0.5-2.0"
        if i%6==1 and j==1:
            unit = ""
        if i%6==2 and j==2:
            value = "???"
        if i%6==3 and j==0:
            interval = ""
        rows.append((name,value,unit,interval))
    text = "\n".join("    ".join(row) for row in rows)
    if direct:
        return rows,text,report((text,))
    font = ImageFont.truetype("arial.ttf" if i<24 else "times.ttf", [22,12,32,20,24,17][i%6])
    im = Image.new("RGB",(1000,320),"white")
    draw = ImageDraw.Draw(im)
    for j,row in enumerate(rows):
        for k,token in enumerate(row):
            draw.text((18+k*225,15+j*72+(27 if i%8==6 and k==2 else 0)),token,
                      font=font,fill="#bbbbbb" if i%8==1 else "black")
    if i%8==2:
        im = im.filter(ImageFilter.GaussianBlur(.9))
    exif = Image.Exif()
    if i%8==3:
        im = im.transpose(Image.Transpose.ROTATE_90)
        exif[274]=6
    buf = BytesIO()
    im.save(buf,"JPEG",quality=35 if i%8==4 else 90,exif=exif)
    return rows,text,buf.getvalue()


def score(count, rows, text, got, result):
    count["pages"]+=1
    for key,split in (("char",list),("word",str.split)):
        count[key+"_errors"]+=distance(split(text),split(got))
        count[key]+=len(split(text))
    lines = [line.split() for line in got.splitlines() if line.strip()]
    for j,(name,value,unit,interval) in enumerate(rows):
        line = lines[j] if j<len(lines) else []
        aligned = line[:1]==[name]
        count["rows"]+=1
        count["alignment_errors"]+=int(not aligned)
        if not aligned:
            line=[]
        seen = line[1] if len(line)>1 else ""
        predicted = line[2] if len(line)>2 else ""
        def match(key,expected,actual):
            if not expected:
                return
            count[key]+=1
            count[key+"_exact"]+=int(expected==actual)
            if key in ("numeric","units","ranges") and expected!=actual:
                if not actual:
                    count["absent"]+=1
                elif result["issues"]:
                    count["warned"]+=1
                else:
                    count["silent"]+=1
                count["accepted_errors"]+=int(result["interpretation_allowed"])
        if value!="???":
            match("numeric",value,seen)
            if "." in value:
                match("decimal",value,seen)
            if value.startswith("-"):
                match("negative","-",seen[:1])
            if value.startswith(("<",">")):
                match("inequality",value[0],seen[:1])
        else:
            count["missing_values"]+=1
            count["detected_values"]+=int(any("missing value" in x for x in result["issues"]))
        if not unit:
            count["missing_units"]+=1
            count["detected_units"]+=int(any("Missing unit" in x for x in result["issues"]))
        match("units",unit,predicted)
        match("ranges",interval,line[-1] if len(line)>2 else "")


def evaluate():
    out={}
    from unittest.mock import patch
    for subset,start in (("development",0),("held",24)):
        for kind in ("direct","image","scan"):
            count=Counter()
            for i in range(start,start+(24 if kind=="image" else 8)):
                rows,text,body=sample(i,kind=="direct")
                if kind=="scan":
                    with patch("tests.reading_fixtures.photo",return_value=body):
                        body=report(("",),(1,))
                row=read(body,"jpeg" if kind=="image" else "pdf",1)[0]
                got=row[0] or row[2]
                result=review(got,validate(row[4]) if len(row)>4 else None)
                assert not result["interpretation_allowed"]
                score(count,rows,text,got,result)
            out[subset+"_"+kind]=dict(count)
            print(subset,kind,count["pages"],flush=True)
    (OUT/"expanded.json").write_text(json.dumps(out,indent=2)+"\n")


def timing():
    from tests.reading_fixtures import photo
    engine=English()
    samples=[]
    try:
        data=photo("JPEG",small=True)
        scan=report(("",),(1,))
        for _ in range(3):
            t=perf_counter()
            with render(scan,0):
                a=perf_counter()
            with prepare(data,"jpeg") as image:
                b=perf_counter()
                engine.recognize(image)
                c=perf_counter()
                inspect(engine,image,engine.words)
                d=perf_counter()
            samples.append([round((end-start)*1000,2) for start,end in ((t,a),(a,b),(b,c),(c,d))])
    finally:
        engine.close()
    (OUT/"stages.json").write_text(json.dumps(samples)+"\n")


if __name__=="__main__":
    timing()
    evaluate()
