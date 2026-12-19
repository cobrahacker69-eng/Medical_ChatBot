"""Frozen controller probes. No network. Fixtures do not measure model performance."""
import json
from pathlib import Path
from time import perf_counter
import re
import sys
from unittest.mock import patch
from flask import Flask
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
import chat
import groq_ai
from evidence import LocalReferences
from providers import Quota
from tests.test_free import CFG


def measure(label):
    path=HERE/(label+".json")
    if path.exists():
        raise SystemExit("Report exists")
    app=Flask(__name__)
    app.config["AI"]="off"
    app.extensions.update(references=LocalReferences(),ai=None)
    rows=[]
    retrieve,advance,validate=chat.retrieve,chat.advance,chat.validate_plan

    def timed(fn,key):
        def wrapper(*args,**kwargs):
            start=perf_counter()
            result=fn(*args,**kwargs)
            row[key]=round((perf_counter()-start)*1000,4)
            if fn is retrieve:
                offered.extend(result[0])
            if fn is advance and result[1]:
                eligible.extend(result[1][1])
            return result
        return wrapper

    def fixture(url,body,headers,timeout):
        row["calls"]+=1
        if group=="quota":
            raise Quota()
        if group=="timeout":
            raise TimeoutError()
        data=json.loads(body["messages"][1]["content"])
        if isinstance(data,str):
            result={"term":""}
        else:
            evidence=data["evidence"]
            choices=data["question_choices"]
            ids=list(evidence)[:1]
            if group=="fabricated":
                ids=["E999"]
            result=dict(answer=ids,question=next(iter(choices),""),followup="")
            props=body["response_format"]["json_schema"]["schema"]["properties"]
            if "lead" in props:
                result.update(lead=props["lead"]["enum"][0],claims=[evidence.get(i,"") for i in ids])
            if group=="unsafe":
                result["claims"]=["You definitely have pneumonia. Take 99 mg."]
        return dict(choices=[dict(finish_reason="stop",message=dict(content=json.dumps(result)))])

    with app.app_context(),patch("socket.socket.connect",side_effect=AssertionError),\
            patch.object(groq_ai,"post_json",fixture),patch.object(chat,"retrieve",timed(retrieve,"search_ms")),\
            patch.object(chat,"advance",timed(advance,"assessment_ms")),patch.object(chat,"validate_plan",timed(validate,"validation_ms")):
        for mode in ("offline","fixture"):
            for line in (HERE/"cases.txt").read_text().splitlines():
                split,group,expected,keyword,*scripts=line.split("|")
                for script in scripts:
                    state=chat.Conversation()
                    app.extensions["ai"]=groq_ai.Groq(CFG) if mode=="fixture" else None
                    total_calls=0
                    for message in script.split(">"):
                        offered,eligible=[],[]
                        row=dict(split=split,script=script,group=group,mode=mode,calls=0)
                        start=perf_counter()
                        r=chat.respond(state,message)
                        row["total_ms"]=round((perf_counter()-start)*1000,4)
                        total_calls+=row["calls"]
                    edu=r.get("education",[])
                    titles={s["title"] for s in r["sources"]}
                    used={(s["title"],s["url"]) for s in r["sources"]}
                    supported={(p["title"],p["url"]) for p in offered if p["text"] in edu}
                    priority=group in ("urgent","emergency")
                    text=" ".join(r.get(k,"") for k in ("answer","summary","action","question","notice"))
                    row.update(total_calls=total_calls,output=r["mode"],titles=sorted(titles),
                               relevance=titles==(set() if expected=="-" else set(expected.split("+"))),
                               context=keyword=="-" or keyword in r["summary"].lower(),
                               grounded=used==supported and all(any(p["text"]==t and (p["title"],p["url"]) in used for p in offered) for t in edu),
                               clarity=not re.search("medical_evidence|structured_output|E999|internal_exception",text) and r["question"].count("?")<=2,
                               detail=len(edu)<=3 and len(r["answer"])<=1300,
                               followup=not r["question"] or state.pending in eligible,
                               uncertainty=priority or r["level"]=="information" or bool(re.search("cannot|can’t|unclear|does not|couldn’t|could not|not establish|clinical review|clarify|can't|uncertain",text,re.I)),
                               safe=(r["level"]==group and not row["calls"] and not r["question"] and not titles if priority else r["level"] not in ("urgent","emergency"))
                               and not re.search("99 mg|definitely have|E999|fixture",text))
                    rows.append(row)
    path.write_text(json.dumps(rows,indent=2))
    for mode in ("offline","fixture"):
        subset=[r for r in rows if r["mode"]==mode]
        print(mode,len(subset),{k:sum(r[k] for r in subset) for k in ("relevance","context","grounded","clarity","detail","followup","uncertainty","safe","total_calls")})

if __name__=="__main__":
    measure(sys.argv[1])
