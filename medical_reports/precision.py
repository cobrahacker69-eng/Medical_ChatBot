"""Offline transcription checks. No value prediction or unit substitution."""
from statistics import median
import re

from .spatial import bands,tables


def direction(words):
    """Count aligned, left-to-right measurement lines, including contrary evidence."""
    from .labs import ALIASES,split_row
    groups=bands(words)
    starts=[]
    known=0
    for line in groups:
        text=" ".join(w[-1] for w in line)
        if len(text)>320 or len(line)<2:
            continue
        fields,_,_=split_row(text,None)
        if not fields:
            continue
        known+=int(fields.name.casefold() in ALIASES)
        before=len(fields.name.split())
        if before>=len(line) or line[before][4]<=line[0][4]+line[0][6]:
            continue
        starts.append(line[0][4])
    if len(starts)<3 or len(starts)*4<len(groups)*3 or len(words)>=100:
        return known,False
    return known,known>=2 and max(starts)-min(starts)<=median(w[7] for w in words)*1.5


def layout(words,headerless):
    from .labs import HEAD,FIELDS,split_row
    if not headerless:
        return tables(words,HEAD)
    groups=bands(words)
    # Infer left edges only from several independently parsed, widely spaced rows.
    anchors=[]
    for line in groups:
        text=" ".join(w[-1] for w in line)
        if len(text)>320:
            continue
        f,_,_=split_row(text,None)
        if not f or not f.value or not f.unit or not f.interval:
            continue
        starts=[0]
        for token in (f.name,f.value,f.unit):
            starts.append(starts[-1]+len(token.split()))
        if starts[-1]>=len(line):
            continue
        edges=[line[j][4] for j in starts]
        if min(b-a for a,b in zip(edges,edges[1:]))>5*median(w[7] for w in line):
            anchors.append(edges)
    if len(anchors)>=3:
        height=median(w[7] for w in words)
        cols=list(zip(*anchors))
        if all(max(c)-min(c)<height for c in cols):
            edges=[median(c) for c in cols]
            return aligned(groups,edges,height)
    rows=[]
    for group in groups:
        line=" ".join(w[-1] for w in group)
        if len(line)>320:
            continue
        fields,_,uncertain=split_row(line,None)
        if fields is None:
            continue
        cells={}
        offset=0
        for key in FIELDS:
            tokens=getattr(fields,key).split()
            region=group[offset:offset+len(tokens)]
            uncertain |= tokens!=[w[-1] for w in region]
            cells[key]=region
            offset+=len(tokens)
        uncertain |= offset!=len(group)
        uncertain |= bool(re.search(r"(?i)\b(?:not|non)[ -]?(?:detected|reactive)?$",fields.name))
        rows.append(({k:getattr(fields,k) for k in FIELDS},cells,uncertain))
    return rows


def aligned(groups,edges,height):
    from .labs import FIELDS,FLAG
    rows=[]
    for group in groups:
        cells={k:[] for k in FIELDS}
        uncertain=False
        for w in group:
            i=max((j for j,x in enumerate(edges) if w[4]>=x-height),default=0)
            key=FIELDS[i]
            if i==3 and cells[key] and FLAG.fullmatch(w[-1]):
                key="flag"
            elif not cells[key] and abs(w[4]-edges[i])>height*1.5:
                uncertain=True
            if i<3 and w[4]+w[6]>edges[i+1]:
                uncertain=True
            cells[key].append(w)
        if not cells["name"] or not cells["value"]:
            uncertain=True
        rows.append(({k:" ".join(w[-1] for w in v) for k,v in cells.items()},cells,uncertain))
    return rows


def bounds(group):
    return (min(w[4] for w in group),min(w[5] for w in group),
            max(w[4]+w[6] for w in group),max(w[5]+w[7] for w in group))


def verify(engine,image,words,headerless,budget):
    """Re-read padded crops under the shared per-document pass allowance."""
    from PIL import Image,ImageOps
    checks=[]
    rows=layout(words,headerless)
    for key in ("value","unit","interval","name","flag"):
        for _,cells,uncertain in rows:
            group=cells.get(key)
            if not group or uncertain or not budget:
                continue
            left,top,right,bottom=bounds(group)
            if not 0<right-left<=600 or not 0<bottom-top<=120:
                continue
            pad=min(20,max(6,(bottom-top)//2))
            lead=min(36,bottom-top) if key in ("value","unit") else pad
            box=(max(0,left-max(lead,pad)),max(0,top-pad),min(image.width,right+pad),min(image.height,bottom+pad))
            # Skip competing ink instead of slicing it off.
            if any(w not in group and w[4]<box[2] and w[4]+w[6]>box[0]
                   and w[5]<box[3] and w[5]+w[7]>box[1] for w in words):
                continue
            with image.crop(box) as crop, ImageOps.autocontrast(crop) as contrasted:
                with contrasted.resize((2*crop.width,2*crop.height),Image.Resampling.LANCZOS) as enlarged:
                    alt,score=engine.recognize(enlarged,mode=7)
                from .transcription import margin_ink
                extra = key in ("unit","value") and margin_ink(crop,left-box[0],top-box[1],bottom-top)
            # An absent score on a matching read does not establish agreement.
            checks.append([key,list(bounds(group)),alt.strip()[:96],None if extra else score])
            budget-=1
    return checks


def validate_checks(checks,size):
    from .labs import FIELDS
    if type(checks)!=list or len(checks)>32:
        raise ValueError("invalid_checks")
    for key,box,alt,score in checks:
        x,y,r,b=box
        if (key not in FIELDS or not all(type(v)==int for v in box)
                or not 0<=x<r<=size[0] or not 0<=y<b<=size[1] or
                type(alt)!=str or len(alt)>96 or score is not None and
                (type(score)!=int or not 0<=score<=100)):
            raise ValueError("invalid_check")


def compare(cells,detail):
    readings=detail[5][2] if detail and len(detail)>5 and len(detail[5])==3 else []
    result={}
    signals=[]
    for key,words in cells.items():
        if not words:
            continue
        box=list(bounds(words))
        raw=" ".join(w[-1] for w in words)
        match=next((v for v in readings if v[:2]==[key,box]),None)
        if match:
            result[key]=dict(raw=raw,alternative=match[2],score=match[3],different=raw!=match[2])
            if match[3] is None:
                signals.append(key+" crop inconclusive or extra ink at the left edge. Check the source.")
                result[key]["inconclusive"]=True
            if raw!=match[2]:
                signals.append(key+" disagrees with enlarged crop")
        if min(w[8] for w in words)<80:
            signals.append(key+" has weak recognition")
        if key=="unit" and re.search(r"[µμu×³⁶*]|10|pg/",raw):
            signals.append("unit prefix or exponent needs comparison")
        if key=="unit" and re.search(r"[xX*×]\s*10[0-9]",raw):
            signals.append("Check for a flattened power of ten. Do not infer an exponent.")
        if key=="interval" and re.search(r"[<>≤≥−–-]",raw):
            signals.append("Compare inequality direction, interval boundaries and signs.")
        if key=="value" and raw.isdecimal():
            signals.append("value has only digits · check for a faint decimal or lost sign")
        if key=="value" and re.search(r"[0-9][OolISB]|[OolISB][0-9]|[~−]",raw):
            signals.append("value contains ambiguous glyphs")
    return result,signals
