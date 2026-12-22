"""Independent synthetic fixtures generated in memory. Never store rendered pages."""
from io import BytesIO
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont, ImageOps
from medical_reports.rendering import render
from tests.reading_fixtures import report, SAMPLE
from tests.reliability_evaluation import sample

UNITS = "mg/dL g/dL mg/L g/L mmol/L µmol/L µg/mL µg/dL µg/L ng/mL pg/mL IU/L U/L mIU/L mIU/mL fL pg cells/µL ×10³/µL ×10⁹/L ×10¹²/L mm² %".split()
PANELS = (("CBC","WBC","RBC","MCV"),("Glucose","Fasting","Postmeal","A1C"),
          ("Lipids","HDL","LDL","Total"),("Liver","ALT","AST","Protein"),
          ("Kidney","Urea","Creatinine","Sodium"),("Thyroid","T3","T4","TSH"))
VALUES = ["-0.80","0.003","007","1,000","2.00e-3",">10.80","<0.5","42","-1.2","3.0E+2","0.10","12.5"]
FONTS = ["arial.ttf","times.ttf","calibri.ttf","verdana.ttf"]


def verified_font(name,size,text):
    font=ImageFont.truetype(name,size)
    def key(ch):
        mask=font.getmask(ch)
        return mask.size,bytes(mask)
    missing=key(chr(0x378))
    for ch in set(text)-set(" \n"):
        size,pixels=key(ch)
        assert any(pixels) and (size,pixels)!=missing,(name,ord(ch))
    return font


def rows_for(i):
    _,*names=PANELS[i%6]
    rows=[]
    for j,name in enumerate(names):
        k=i*3+j
        u=UNITS[k%len(UNITS)]
        if j==1 and i%9==2:
            u=""
        ref="" if j==2 and i%7==0 else f"{1+j}.0-{i+8}.50"
        rows.append((name,VALUES[(k+i//5)%len(VALUES)],u,ref))
    return rows


def reference(rows):
    return "\n".join("    ".join(row) for row in rows)


def raster(i,rows):
    font=verified_font(FONTS[i%4],[17,24,28,14,21][i%5],reference(rows))
    image=Image.new("L",(1000,340),255)
    draw=ImageDraw.Draw(image)
    columns=[24,270,518,748] if i%2 else [42,318,492,735]
    for j,row in enumerate(rows):
        for col,x in enumerate(columns):
            token=row[col]
            y=36+j*(76+i%3*9)
            bbox=draw.textbbox((x,y),token,font=font)
            assert bbox[2]<(columns+[1000])[col+1] and bbox[3]<340
            draw.text((x,y),token,font=font,fill=178 if i%7==1 else 0)
            if token:
                assert image.crop(bbox).getextrema()[0]<255
        if i%4==2:
            draw.line((12,y+46,972,y+46),fill=130,width=1)
    buf=BytesIO()
    exif=Image.Exif()
    if i%6==3:
        image=image.transpose(Image.Transpose.ROTATE_90)
        exif[274]=6
    image.save(buf,"JPEG",quality=42 if i%5==4 else 94,exif=exif)
    with Image.open(BytesIO(buf.getvalue())) as src:
        return ImageOps.exif_transpose(src).convert("L")


def scan(image,mixed=False):
    buf=BytesIO()
    image.save(buf,"PNG")
    with patch("tests.reading_fixtures.photo",return_value=buf.getvalue()):
        data=report(("FICTIONAL COVER" if mixed else "",),(1,))
    return render(data,0)


def corrected():
    im=Image.new("L",(960,400),255)
    font=verified_font("arial.ttf",24,SAMPLE)
    ImageDraw.Draw(im).multiline_text((25,20), SAMPLE,font=font,fill=0,spacing=12)
    return im


def audit():
    historical={sample(i)[1] for i in range(48)}|{SAMPLE}
    seen=set()
    for i in range(48):
        rows=rows_for(i)
        truth=reference(rows)
        assert truth not in historical and truth not in seen
        seen.add(truth)
        with raster(i,rows) as im:
            assert im.size==(1000,340)
    corrected().close()
    return len(seen)


if __name__=="__main__":
    print("Distinct fresh references with verified glyphs:",audit())
