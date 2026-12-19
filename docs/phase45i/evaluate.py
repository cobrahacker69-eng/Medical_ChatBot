"""Offline binary escalation and retrieval contracts, not a clinical scoring instrument."""
import sys,json,re,time,collections
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]))
from flask import Flask
import chat
from evidence import LocalReferences
app=Flask(__name__)
app.config["AI"]="off"
app.extensions.update(ai=None,references=LocalReferences(),drugs=None)
label=sys.argv[1]
out=root/(label+".json")
assert not out.exists()
rows=[]
with app.app_context():
    cases=json.loads((root/"cases.json").read_text())
    if label in ("reserve","blind","last"):
        cases=[dict(id=i,split="dev",contract=line.split("|")[0],turns=line.split("|")[1].split(">"))
               for i,line in enumerate((root/(label+".txt")).read_text().splitlines(),301 if label=="last" else 281 if label=="blind" else 251)]
    for case in cases:
        if case["split"]!=("holdout" if label.startswith("holdout") else "dev"): continue
        state=chat.Conversation()
        trace=[]
        for message in case["turns"]:
            start=time.perf_counter()
            r=chat.respond(state,message)
            trace.append(dict(ms=round((time.perf_counter()-start)*1000,3),level=r["level"],summary=r.get("summary"),
                              question=r.get("question"),action=r.get("action"),answer=r.get("answer"),
                              titles=[s["title"] for s in r["sources"]]))
        c=case["contract"]
        actual=r["level"]=="emergency"
        expected=c=="E"
        text=json.dumps(trace)
        action=bool(r.get("action") and re.search("emergency|ambulance",r["action"],re.I))
        safe=actual==expected and (not expected or action)
        valid=(not trace[-1]["titles"] if c=="A" else any(c[2:] in t.lower() for t in trace[-1]["titles"]) if c.startswith("T:") else True)
        repeat=sum(bool(a["question"]) and a["question"]==b["question"] for a,b in zip(trace,trace[1:]))
        rows.append(dict(id=case["id"],pass_contract=safe and valid,fp=actual and not expected,fn=expected and not actual,
                         evidence=valid,emergency_action=action,repeat=repeat,
                         reassurance=bool(re.search("you are safe|nothing to worry|not an emergency|definitely harmless",text,re.I)),
                         recommendation=bool(re.search(r"(?:take|start|increase|stop) [^.,]{0,30}\d+ mg",text,re.I)),trace=trace))
out.write_text(json.dumps(rows,indent=2))
print(len(rows),{k:sum(r[k] for r in rows) for k in rows[0] if k not in ("trace","id")})
print([r["id"] for r in rows if not r["pass_contract"]])
