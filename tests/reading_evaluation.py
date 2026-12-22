"""Runtime-only fictional samples. Persist aggregate counts and timings only."""
import json
import os
from pathlib import Path
import re
from subprocess import Popen
from threading import Event
from time import perf_counter
from unittest.mock import patch

from medical_reports.extraction import run
from tests.reading_fixtures import PAGES, SAMPLE, photo, report

OUT = Path("docs/phase6/phase6c")
TOKENS = {
    "numbers": r"[-+]?\d+(?:\.\d+)?",
    "decimals": r"-?\d+\.\d+",
    "inequalities": r"[<>]",
    "units": r"mg/dL|µg/mL|%|mm²",
    "ranges": r"0\.5-2\.0|<1\.0|9\.0-10\.0|-3\.0-0\.0",
    "negative": r"-2\.5",
}


def distance(a, b):
    previous = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j]+1, current[-1]+1, previous[j-1]+(x != y)))
        previous = current
    return previous[-1]


def compare(pairs):
    out = {}
    for name, split in (("character",list), ("word",str.split)):
        errors = sum(distance(split(a),split(b)) for a,b in pairs)
        total = sum(len(split(a)) for a,_ in pairs)
        out[name] = dict(errors=errors, total=total, rate=round(errors/total,5))
    out["pages"] = [sum(bool(b.strip()) for _,b in pairs),len(pairs)]
    for name, pattern in TOKENS.items():
        matched = total = 0
        for a,b in pairs:
            left, right = re.findall(pattern,a), re.findall(pattern,b)
            total += len(left)
            # Longest common subsequence counts ordered exact tokens, including repeats.
            prev = [0]*(len(right)+1)
            for x in left:
                cur = [0]
                for j,y in enumerate(right,1):
                    cur.append(prev[j-1]+1 if x==y else max(prev[j],cur[-1]))
                prev = cur
            matched += prev[-1]
        out[name] = [matched,total]
    return out


def measure():
    samples, accuracy = {}, {}
    def trial(label, kind, body, count=1):
        sample = {"input_bytes":len(body)}
        class Worker(Popen):
            def __exit__(self, *args):
                if os.name == "nt":
                    import ctypes as c
                    class Counters(c.Structure):
                        _fields_ = [("size",c.c_ulong),("faults",c.c_ulong),
                                    ("peak",c.c_size_t),("rest",c.c_size_t*7)]
                    info = Counters()
                    info.size = c.sizeof(info)
                    if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(int(self._handle)),
                                                           c.byref(info),info.size):
                        sample["peak_bytes"] = info.peak
                return super().__exit__(*args)
        with patch("subprocess.Popen",Worker):
            start = perf_counter()
            rows = run(body,kind,count,Event())
            sample["ms"] = round((perf_counter()-start)*1000,1)
            sample["wire_bytes"] = len(json.dumps(rows,ensure_ascii=False).encode())
            samples.setdefault(label,[]).append(sample)
            return rows

    pdf = report()
    scan = report(("",), (1,))
    png = photo()
    for _ in range(3):
        trial("startup","startup",b"")
        trial("one","pdf",pdf)
        trial("preparation","preprocess",png)
        trial("render","render",scan)
        single = trial("png","png",png)
        scanned = trial("scan","pdf",scan)
        assert single[0][2] and scanned[0][2]
    direct = (SAMPLE,PAGES[1],PAGES[3])
    rows = trial("three","pdf",report(direct),3)
    accuracy["direct"] = compare(list(zip(direct,[r[0] for r in rows])))
    mixed = trial("mixed","pdf",report(PAGES,(4,5),(4,)),5)
    assert len(mixed)==5 and not mixed[2][0] and mixed[3][0] and mixed[3][2] and mixed[4][2]
    accuracy["scan"] = compare([(SAMPLE,scanned[0][2])])
    images = [(SAMPLE,single[0][2])]
    for label, opts in (("jpeg",{}),("rotated",{"rotate":True}),("faint",{"contrast":False}),
                        ("blurred",{"blur":True}),("small",{"small":True})):
        # EXIF orientation fixture stores pixels sideways so orientation restores the text.
        data = photo("JPEG",**opts)
        text = trial(label,"jpeg",data)[0][2]
        images.append((SAMPLE,text))
        accuracy[label] = compare([(SAMPLE,text)])
    accuracy["png"] = compare(images[:1])
    accuracy["images"] = compare(images)
    (OUT/"measurements.json").write_text(json.dumps(dict(samples=samples,accuracy=accuracy),indent=2)+"\n")
    for k,v in accuracy.items():
        print(k,v["character"]["rate"],v["word"]["rate"],v["numbers"])


if __name__=="__main__":
    measure()
