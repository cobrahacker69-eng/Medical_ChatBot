"""Deterministic fictional fixtures. Never seed from user documents."""
import hashlib
import json
import random
from pathlib import Path

OUT = Path("docs/phase6/phase6d1")
NAMES = ("Haemoglobin|Hemoglobin|RBC|WBC|Platelet count|Haematocrit|MCV|MCH|MCHC|HbA1c|"
         "Fasting glucose|Random glucose|Cholesterol|LDL|HDL|Triglycerides|Creatinine|Urea|"
         "ALT|AST|ALP|Total bilirubin|TSH|T3|T4|Sodium|Potassium|Calcium|Vitamin D|Vitamin B12").split("|")
UNITS = "mg/dL g/dL mmol/L mEq/L IU/L U/L ng/mL pg/mL µg/dL µIU/mL cells/µL ×10³/µL ×10⁶/µL %".split()
KINDS = "pdf scan png jpeg low sideways skew columns grid missing ambiguous wrapped repeat shadow mixed".split()


def fixtures():
    docs = []
    for i in range(60):
        rng = random.Random(61000+i)
        kind = KINDS[i%15]
        rows = []
        for j,name in enumerate(rng.sample(NAMES,5)):
            value = rng.choice(["","-","<",">",""])+str(rng.randint(1,160))+"."+str(rng.randint(10,99))
            unit = rng.choice(UNITS)
            if kind=="missing":
                if j==1:
                    value=""
                if j==3:
                    unit=""
            if kind=="ambiguous" and j==2:
                value="1O.5"
            if kind=="wrapped" and j==0:
                name="Fasting glucose"
            rows.append([name,value,unit,"2-90","H" if j==4 else ""])
        rows.append(["Nitrite",rng.choice(["Positive","Negative","Not detected","Detected"]),"","Negative",""])
        docs.append(dict(id=i,split="dev" if i<30 else "holdout",kind=kind,rows=rows))
    return docs


if __name__=="__main__":
    data=json.dumps(fixtures(),indent=2).encode()
    with (OUT/"fixtures.json").open("xb") as f:
        f.write(data)
    print(hashlib.sha256(data).hexdigest())
