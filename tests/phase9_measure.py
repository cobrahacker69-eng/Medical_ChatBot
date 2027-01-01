"""Isolated synthetic performance probe. Never use a running application or hosted credentials."""
import os
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from uuid import uuid4
from unittest.mock import patch
from statistics import median

for name in ("MEDINSIGHT_AUTH_ENABLED", "MEDINSIGHT_DATABASE_ENABLED", "MEDINSIGHT_MEDLINE",
             "MEDINSIGHT_DRUGS", "MEDINSIGHT_GOOGLE_ENABLED"):
    os.environ[name] = "0"
os.environ["MEDINSIGHT_AI"] = "off"

start = perf_counter()
from app import app
from operations import shutdown, snapshot
from tests import form_client
from tests.final_matrix import FROZEN, render, measure
from providers import Unavailable

def elapsed(t):
    return round(1000*(perf_counter()-t),2)


def turn(arg):
    client, script = arg
    cid = client.post("/api/new",json={}).json["id"]
    t = perf_counter()
    r = client.post("/api/chat",json=dict(conversation=cid, turn=0, id=str(uuid4()), message=script))
    latency = elapsed(t)
    assert r.status_code == 200
    return latency


if __name__ == "__main__":
    report = {"importAndFixtureMs":elapsed(start)}
    clients = [form_client(app) for _ in range(4)]
    jobs = list(zip(clients, ["I have a cough","What is a seizure?","Find a clinic","I have chest pain"]))
    with ThreadPoolExecutor(4) as pool:
        t = perf_counter()
        report["fourChatsMs"] = list(pool.map(turn,jobs))
        report["batchMs"] = elapsed(t)
    with patch.object(app.extensions["references"],"select",side_effect=Unavailable()):
        report["injectedOutageMs"] = turn(jobs[0])
    docs = []
    for doc in json.loads(FROZEN.read_bytes())[:4]:
        body, ext = render(doc)
        sample = measure(doc,body,ext)
        docs.append({k:sample[k] for k in ("id","kind","ms","peak","accepted")})
    report["development"] = docs
    report["reportMedianMs"] = median(x["ms"] for x in docs)
    t = perf_counter()
    shutdown(app)
    report["shutdownHookMs"] = elapsed(t)
    report["counts"] = snapshot()["counts"]
    Path("docs/phase9/performance.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(report)
