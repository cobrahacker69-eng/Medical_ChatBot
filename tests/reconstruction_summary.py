"""Compute engineering measurements from saved frozen replay outputs."""
import json
from collections import Counter
from statistics import median
from tests.reconstruction_data import OUT


def summarize(mode):
    docs=json.loads((OUT/"frozen.json").read_bytes())
    results=json.loads((OUT/(mode+".json")).read_bytes())
    stats=Counter()
    probes=[]
    for r in results:
        d=docs[r["id"]]
        info=r["info"]
        for row in r["matches"]:
            for key,passed in zip(["name","number","unit","interval","flag","associated"],row):
                stats[key]+=int(passed)
            stats["complete"]+=int(all(row))
        if not info:
            continue
        probes.append(info["probe_ms"])
        ambiguous=d["kind"]=="ambiguous"
        stats["uncertain"]+=int(not info["certain"])
        stats["ambiguous_blocked"]+=int(ambiguous and not r["count"])
        stats["wrong"]+=int(info["certain"] and (ambiguous or (info["rotation"]+d["angle"])%360!=0))
        stats["clipped_blocked"]+=int(d["kind"]=="clipped" and not r["count"])
        stats["skew_error"]+=abs(info["skew"]+d["skew"]) if d["skew"] else 0
        stats["no_rows"]+=int(not r["count"])
        if d["kind"] in ("low","perspective","ambiguous","clipped","skew","grid"):
            print(d["id"],d["kind"],info["rotation"],info["certain"],info["skew"],r["count"])
    times=sorted(r["ms"] for r in results)
    print(mode,dict(stats),median(times),times[-2],max(r["peak"] for r in results),median(probes) if probes else None)


if __name__=="__main__":
    for mode in ("baseline","development","holdout"):
        summarize(mode)
