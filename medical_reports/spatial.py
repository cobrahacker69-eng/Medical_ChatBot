"""Bounded geometric segmentation of labelled OCR tables."""
from statistics import median


def bands(words):
    rows=[]
    center=lambda w:w[5]+w[7]/2
    for word in sorted(words,key=center):
        if not rows or center(word)-median(map(center,rows[-1])) > max(3,word[7]*.65):
            rows.append([])
        rows[-1].append(word)
    return [sorted(row,key=lambda w:w[4]) for row in rows]


def tables(words, vocabulary):
    """Return field strings, positional evidence and uncertainty in panel order."""
    rows=bands(words)
    panels=[]
    output=[]
    for row in rows:
        anchors=[(w[4],vocabulary[w[-1].casefold()]) for w in row if w[-1].casefold() in vocabulary]
        if {"value","name","unit"}.issubset(k for x,k in anchors):
            output.extend(item for panel in panels for item in panel["items"])
            panels=[]
            starts=[i for i,(_,key) in enumerate(anchors) if key=="name"]
            if len(starts)==1:
                starts=[0]
            for a,b in zip(starts,starts[1:]+[len(anchors)]):
                cols=anchors[a:b]
                keys=[k for _,k in cols]
                if len(set(keys))!=len(keys) or not {"value","unit","name"}.issubset(keys):
                    return []
                panels.append(dict(cols=cols,items=[],pending=[],orphan=False))
            continue
        if not panels:
            continue
        for index,panel in enumerate(panels):
            cols=panel["cols"]
            left=cols[0][0]-20 if index else 0
            right=panels[index+1]["cols"][0][0]-20 if index+1<len(panels) else 2601
            group=[w for w in row if left<=w[4]<right]
            if not group:
                continue
            cells={key:[] for x,key in cols}
            uncertain=False
            for w in group:
                i=min(range(len(cols)),key=lambda i:abs(cols[i][0]-w[4]))
                # A second word may continue a left-aligned name or range.
                while i and w[4]<cols[i][0]-max(10,w[7]):
                    i-=1
                x,key=cols[i]
                if (not cells[key] and abs(w[4]-x)>max(16,w[7]*1.5)
                        or i+1<len(cols) and w[4]+w[6]>cols[i+1][0]+3):
                    uncertain=True
                cells[key].append(w)
            if cells["name"] and sum(bool(c) for c in cells.values())==1:
                panel["pending"]=cells["name"]
                continue
            if panel["pending"]:
                cells["name"]=panel["pending"]+cells["name"]
                panel["pending"]=[]
                uncertain=True
            if any(a[4]+a[6]>b[4]+3 for a,b in zip(group,group[1:])):
                uncertain=True
            if not cells["name"]:
                if any(cells.get(k) for k in ("value","unit","interval","flag")):
                    # A floating value between rows cannot be assigned to either.
                    panel["orphan"]=True
                    if panel["items"]:
                        v,c,_=panel["items"][-1]
                        panel["items"][-1]=(v,c,True)
                continue
            if panel["orphan"]:
                uncertain=True
                panel["orphan"]=False
            values={k:" ".join(w[-1] for w in v) for k,v in cells.items()}
            panel["items"].append((values,cells,uncertain))
    return output+[item for panel in panels for item in panel["items"]]
