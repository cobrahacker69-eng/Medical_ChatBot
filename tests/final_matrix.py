"""Independent synthetic rerun. Keep every row, including collision controls."""
from pathlib import Path
from hashlib import sha256
import json
import sys
from tests import precision_data as source
from tests.precision_summary import score
from tests.precision_eval import measure
from tests.reading_fixtures import report, MARKUP

OUT = Path("docs/phase6/final")
FROZEN = OUT/"frozen.json"


def render(d):
    if d["kind"] != "multipage":
        return source.render(d)
    head = "Test|Result|Unit|Range|Flag\n"
    return report(tuple(MARKUP+"\n"+head+"\n".join("|".join(r) for r in rows)
                        for rows in (d["rows"][:3], d["rows"][3:]))), "pdf"


def freeze():
    cases = []
    for d in source.create():
        i = d["id"]
        if i >= 40:
            break
        for r in d["rows"]:
            if r[1] and not r[1][0].isalpha():
                r[1] = r[1].translate(str.maketrans("0123456789","7890123456"))
        if i in (12,32):
            d["kind"] = "multipage"
        d["sha"] = sha256(render(d)[0]).hexdigest()
        cases.append(d)
    raw = json.dumps(cases, indent=2).encode()
    with FROZEN.open("xb") as f:
        f.write(raw)
    (OUT/"digest.txt").write_text(sha256(raw).hexdigest()+"\n")


def evaluate(mode):
    raw = FROZEN.read_bytes()
    assert sha256(raw).hexdigest() == (OUT/"digest.txt").read_text().strip()
    records = []
    for d in json.loads(raw):
        if (d["id"] >= 20) != (mode == "holdout"):
            continue
        body, ext = render(d)
        assert sha256(body).hexdigest() == d["sha"]
        records.append(measure(d, body, ext))
    result = dict(metrics=score(records), records=records)
    (OUT/(mode+".json")).write_text(json.dumps(result, indent=2)+"\n")
    print(result["metrics"])


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "freeze":
        freeze()
    elif mode in ("baseline","development","holdout"):
        evaluate(mode)
