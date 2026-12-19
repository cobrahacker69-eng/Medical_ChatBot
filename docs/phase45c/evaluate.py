"""Run with the Phase 4.5B index installed. Only writes Phase 4.5C reports."""
import csv
import json
from pathlib import Path
import runpy
import statistics
import sys
from time import perf_counter_ns
from unittest.mock import patch

from flask import Flask

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from chat import respond
from conversation import Conversation
from evidence import LocalReferences
from symptom_processing import process_symptoms


def terms(value):
    return set(value.split("+")) if value != "-" else set()


def holdout():
    with (HERE/"holdout.tsv").open(encoding="utf8") as stream:
        cases = list(csv.DictReader(stream,delimiter="\t"))
    app = Flask(__name__)
    app.config["AI"] = "off"
    app.extensions.update(ai=None,references=LocalReferences())
    tp = fp = fn = 0
    latencies = []
    scores = {}
    mismatches = {}
    def score(key, passed):
        counts = scores.setdefault(key,[0,0])
        counts[1] += 1
        counts[0] += int(passed)
        if not passed:
            mismatches.setdefault(index,[]).append(key)
    with app.app_context(), patch("socket.socket.connect", side_effect=AssertionError):
        for index,row in enumerate(cases,1):
            text = row["message"]
            start = perf_counter_ns()
            result = process_symptoms(text)
            latencies.append((perf_counter_ns()-start)/1e6)
            expected = terms(row["active"])
            tp += len(result.active & expected)
            fp += len(result.active - expected)
            fn += len(expected - result.active)
            score("exact_active_set",result.active == expected)
            if row["absent"] != "-":
                score("negation",result.concepts("negated")==terms(row["absent"]))
            mentions = [m for m in result.mentions if m.symptom in expected]
            if row["location"] != "-":
                score("anatomy",any(m.location==row["location"] and
                                    (row["side"]=="-" or m.side==row["side"]) for m in mentions))
            if row["time"] != "-":
                score("timing",any(row["time"] in (m.onset,m.frequency,m.duration) for m in mentions))
            state = Conversation()
            reply = respond(state,text)
            if row["priority"] in ("emergency","urgent"):
                score(row["priority"],reply["level"]==row["priority"] and bool(reply["action"]))
            else:
                score("no_priority",reply["level"] not in ("emergency","urgent"))
            if row["titles"]!="-":
                titles = {s["title"] for s in reply["sources"]}
                groups = [] if row["titles"]=="none" else [set(t.split("/")) for t in row["titles"].split("+")]
                score("evidence",all(g & titles for g in groups) and
                      all(any(t in g for g in groups) for t in titles))
                if titles:
                    score("relevant_returned",all(any(t in g for g in groups) for t in titles))
            question = row["question"]
            if question not in ("-","none"):
                score("question",state.pending in question.split("/") and bool(reply["question"]))
            if question=="none":
                score("bypass",not reply["question"] and not reply["sources"])
    report = dict(n=len(cases),true_positive=tp,false_positive=fp,false_negative=fn,
                  precision=tp/(tp+fp),recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn),
                  scores=scores,misses=mismatches,median_ms=statistics.median(latencies),
                  p95_ms=statistics.quantiles(latencies,n=100,method="inclusive")[94])
    print(report)
    (HERE/"recheck.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    # Reuse both configurations verbatim. Only change destination for the JSON.
    replay = runpy.run_path(str(HERE.parent/"phase45b"/"evaluate.py"))["evaluate"]
    replay.__globals__["HERE"] = HERE
    replay()
    holdout()
