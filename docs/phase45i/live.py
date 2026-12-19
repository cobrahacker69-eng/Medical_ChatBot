"""Free profile only. Persist counters, never transport bodies."""
import runpy, json, time
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
here=Path(__file__).resolve().parent
probe=runpy.run_path(str(here.parent/"phase45g"/"probe.py"))
app=probe["app"]
groq=probe["groq_ai"]
available=probe["models"]()
assert app.config["FREE_CONFIRMED"] and app.config["GROQ_MODEL"] in available
client=probe["form_client"](app)
post=groq.post_json
rows=[]
def measure(*args,**kwargs):
    assert probe["allow_ai"]()
    started=time.perf_counter()
    try:
        response=post(*args,**kwargs)
        usage=response.get("usage",{})
        row.update(input=usage.get("prompt_tokens"),output=usage.get("completion_tokens"))
        return response
    finally:
        row["provider_ms"]=round(1000*(time.perf_counter()-started))
with patch.object(groq,"post_json",measure):
    for message,topic in [("What is asthma in simple words?","asthma"),("My ear hurts since breakfast today","ear"),("What is malaria in plain language?","malaria")]:
        row={"topic":topic}
        cid=client.post("/api/new",json={}).json["id"]
        start=time.perf_counter()
        reply=client.post("/api/chat",json=dict(conversation=cid,id=str(uuid4()),turn=0,message=message)).json
        row.update(ms=round(1000*(time.perf_counter()-start)),mode=reply["mode"],
                   titles=[s["title"] for s in reply["sources"]],question=reply.get("question"))
        rows.append(row)
        if "provider_ms" in row and not row.get("output"): break
report=dict(model=app.config["GROQ_MODEL"],available=available,rows=rows)
(here/"live.json").write_text(json.dumps(report,indent=2))
print(report)
