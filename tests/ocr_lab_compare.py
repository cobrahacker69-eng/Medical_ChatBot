"""Frozen synthetic comparison. Persist aggregate statistics only."""
from collections import Counter
import json
import re
import sys

from medical_reports.image_processing import prepare
from medical_reports.pdf_text import read_pdf
from tests.ocr_lab_job import launch,OUT
from tests.ocr_lab_pages import audit,corrected,reference,report,rows_for,raster,sample,scan,SAMPLE
from tests.reading_evaluation import compare,distance
from tests.reading_fixtures import photo


def packet(im):
    return im.width.to_bytes(2,"big")+im.height.to_bytes(2,"big")+im.tobytes()


def group(parts,boxes):
    # Preserve reported text. Approximate line grouping is only a benchmark view.
    if not parts or len(parts)!=len(boxes):
        return []
    words=[]
    for part,box in zip(parts,boxes):
        x,y=zip(*box)
        words.append(((min(y)+max(y))/2,min(x),max(y)-min(y),part))
    lines=[]
    for y,x,h,s in sorted(words):
        if not lines or y-lines[-1][0]>.55*max(1,min(h,lines[-1][1])):
            lines.append((y,h,[]))
        lines[-1][2].append((x,s))
    return [" ".join(s for x,s in sorted(row)) for y,h,row in lines]


def fields(row):
    _,v,u,r=row
    if v!="???":
        yield "numeric",v,1
        if "." in v:
            yield "decimal",v,1
        if v.startswith("-"):
            yield "negative",v,1
        if v.startswith(("<",">")):
            yield "comparison",v,1
        if "e" in v.lower():
            yield "scientific",v,1
    if u:
        yield "units",u,2
        if "µ" in u:
            yield "micro",u,2
        if any(ch in u for ch in "¹²³⁹"):
            yield "super",u,2
    if r:
        yield "ranges",r,3


def score(stats,rows,text,lines):
    truth=reference(rows)
    for key,src,out in (("char",truth,text),("word",truth.split(),text.split())):
        stats[key+"_edits"]+=distance(src,out)
        stats[key+"_total"]+=len(src)
    leftovers={}
    stats["pages"]+=1
    for index,row in enumerate(rows):
        parts=lines[index].split() if index<len(lines) else []
        aligned=bool(parts and parts[0]==row[0])
        stats["rows"]+=1
        stats["aligned_labels"]+=int(aligned)
        stats["complete_rows"]+=int(parts==[t for t in row if t])
        for key,expected,col in fields(row):
            pool=leftovers.setdefault(key,Counter(text.split()))
            stats[key+"_total"]+=1
            if pool[expected]>0:
                stats[key+"_raw"]+=1
                pool[expected]-=1
            slot=sum(bool(v) for v in row[:col])
            actual=parts[slot] if aligned and len(parts)>slot else ""
            stats[key+"_position"]+=int(actual==expected)
            if key in ("numeric","units","ranges"):
                stats["expected"]+=1
                stats["missing_or_unaligned"]+=int(not actual)
                stats["wrong_present"]+=int(bool(actual) and actual!=expected)
            if key in ("negative","comparison"):
                stats[key+"_symbol"]+=int(actual.startswith(expected[0]))


def pages(kind):
    if kind=="legacy_images":
        for fmt,opts in (("PNG",{}),("JPEG",{}),("JPEG",{"rotate":True}),
                         ("JPEG",{"contrast":False}),("JPEG",{"blur":True}),("JPEG",{"small":True})):
            yield None,prepare(photo(fmt,**opts),fmt.lower())
    elif kind=="legacy_scan":
        from medical_reports.rendering import render
        yield None,render(report(("",),(1,)),0)
    elif kind=="corrected":
        yield None,corrected()
    elif kind.startswith("historical"):
        for i in range(48 if kind=="historical_image" else 16):
            rows,_,data=sample(i if i<8 or kind.endswith("image") else i+16)
            if kind.endswith("image"):
                yield rows,prepare(data,"jpeg")
            else:
                from unittest.mock import patch
                from medical_reports.rendering import render
                with patch("tests.reading_fixtures.photo",return_value=data):
                    pdf=report(("",),(1,))
                yield rows,render(pdf,0)
    else:
        for i in range(48):
            rows=rows_for(i)
            im=raster(i,rows)
            if kind=="fresh_image":
                yield rows,im
            else:
                with im:
                    yield rows,scan(im,i%6==0)


def bench(kind,engines):
    counters={e:Counter() for e in engines}
    timings={e:[] for e in engines}
    disagreements=Counter()
    corrected_scores={}
    sample_pairs={e:[] for e in engines}
    for j,(rows,image) in enumerate(pages(kind)):
        with image:
            data=b"L"+packet(image)
        previous=None
        for engine in engines:
            info,outputs=launch(engine,data)
            if info["status"]!="completed" or len(outputs)!=1:
                (OUT/"stop.json").write_text(json.dumps(dict(cohort=kind,index=j,engine=engine,**info),indent=2)+"\n")
                raise SystemExit("Worker failed. Evaluation stopped.")
            text,parts,boxes,scores,latency=outputs[0]
            info["ocr_ms"]=latency
            timings[engine].append(info)
            if rows is None:
                sample_pairs[engine].append((SAMPLE,text))
                corrected_scores[engine]=compare(sample_pairs[engine])
                if kind=="legacy_images" and j==5:
                    corrected_scores[engine]["small"]=compare([(SAMPLE,text)])
                continue
            lines=group(parts,boxes)
            score(counters[engine],rows,text,lines)
            if previous is not None:
                disagreements["pages"]+=1
                disagreements["different_text"]+=int(previous.split()!=text.split())
                pattern=r"\S*\d\S*"
                disagreements["different_numeric_sequences"]+=int(re.findall(pattern,previous)!=re.findall(pattern,text))
            previous=text
    result=dict(metrics=counters,corrected=corrected_scores,disagreements=disagreements,performance=timings)
    (OUT/(kind+".json")).write_text(json.dumps(result,indent=2)+"\n")
    print(kind,"passed",flush=True)


def direct():
    stats=Counter()
    for i in range(48):
        rows=rows_for(i)
        if any(ch in reference(rows) for ch in "⁹"):
            continue
        text=read_pdf(report((reference(rows),)),1)[0][0]
        score(stats,rows,text,text.splitlines())
    (OUT/"direct.json").write_text(json.dumps(stats,indent=2)+"\n")


if __name__=="__main__":
    assert audit()==48
    direct()
    if "--compare" in sys.argv or "--legacy" in sys.argv:
        names=("legacy_images","legacy_scan") if "--legacy" in sys.argv else (
            "corrected","historical_image","historical_scan","fresh_image","fresh_scan")
        for name in names:
            bench(name,("tesseract","rapid"))
