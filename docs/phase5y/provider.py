"""Isolated integration check. Explicit free tier and consent required for live calls."""
import json
import sys
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from app import app
import groq_ai
from accounts import allow_ai
from tests import form_client
from providers import Quota, Unavailable


def exercise(mode, provider):
    client = form_client(app)
    original = groq_ai.post_json
    calls = []
    rows = []
    permitted = False
    failures = []

    def transport(*args, **kwargs):
        calls.append(mode)
        if not permitted or not allow_ai():
            raise PermissionError("Unexpected outbound request")
        if mode == "live":
            if len(calls)>2 or failures:
                raise PermissionError("Probe halted")
            try:
                return original(*args, **kwargs)
            except Exception as exc:
                failures.append(groq_ai.diagnostic(exc))
                raise
        if mode == "invalid":
            return {"choices":[{"finish_reason":"stop","message":{"content":"invalid"}}]}
        if mode == "quota":
            raise Quota()
        raise Unavailable()

    with patch.object(groq_ai, "post_json", transport), patch.dict(app.extensions, ai=provider, drugs=None):
        def new():
            return client.post("/api/new", json={}).json["id"]

        def send(cid, turn, message, case, blocked=False):
            nonlocal permitted
            permitted = not blocked and case in ("overview","follow-up")
            before = len(calls)
            start = perf_counter()
            r = client.post("/api/chat", json=dict(conversation=cid, turn=turn, message=message,
                            id=str(uuid4())), headers={"X-Disable-AI":"1"} if blocked else {})
            assert r.status_code == 200, r.status_code
            result = r.json
            sources = result["sources"]
            assert all(urlsplit(src["url"]).scheme=="https" and urlsplit(src["url"]).hostname=="medlineplus.gov"
                       for src in sources)
            row = dict(case=case,ms=round((perf_counter()-start)*1000,1),mode=result["mode"],
                       level=result["level"],calls=len(calls)-before,
                       sources=[s["title"] for s in sources])
            rows.append(row)
            if blocked or case=="emergency":
                assert row["calls"]==0
            if case=="emergency":
                assert result["level"]=="emergency" and result["action"]
            else:
                assert sources and result["answer"]
                assert any("dengue" in src["title"].lower() for src in sources)
            if mode!="live" or blocked:
                assert row["mode"]!="ai"
            return result

        send(new(),0,"What is dengue?","opt-out",True)
        send(new(),0,"I have crushing chest pain and cannot breathe","emergency")
        cid=new()
        send(cid,0,"What is dengue?","overview")
        if not failures:
            send(cid,1,"What are the symptoms?","follow-up")
        if mode=="quota":
            assert len(calls)==1
        elif mode!="live":
            assert len(calls)>=1
        return dict(rows=rows,stats=dict(provider.stats),failures=failures)


if __name__=="__main__":
    live = sys.argv[1:] == ["--consent-synthetic-groq"]
    if live:
        issue=groq_ai.configuration_issue(app.config)
        if issue:
            raise SystemExit(issue)
        data={"live":exercise("live",app.extensions["ai"])}
    else:
        from tests.test_free import CFG
        data={mode:exercise(mode,groq_ai.Groq(CFG)) for mode in ("unavailable","quota","invalid")}
    output=HERE/("groq.json" if live else "fallback.json")
    output.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print(json.dumps(data))
