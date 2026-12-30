"""Compare old literal errors with the fresh gated output on unchanged 6D.1 pixels."""
from tests.precision_eval import measure,OUT,json
from tests.ocr_matrix import OUT as earlier,source


if __name__=="__main__":
    cases=json.loads((earlier/"fixtures.json").read_bytes())
    failures=json.loads((earlier/"holdout.json").read_bytes())
    results=[]
    for index in (40,49,50,55):
        case=cases[index]
        current=measure(case,*source(case["kind"],case["rows"]))
        current["old_errors"]=next(d["failures"] for d in failures if d["id"]==index)
        results.append(current)
    (OUT/"history.json").write_text(json.dumps(results,indent=2)+"\n")
