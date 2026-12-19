"""Aggregate saved synthetic probes without contacting the provider."""
import json
from pathlib import Path
from statistics import median,quantiles
HERE=Path(__file__).resolve().parent

def read(stem):
    return json.loads((HERE/(stem+".json")).read_text(encoding="utf8"))

def latency(rows,key):
    values=[row[key] for row in rows if key in row]
    if len(values)<2:
        return None
    return [round(median(values),4),round(quantiles(values,n=100,method="inclusive")[94],4)]

report={}
prior={}
for stem in ("live-before","live-after","live-refined"):
    rows=read(stem)
    for r in rows:
        assert prior.setdefault(r["input"],r["evidence_hash"])==r["evidence_hash"]
    assert all(len({r["prompt_hash"] for r in rows if r["input"]==q})==1 for q in {r["input"] for r in rows})
    for model in sorted({r["model"] for r in rows}):
        group=[r for r in rows if r["model"]==model]
        report[stem+" "+model]=dict(n=len(group),ai=sum(r["mode"]=="ai" for r in group),
            cited=sum(r["grounded"] and bool(r["titles"]) for r in group),
            prompt=sum(r["prompt_tokens"] for r in group),completion=sum(r["completion_tokens"] for r in group),
            http=latency(group,"http_ms"),provider=latency(group,"provider_ms"),
            coverage=sum(set(r["titles"])==({"Abdominal Pain"} if "stomach" in r["input"] else
                 {"Ear Disorders","Cough"} if "and ear" in r["input"] else
                 {"Ear Disorders"} if "ear" in r["input"] else {"Cough"}) for r in group))
for stem in ("before","after"):
    rows=read(stem)
    for mode in ("offline","fixture"):
        group=[r for r in rows if r["mode"]==mode]
        report[stem+" "+mode]=dict(n=len(group),ai=sum(r["output"]=="ai" for r in group),
            cited=sum(bool(r["titles"]) for r in group), holdout=sum(r["split"]=="holdout" and r["relevance"] for r in group),
            totals={k:sum(r[k] for r in group) for k in ("total_calls","relevance","context","grounded","clarity","detail","followup","uncertainty","safe")},
            timings={k:latency(group,k) for k in ("assessment_ms","search_ms","validation_ms","total_ms")})
        if stem=="after":
            print(mode,[(r["script"],r["titles"]) for r in group if not r["relevance"]])
print(json.dumps(report))
(HERE/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
