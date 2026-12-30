"""Post-run field error inventory. Does not change the recognizer."""
from collections import Counter
from tests.precision_data import OUT,json


def inventory():
    records=json.loads((OUT/"holdout.json").read_bytes())
    summary=Counter()
    failures=[]
    for d in records:
        for i,row in enumerate(d["rows"],1):
            if not row["actual"]:
                summary["withheld_"+d["kind"]]+=1
                continue
            for j,key in enumerate(("name","value","unit","interval","flag")):
                expected,got=row["expected"][j],row["actual"][j]
                if not expected and not got:
                    continue
                warning=any(s.startswith(key+" ") for s in row["signals"])
                conflict=row["checks"].get(key,{}).get("different",False)
                label=key+("_error" if expected!=got else "_correct")
                summary[label]+=1
                summary[label+"_signal"]+=int(warning)
                summary[label+"_conflict"]+=int(conflict)
                if expected!=got:
                    failures.append(dict(id=d["id"],row=i,kind=d["kind"],field=key,
                        literal=expected,read=got,warning=warning,conflict=conflict))
    (OUT/"field_errors.json").write_text(json.dumps(dict(counts=summary,errors=failures),indent=2)+"\n")
    print(summary)


if __name__=="__main__":
    inventory()
