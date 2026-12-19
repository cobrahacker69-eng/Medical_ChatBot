import json, math, statistics
from pathlib import Path
d=Path(__file__).resolve().parent
def read(key):
    return json.loads((d/(key+".json")).read_text())
def stats(xs):
    return [len(xs),round(statistics.median(xs),3),sorted(xs)[math.ceil(.95*len(xs))-1]]
b=read("browser")
pages=b["stats"]
summary={"layout":len(pages),"overflow":sum(bool(row["overflow"]) for row in pages),
         "label_flags":sum(bool(row["labels"]) for row in pages),"errors":b["errors"],
         "dom":{k:stats([row["dom"] for row in pages if row["name"]==k]) for k in ("chat","dashboard","care","reports","sign-in")}}
for key in ["initial","holdout","reserve","blind","dev-checkpoint","holdout-checkpoint","last"]:
    rows=read(key)
    summary[key]={k:sum(r[k] for r in rows) for k in ("pass_contract","fp","fn","emergency_action","repeat","reassurance","recommendation")}
    summary[key].update(multi=sum(len(r["trace"])>1 for r in rows),
        multi_emergency=sum(len(r["trace"])>1 and r["emergency_action"] for r in rows),
        retained=sum(len(r["trace"])>1 and r["trace"][0]["level"]=="emergency" and r["emergency_action"] for r in rows),
        latency=stats([t["ms"] for r in rows for t in r["trace"]]))
(root:=d/"summary.json").write_text(json.dumps(summary,indent=2))
print(summary["dom"],summary["last"],summary["layout"],summary["label_flags"])
print(summary["dev-checkpoint"],summary["holdout-checkpoint"])
print("offline",stats([t["ms"] for key in ("dev-checkpoint","holdout-checkpoint","last") for r in read(key) for t in r["trace"]]))
