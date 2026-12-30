"""Bounded grayscale orientation probes. Never use measurement magnitudes."""
from statistics import median
from time import perf_counter


def suppress_grid(im):
    """Remove only repeated thin, nearly full-span rules on a working copy."""
    from PIL import Image, ImageDraw

    def rules(size):
        with im.resize(size, Image.Resampling.BOX) as strip:
            hits = [i for i, p in enumerate(strip.get_flattened_data()) if p < 65]
        runs = []
        for i in hits:
            if not runs or i > runs[-1][-1]+1:
                runs.append([])
            runs[-1].append(i)
        if 3 <= len(runs) <= 40 and all(len(r) <= 5 for r in runs):
            return hits
        return []

    ys = rules((1, im.height))
    xs = rules((im.width, 1)) if ys else []
    if xs:
        draw = ImageDraw.Draw(im)
        for y in ys:
            draw.line((0, y, im.width, y), fill=255)
        for x in xs:
            draw.line((x, 0, x, im.height), fill=255)
    return bool(xs)


def orientation(im,engine):
    from PIL import Image,ImageFilter,ImageStat
    probe=im.copy()
    ruled = suppress_grid(probe)
    probe.thumbnail((960,960))
    if probe.width<700 and probe.height<700:
        probe=probe.resize((probe.width*2,probe.height*2))
    lo,hi=probe.getextrema()
    warnings=["Table rules suppressed. Verify column boundaries against the original."] if ruled else []
    if min(im.size)<300:
        warnings.append("Low resolution. Use a larger image.")
    if hi-lo<65:
        warnings.append("Low contrast. Use even light.")
    if hi<150 or lo>180:
        warnings.append("Check exposure and avoid glare.")
    if ImageStat.Stat(probe.filter(ImageFilter.FIND_EDGES)).stddev[0]<18:
        warnings.append("Weak edges. Check focus and small print.")
    tiles=probe.resize((6,6),Image.Resampling.BOX)
    if max(tiles.getextrema())-min(tiles.getextrema())>70:
        warnings.append("Uneven lighting. Avoid shadows.")
    w,h=probe.size
    borders=((0,0,w,2),(0,h-2,w,h),(0,0,2,h),(w-2,0,w,h))
    clipped=any(probe.crop(box).getextrema()[0]<100 for box in borders)
    if clipped:
        warnings.append("Possible clipping. Include every page edge.")
    # Never infer a quadrilateral from the extent of text alone.
    candidates=[]
    directions={}
    start=perf_counter()
    for angle in (0,90,180,270):
        with probe.rotate(angle,expand=True) as frame:
            text,score=engine.recognize(frame)
            from .precision import direction
            directions[angle]=direction(engine.words)
            hits=0
            for line in text.lower().splitlines():
                keys=set(line.split())
                hits=max(hits,len(keys & {"test","analyte","unit","units","range","reference","flag","value","result"}))
            # A labelled row with independent horizontal anchors and usable recognition.
            anchors=[w[4] for w in engine.words if w[-1].lower() in
                     ("test","analyte","unit","units","range","reference","flag","value","result")]
            span=(max(anchors)-min(anchors))/frame.width if anchors else 0
            candidates.append((hits if span>.22 else 0,score or 0,angle))
    best,next_best=sorted(candidates,reverse=True)[:2]
    sure=best[0]>=3 and best[0]-next_best[0]>=2 and best[1]>=35
    headerless=False
    if not sure and best[0]<2:
        viable=[a for _,score,a in candidates if score>=60 and directions[a][1]
                and all(not known for other,(known,_) in directions.items() if other!=a)]
        if len(viable)==1:
            best=next(c for c in candidates if c[2]==viable[0])
            sure=headerless=True
            warnings.append("Headerless rows. Check column boundaries and reading order.")
    if not sure:
        warnings.append("Orientation or table unclear. Rotate the original and re-upload or transcribe manually.")
    return dict(headerless=headerless,clipped=clipped,perspective="Unverified · keep camera parallel to paper",rotation=best[2] if sure else 0,certain=sure,skew=0,
                probe_ms=round((perf_counter()-start)*1000),warnings=warnings,
                scores=[[angle,hits,score] for hits,score,angle in candidates])


def source_point(info,x,y):
    """Inverse rotation in continuous image-edge coordinates, before EXIF reversal."""
    from math import cos,sin,radians
    angle=radians(info["rotation"]+info["skew"])
    dx=x-info["width"]/2
    dy=y-info["height"]/2
    w,h=info["input_size"]
    return (0.5+(dx*cos(angle)-dy*sin(angle))/w,
            0.5+(dx*sin(angle)+dy*cos(angle))/h)


def classify(info,words,score,text):
    warnings=info["warnings"]
    if words and median(w[7] for w in words)<12:
        warnings.append("Small print. Upload the original PDF.")
    if (score or 0)<75:
        warnings.append("Low text recognition. Check signs and units.")
    info["quality"]=("Unreadable — re-upload" if not text.strip() else
                     "Poor — transcribe manually" if not info["certain"] or info["clipped"] else
                     "Extra review required" if warnings else "Suitable for transcription review")
