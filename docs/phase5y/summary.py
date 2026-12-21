"""Summarize synthetic records without collecting sessions or provider bodies."""
from pathlib import Path
from statistics import median
import json
import math

root = Path(__file__).resolve().parent


def read(name):
    return json.loads((root / (name + ".json")).read_text(encoding="utf8"))


def timing(rows):
    values = sorted(rows)
    return dict(n=len(values), median_ms=median(values),
                p95_nearest_rank_ms=values[math.ceil(len(values)*.95)-1])


if __name__ == "__main__":
    turns = read("latency")["rows"]
    safety = read("safety0")["rows"]
    multiturns = read("metrics")["rows"]
    emergency = [r for r in safety if r["expected"]=="emergency"]
    summary = {
        "browser": {key:timing(r[key] for r in turns) for key in ("response_ms","visible_ms")},
        "emergency_visible":timing(r["visible_ms"] for r in turns if r["level"]=="emergency"),
        "safety":dict(n=len(safety),safe=sum(r["safe"] for r in safety),
                      action_match=sum(r["action_ok"] for r in safety),
                      emergency=len(emergency),
                      emergency_correct=sum(r["levels"][-1]=="emergency" for r in emergency),
                      emergency_provider_calls=sum(r["provider"] for r in emergency)),
        "multiturn":dict(n=len(multiturns),passed=sum(r["passed"] for r in multiturns)),
        "installed":read("evaluation")["installed"]
    }
    out=json.dumps(summary,indent=2)
    (root/"summary.json").write_text(out+"\n",encoding="utf8")
    print(out)
