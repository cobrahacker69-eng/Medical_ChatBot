"""One explicitly requested free synthetic check using the standard guest consent gate."""
from pathlib import Path
import sys
from time import perf_counter
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from app import app
from tests import form_client
from groq_ai import Groq

if __name__=="__main__":
    if not app.config["FREE_CONFIRMED"] or not isinstance(app.extensions["ai"],Groq):
        raise SystemExit("Free configuration unavailable. No request sent.")
    client=form_client(app)
    start=perf_counter()
    response=client.post("/api/chat",json={"id":str(uuid4()),"conversation":str(uuid4()),
                                          "turn":0,"message":"What is dengue?"})
    result=response.get_json() or {}
    print("HTTP",response.status_code,"mode",result.get("mode"),
          "seconds",round(perf_counter()-start,3),"verified dengue link",
          any(s["url"]=="https://medlineplus.gov/dengue.html" for s in result.get("sources",[])))
    if result.get("mode")!="ai":
        print("No verified live selection. No retry.")
