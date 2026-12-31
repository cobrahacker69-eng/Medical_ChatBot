"""Independent synthetic line reading. Never loads a medical document."""
from PIL import Image, ImageFont, ImageDraw
from medical_reports.ocr import English
from medical_reports.labs import split_row
from pathlib import Path
from time import perf_counter
import sys
import json

DEV = ["Glucose -0.42 mg/dL", "WBC 4.51 ×10^3/µL", "TSH <0.07 µIU/mL",
       "ALT 12.7 U/L", "Creatinine 1.2E-3 mg/dL", "RBC 3.8 ×10^6/µL"]
HOLD = ["Platelets 18.09 ×10^9/L", "Sodium -2.76 mmol/L", "TSH ≥0.14 μIU/mL",
        "RBC 5.23 ×10^12/L", "Iron 0.017 µg/dL", "Potassium 4.07 mmol/L",
        "WBC 6.93 ×10^3/µL", "Protein 2.9E-2 g/L", "MCV 74.1 fL", "ALT <9 U/L"]


def run():
    target = sys.argv[1]
    assert target in ("before", "after")
    engine = English()
    results = {}
    try:
        for split, rows, font in [("dev", DEV, "arial.ttf"), ("independent", HOLD, "calibri.ttf")]:
            scores = results[split] = []
            for line in rows:
                image = Image.new("L", (1100, 105), 255)
                ImageDraw.Draw(image).text((24, 12), line, font=ImageFont.truetype(font, 46), fill=0)
                start = perf_counter()
                text, _ = engine.recognize(image)
                elapsed = round(1000*(perf_counter()-start), 2)
                row = split_row(text.strip(), None)[0]
                name, value, unit = line.split()
                canonical = unit.replace("μ","µ")
                for n, sup in [("12","¹²"),("9","⁹"),("6","⁶"),("3","³")]:
                    canonical = canonical.replace("^"+n+"/", sup+"/")
                flags = [bool(row and name == row.name), bool(row and value == row.value),
                         bool(row and canonical == row.parse()["normalized_unit"])]
                scores.append(dict(expected=line, raw=text.strip(), fields=flags, exact=all(flags), ms=elapsed))
            print(split, sum(r["exact"] for r in scores), *[sum(r["fields"][i] for r in scores) for i in range(3)])
    finally:
        engine.close()
    Path("docs/phase8/ocr-"+target+".json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    run()
