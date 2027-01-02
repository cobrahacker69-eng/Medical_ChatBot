"""Read Phase 9 runner from its original path with a fresh evidence root."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root))
from tests.precision_summary import score

derived = {}
hashes = []
for name in ("before", "after"):
    records = json.loads((here/(name+".json")).read_bytes())["records"]
    hashes.append([r["sha"] for r in records])
    for r in records:
        if r["kind"] == "rotated":
            r["angle"] = 90  # Image.Transpose.ROTATE_90 in the independent generator
    derived[name] = score(records)
assert hashes[0] == hashes[1]
(here/"paired.json").write_text(json.dumps(derived, indent=2)+"\n")
runner = here.parent/"phase9/replay.py"
exec(compile(runner.read_bytes(), str(runner), "exec"), {"__file__": __file__, "__name__": "__main__"})
