"""One consent-gated synthetic request. Never print headers, inputs or upstream bodies."""
import json
import sys
import time
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import groq_ai
from app import app
from accounts import allow_ai
from tests import form_client
from http.client import HTTPSConnection

def models():
    issue=groq_ai.configuration_issue(app.config)
    if issue:
        raise SystemExit(issue)
    conn=HTTPSConnection("api.groq.com",timeout=12)
    try:
        conn.request("GET","/openai/v1/models",headers={"Authorization":"Bearer "+app.config["GROQ_KEY"].strip()})
        response=conn.getresponse()
        print("models HTTP",response.status)
        if response.status!=200:
            return []
        names={item.get("id") for item in json.loads(response.read(262144))["data"] if item.get("active",True)}
        return sorted(names & {"openai/gpt-oss-20b","openai/gpt-oss-120b"})
    except Exception as exc:
        print("catalog unavailable",type(exc).__name__)
        return []
    finally:
        conn.close()

def check():
    available=models()
    print("approved available",available)
    if app.config["GROQ_MODEL"] not in available:
        raise SystemExit(2)
    client=form_client(app)
    cid=client.post("/api/new",json={}).json["id"]
    original=groq_ai.post_json
    def measured(*args,**kwargs):
        assert allow_ai()
        try:
            result=original(*args,**kwargs)
            print("usage",[(k,result.get("usage",{}).get(k)) for k in ("prompt_tokens","completion_tokens")])
            return result
        except Exception as exc:
            print("transport",groq_ai.diagnostic(exc))
            raise
    start=time.perf_counter()
    with patch.object(groq_ai,"post_json",measured):
        r=client.post("/api/chat",json=dict(conversation=cid,id=str(uuid4()),turn=0,message="What is dengue?"))
    print("HTTP",r.status_code,"mode",r.json.get("mode"),"cited",any(s["title"]=="Dengue" for s in r.json.get("sources",[])),
          "ms",round(1000*(time.perf_counter()-start)))
if __name__=="__main__":
    check()
