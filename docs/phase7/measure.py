"""Read-only directory timing and coverage, synthetic coordinates."""
from pathlib import Path
from time import perf_counter_ns
from statistics import median
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from free_services import RegionalCare

directory = RegionalCare.load()
area = {"area": "Bengaluru"}
point = {"latitude": 12.97, "longitude": 77.59}
seen = set()
for category in ("hospital", "medical_clinic"):
    for offset in range(0, len(directory.rows), 10):
        page = directory.search(area, category, 10, offset=offset)
        for r in page["places"]:
            assert directory.entries[r["id"]]["name"] == r["name"]
            assert r["id"] not in seen
            seen.add(r["id"])
assert seen == set(directory.entries)
results = {"distinctPagedIDs": len(seen), "iterations": 100}
for label, location, term in (("city", area, ""), ("filter", area, "hospital"), ("nearby", point, "")):
    samples = []
    for _ in range(100):
        start = perf_counter_ns()
        directory.search(location, "hospital", 10, query=term)
        samples.append((perf_counter_ns()-start)/1e6)
    results[label] = dict(medianMs=median(samples), p95Ms=sorted(samples)[94])
print(results)
Path(__file__).with_name("performance.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf8")
