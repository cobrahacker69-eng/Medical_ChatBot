"""Offline synthetic conversations and unchanged original replay."""
from pathlib import Path
import sys, json, statistics, runpy
from time import perf_counter
from unittest.mock import patch
from flask import Flask

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from chat import Conversation, respond
from evidence import LocalReferences


def measure():
    app = Flask(__name__)
    app.config["AI"] = "off"
    app.extensions.update(ai=None,references=LocalReferences())
    rows, times = [], []
    split = "dev"
    with app.app_context(), patch("socket.socket.connect",side_effect=AssertionError):
        for line in (HERE/"scenarios.txt").read_text().splitlines():
            if line=="holdout":
                split=line
                continue
            kind,expected,script = line.split("|")
            state = Conversation()
            questions = []
            for message in script.split(">"):
                start = perf_counter()
                reply = respond(state,message)
                times.append((perf_counter()-start)*1000)
                if reply["question"]:
                    questions.append((state.active_id,reply["question"]))
            if kind=="switch":
                ok = bool(state.archived and "duration" not in state.details and
                          any(m["symptom"]==expected for m in state.observations))
            elif kind=="emergency":
                ok = reply["level"]==expected and not reply["sources"] and not reply["question"]
            elif kind=="evidence":
                ok = {s["title"] for s in reply["sources"]}=={expected}
            elif kind=="clarify":
                ok = state.pending==expected and bool(reply["question"])
            else:
                key,value=expected.split("=")
                ok = value in state.details.get(key,"")
            rows.append(dict(split=split,kind=kind,script=script,passed=ok,
                             repeats=len(questions)-len(set(questions)),questions=len(questions)))
    for part in ("dev","holdout"):
        subset=[r for r in rows if r["split"]==part]
        print(part, sum(r["passed"] for r in subset),len(subset),
              [r["script"] for r in subset if not r["passed"]])
    timing=dict(median=statistics.median(times),p95=statistics.quantiles(times,n=100)[94])
    print(timing,sum(r["repeats"] for r in rows),sum(r["questions"] for r in rows))
    (HERE/"metrics.json").write_text(json.dumps(dict(turn_ms=timing,rows=rows),indent=2))


if __name__=="__main__":
    measure()
    replay = runpy.run_path(str(HERE.parent/"phase45b"/"evaluate.py"))["evaluate"]
    replay.__globals__["HERE"] = HERE
    replay()
