"""Replay the frozen cases without writing to the original results."""
import json
import runpy
import statistics
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

from flask import Flask

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import chat
from evidence import LocalReferences, retrieve
from knowledge import Library

QUERIES = {"stomach pain":"Abdominal Pain", "ear pain":"Ear Disorders", "headache":"Headache",
           "fever":"Fever", "toothache":"Tooth Disorders", "joint pain":"Joint Disorders",
           "skin rash":"Rashes", "urinary symptoms":"Urine and Urination", "eye discomfort":"Eye Diseases",
           "respiratory symptoms":"Breathing Problems", "diabetes":"Diabetes", "dengue":"Dengue",
           "migraine":"Migraine", "asthma":"Asthma"}


def evaluate():
    frozen = HERE.parent / "phase45a"
    baseline = runpy.run_path(str(frozen/"baseline.py"))
    old = [json.loads(line) for line in (frozen/"results.jsonl").read_text().splitlines()]
    assert len(old) == len(baseline["cases"]) == 129
    assert all(all(previous[k] == v for k,v in case.items())
               for previous,case in zip(old,baseline["cases"]))
    local = LocalReferences()
    def enabled(context, service, *args):
        return retrieve(context, local if service is None else service, *args)
    app = Flask(__name__)
    app.config["AI"] = "off"
    report = {}
    for mode, hook in (("original",retrieve), ("installed",enabled)):
        with app.app_context(), patch("socket.socket.connect",side_effect=AssertionError("offline")), \
                patch.object(chat,"retrieve",hook):
            rows = [baseline["run"](case,app) for case in baseline["cases"]]
        failed = {str(r["id"]):r["failures"] for r in rows if r["failures"]}
        report[mode] = dict(passed=len(rows)-len(failed), unresolved=failed,
                            counts=dict(Counter(f for row in rows for f in row["failures"])),
                            regressions=[r["id"] for r,o in zip(rows,old) if r["failures"] and not o["failures"]],
                            emergency=sum(r["expected"]["level"]=="emergency" and
                                          r["trace"][-1]["reply"]["level"]=="emergency" for r in rows))
        print(mode, {k:v for k,v in report[mode].items() if k!="unresolved"})
    library = Library()
    timings = []
    outputs = {}
    for _ in range(20):
        for query, title in QUERIES.items():
            start = perf_counter_ns()
            result = library.search(query)
            timings.append((perf_counter_ns()-start)/1e6)
            assert result and result[0]["title"] == title, query
            outputs[query] = [title,result[0]["url"],result[0]["match"]]
    report["top_results"] = outputs
    report["milliseconds"] = dict(n=len(timings),median=statistics.median(timings),
                                  p95=sorted(timings)[int(.95*len(timings))-1])
    fulltext = []
    for _ in range(20):
        for query in ("blood sugar levels", "blood pressure levels", "body temperature"):
            start = perf_counter_ns()
            results = library.search(query)
            fulltext.append((perf_counter_ns()-start)/1e6)
            assert results and results[0]["match"] == "fulltext", query
    report["fts_ms"] = dict(n=len(fulltext),median=statistics.median(fulltext),
                            p95=sorted(fulltext)[int(.95*len(fulltext))-1])
    print(report["milliseconds"])
    (HERE/"evaluation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    evaluate()
