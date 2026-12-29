"""Freeze new synthetic inputs with their pixel and field expectations."""
from io import BytesIO
from hashlib import sha256
from pathlib import Path
import json
import random
from PIL import Image, ImageDraw
from tests.ocr_frozen import NAMES, UNITS
from tests.ocr_matrix import picture

OUT=Path("docs/phase6/phase6d2a")
KINDS="clean clean clean clean skew perspective shadow low clipped columns ambiguous grid".split()


def raster(d):
    kind=d["kind"]
    im=Image.open(BytesIO(picture(d["rows"],kind if kind!="skew" else "png")))
    if kind=="skew":
        im=im.rotate(d["skew"],expand=True,fillcolor=255)
    if kind=="perspective":
        im=im.transform(im.size,Image.Transform.PERSPECTIVE,(1.08,.08,-55,0,1,0,0,.00016),fillcolor=255)
    if kind=="clipped":
        im=im.crop((95,0,im.width,im.height))
    if kind=="ambiguous":
        im.paste(im.rotate(180).crop((0,250,1100,500)),(0,250))
    buf=BytesIO()
    im.rotate(d["angle"],expand=True).save(buf,"PNG")
    return buf.getvalue()


def make():
    for i in range(48):
        rng=random.Random(26120+i)
        rows=[[n,rng.choice(["-","<",">",""])+str(rng.randint(1,140))+"."+str(rng.randint(10,99)),
               rng.choice(UNITS),"2-90","H" if j==3 else ""] for j,n in enumerate(rng.sample(NAMES,6))]
        d=dict(id=i,kind=KINDS[i%12],rows=rows,angle=((i+i//12)%4)*90,
               skew=(2 if i<24 else -3) if i%12==4 else 0)
        d["sha"]=sha256(raster(d)).hexdigest()
        yield d


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    with (OUT/"frozen.json").open("xb") as f:
        raw=json.dumps(list(make()),indent=2).encode()
        f.write(raw)
        print(sha256(raw).hexdigest())
