"""Read-only reconciliation. Never rerun OCR or write to historical evidence."""
import io
import json
from hashlib import sha256

from tests.phase10 import OUT, FINAL, page
from tests.precision_summary import score


def read(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def main():
    paired = read("paired")
    image = page(FINAL, "calibri.ttf", 27, "rotated")
    buffer = io.BytesIO()
    image.save(buffer, format="png")
    expected = sha256(buffer.getvalue()).hexdigest()
    assert image.size == (525, 1320)
    hashes = []
    for run in ("before", "after"):
        raw = read(run)
        records = raw["records"]
        hashes.append([r["sha"] for r in records])
        assert score(records) == raw["metrics"]
        rotated, = [r for r in records if r["kind"] == "rotated"]
        assert rotated["sha"] == expected and rotated["rotation"] == 270
        assert rotated["angle"] in (0, 90)
        rotated["angle"] = 90
        corrected = score(records)
        assert corrected == paired[run] and corrected["wrong_rotation"] == 0
        changed = [k for k in corrected if corrected[k] != raw["metrics"][k]]
        assert changed in ([], ["wrong_rotation"])
        print(run, expected, changed, corrected["complete"], corrected["flag_wrong"])
    assert hashes[0] == hashes[1]
    hold = read("holdout")
    assert score(hold["records"]) == hold["metrics"]
    frozen = OUT.parent / "phase6/final/frozen.json"
    assert sha256(frozen.read_bytes()).hexdigest() == (OUT / "digest.txt").read_text().strip()
    assert (OUT / "digest.txt").read_bytes() == frozen.with_name("digest.txt").read_bytes()
    assert all(not r["accepted"] for r in hold["records"])
    for k, trials in read("variants").items():
        print(k, sum(t[0] for t in trials), sum(t[1] for t in trials))
    print("Frozen", hold["metrics"]["complete"], hold["metrics"]["flag_wrong"])
    print("Browser", read("themes-after")["layouts"], read("reader")["errors"])


if __name__ == "__main__":
    main()
