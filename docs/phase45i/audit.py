"""Local read-only checks. Never print matched secret values."""
from pathlib import Path
import sys,json,sqlite3,hashlib,platform,subprocess,re,statistics,time,math,tempfile,ctypes
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]))
import knowledge,chat
from app import app
from tests import form_client
from symptom_processing import process_symptoms
from emergency_detector import detect_emergency
from unittest.mock import patch
from local_demo import Window
from uuid import uuid4
data={"os":platform.platform(),"python":platform.python_version()}
db=sqlite3.connect(knowledge.DB.as_uri()+"?mode=ro",uri=True)
url,digest,date,_,credit=db.execute("select * from release").fetchone()
archive=knowledge.DB.parent/url.split("/")[-1]
data.update(integrity=db.execute("pragma integrity_check").fetchall(),foreign_keys=db.execute("pragma foreign_key_check").fetchall(),
            tables={t:db.execute(f"select count(*) from {t}").fetchone()[0] for t in ("topic","passage","passage_search","search")},
            release=date,credit=credit,archive_match=hashlib.sha256(archive.read_bytes()).hexdigest()==digest,
            invalid_urls=sum(not knowledge.URL.fullmatch(url) for url, in db.execute("select url from topic")),
            orphaned=db.execute("select count(*) from passage p left join topic t on t.id=p.topic where t.id is null or trim(p.body)=''").fetchone()[0])
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/"absent.db"
    for label in ("missing","corrupt"):
        if label=="corrupt":p.write_bytes(b"not an index"*100)
        lib=knowledge.Library(p)
        data[label]=not lib.available() and not lib.search("asthma")
paths=subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z"]).decode().split("\0")
files=[Path(p) for p in paths if p and Path(p).is_file()]
data["inventory"]=len(files)
data["excluded_candidates"]=[str(p) for p in files if p.suffix in {".zip",".sqlite",".dpapi",".pem",".pfx",".key",".geojson"} or ".venv" in p.parts or p.name==".env"]
pattern=re.compile(rb'(?:gsk_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{36,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----|postgres(?:ql)?://[^\s:/]+:[^@\s]{10,}@|eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})')
data["review_paths"]=[str(p) for p in files if pattern.search(p.read_bytes())]
data["png_count"]=sum(p.suffix==".png" for p in files)
def stats(samples):
    return dict(n=len(samples),median=round(statistics.median(samples),3),p95=round(sorted(samples)[math.ceil(.95*len(samples))-1],3))
def elapsed(fn):
    start=time.perf_counter()
    fn()
    return (time.perf_counter()-start)*1000
data["startup"]=stats([elapsed(lambda:subprocess.run([sys.executable,"-c","from app import app; assert app.test_client().get('/').status_code==200"],check=True)) for _ in range(7)])
lib=knowledge.Library()
for key,fn in [("search",lambda:lib.search("asthma")),("symptoms",lambda:process_symptoms("My ear hurts and I have fever")),
               ("safety",lambda:detect_emergency("I have severe chest pain"))]:
    data[key]=stats([elapsed(fn) for _ in range(100)])
def request(i):
    client=form_client(app)
    cid=client.post("/api/new",json={}).json["id"]
    result=client.post("/api/chat",json=dict(conversation=cid,id=str(uuid4()),turn=0,message="My ear hurts" if i%2 else "I cannot breathe"))
    assert result.status_code==200 and (result.json["level"]=="emergency")== (i%2==0)
    assert len(client.get("/api/conversations").json["items"])==1
with patch.dict(app.extensions,ai=None,requests=Window(1000),chats=chat.Chats()):
    with ThreadPoolExecutor(4) as pool:
        data["four_workers"]=stats(list(pool.map(lambda i:elapsed(lambda:request(i)),range(40))))
class Counters(ctypes.Structure):
    _fields_=[("size",ctypes.c_ulong),("faults",ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in "peak rss a b c d e f".split()]
m=Counters()
if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(m),ctypes.sizeof(m)):
    data.update(peak_mib=round(m.peak/1048576,1),working_mib=round(m.rss/1048576,1))
(root/"audit.json").write_text(json.dumps(data,indent=2))
print(data)
