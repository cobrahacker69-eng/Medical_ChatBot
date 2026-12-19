"""Frozen offline end-to-end comparison. No external calls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
import statistics
import sys
from time import perf_counter_ns
from unittest.mock import patch

from flask import Flask

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
import chat
from evidence import LocalReferences, NOTES
from knowledge import DB, normalize


def measure(mode, split):
    app = Flask(__name__)
    app.config["AI"] = "off"
    refs = LocalReferences()
    refs.strategy = mode
    app.extensions.update(ai=None,references=refs)
    with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as db:
        urls = {normalize(t):u for t,u in db.execute("SELECT title,url FROM topic")}
    saved = {normalize(t):"https://medlineplus.gov/"+s+".html" for t,(s,_) in NOTES.items()}
    inputs = (HERE/"scenarios.txt").read_bytes()
    results = []
    scores = Counter()
    retrieve = chat.retrieve
    def timed(*args):
        start = perf_counter_ns()
        candidates, notices = retrieve(*args)
        row["retrieve_ms"] = (perf_counter_ns()-start)/1e6
        offered.extend(candidates)
        return candidates, notices
    with app.app_context(),patch.object(chat,"retrieve",timed),patch("socket.socket.connect",side_effect=AssertionError):
        for line in inputs.decode().splitlines():
            if not line.startswith(split+"|"):
                continue
            _,labels,keywords,*messages = line.split("|")
            groups = [] if labels in ("-","!") else [set(map(normalize,g.split("/"))) for g in labels.split("+")]
            for message in messages:
                offered = []
                row = {"input":message}
                start = perf_counter_ns()
                reply = chat.respond(chat.Conversation(),message)
                row["response_ms"] = (perf_counter_ns()-start)/1e6
                sources = reply["sources"]
                titles = [normalize(s["title"]) for s in sources]
                row["titles"] = titles
                results.append(row)
                if labels=="!":
                    scores["priority_n"] += 1
                    scores["priority_ok"] += int(reply["level"] in ("urgent","emergency") and not titles and "retrieve_ms" not in row)
                    continue
                if not groups:
                    scores["negative_n"] += 1
                    scores["abstain"] += int(not titles)
                else:
                    scores["positive_n"] += 1
                    ranks = [i+1 for i,t in enumerate(titles[:3]) if any(t in g for g in groups)]
                    scores["top1"] += int(1 in ranks)
                    scores["rr"] += 1/min(ranks) if ranks else 0
                    scores["p3"] += len(ranks)/3
                    scores["r3"] += sum(bool(g.intersection(titles[:3])) for g in groups)/len(groups)
                for s,t in zip(sources,titles):
                    scores["citations"] += 1
                    used = [p for p in offered if p["url"]==s["url"] and p["text"] in reply["answer"]]
                    expected = saved if s["origin"]=="Saved educational note" else urls
                    scores["valid"] += int(bool(used) and expected.get(t)==s["url"])
                    scores["irrelevant"] += int(not any(t in g for g in groups))
                    for p in used:
                        scores["passages"] += 1
                        scores["anchored"] += int(any(t in g and word in p["text"].casefold()
                                                     for g,word in zip(groups,keywords.split("+"))))
    summary = {k:round(scores[k]/scores[n],4) for n,keys in (
        ("positive_n",("top1","rr","p3","r3")),("negative_n",("abstain",)),("priority_n",("priority_ok",)),
        ("citations",("valid","irrelevant")),("passages",("anchored",))) for k in keys}
    for field in ("retrieve_ms","response_ms"):
        values = [r[field] for r in results if field in r]
        summary[field] = [round(statistics.median(values),3),round(statistics.quantiles(values,n=100,method="inclusive")[94],3)]
    print(mode,split,len(results),summary)
    path = HERE/f"{mode}-{split}.json"
    path.write_text(json.dumps(dict(dataset=hashlib.sha256(inputs).hexdigest(),summary=summary,
                                    counts=scores,rows=results),indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    # Baseline JSON is the measured pre-migration snapshot. Never overwrite it on v2.
    parser.add_argument("mode",choices=("lexical","hybrid","expanded","original"))
    parser.add_argument("--split",choices=("dev","holdout","both"),default="dev")
    args = parser.parse_args()
    if args.mode=="original":
        replay = runpy.run_path(str(HERE.parent/"phase45b"/"evaluate.py"))["evaluate"]
        replay.__globals__["HERE"] = HERE
        replay()
    else:
        for part in (["dev","holdout"] if args.split=="both" else [args.split]):
            measure(args.mode,part)
