"""Development-only diagnostic. No file inputs outside frozen synthetic generators."""
import json
from io import BytesIO
from time import perf_counter
from PIL import Image
from medical_reports.ocr import English
from medical_reports.image_processing import prepare
from medical_reports.geometry import align
from medical_reports.reconstruction import orientation
from tests.reconstruction_data import OUT,raster


def compare():
    engine=English()
    results=[]
    try:
        for i in (0,1,4,5,7,8,9,10):
            d=json.loads((OUT/"frozen.json").read_bytes())[i]
            data=raster(d)
            with Image.open(BytesIO(data)) as raw, prepare(data,"png") as standard:
                info=orientation(standard,engine)
                start=perf_counter()
                with align(standard,info) as adaptive:
                    elapsed=round((perf_counter()-start)*1000,2)
                    result=dict(id=i,reconstruction_ms=elapsed)
                    for key,frame in [("raw",raw),("standard",standard),("adaptive",adaptive)]:
                        text,confidence=engine.recognize(frame)
                        result[key]=dict(confidence=confidence,exact_numeric_tokens=sum(
                            row[1] in text.split() for row in d["rows"]))
                    if i in (1,4,5):
                        raw.save(OUT/f"original-{i}.png")
                        adaptive.save(OUT/f"reconstructed-{i}.png")
                    results.append(result)
    finally:
        engine.close()
    (OUT/"comparison.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__=="__main__":
    compare()
