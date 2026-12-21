"""Single-run local timings. Only synthetic sizes, process counters and timings leave."""
import json
import os
from pathlib import Path
from subprocess import Popen
from time import perf_counter
from unittest.mock import patch

from medical_reports import api
from tests.test_phase6b import Intake, image, pdf, MAX, API


def timed(row, key, fn, *args):
    start = perf_counter()
    result = fn(*args)
    row[key] = round(1000*(perf_counter()-start), 2)
    return result


def benchmark():
    fixture = Intake()
    fixture.setUp()
    data = {}
    validate = api.validate
    try:
        for name, body, mime in [
                ("pdf", pdf(), "application/pdf"),
                ("png", image(), "image/png"),
                ("jpg", image("JPEG"), "image/jpeg"),
                ("max_pixels", image(size=(4000,3000)), "image/png")]:
            row = data[name] = {"bytes": len(body)}

            class Measured(Popen):
                def communicate(self, *args, **kwargs):
                    result = super().communicate(*args, **kwargs)
                    if os.name == "nt":
                        import ctypes as c
                        class Counters(c.Structure):
                            _fields_ = [("size", c.c_ulong), ("faults", c.c_ulong),
                                        ("peak", c.c_size_t), ("rest", c.c_size_t*7)]
                        stats = Counters()
                        stats.size = c.sizeof(stats)
                        if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(int(self._handle)),
                                                               c.byref(stats), stats.size):
                            row["worker_peak_working_set_bytes"] = stats.peak
                    return result

            with patch("subprocess.Popen", Measured), patch.object(api, "validate",
                    side_effect=lambda *args: timed(row, "probe_ms", validate, *args)):
                r = timed(row, "both_posts_ms", fixture.upload, body,
                          "Example."+("png" if name=="max_pixels" else name), mime)
                assert r.status_code == 201, r.status_code
            assert len(timed(row, "list_ms", fixture.c.get, API).json["items"]) == 1
            assert timed(row, "delete_ms", fixture.remove, r.json["id"]).status_code == 200
        oversized = b"x"*(MAX+1)
        assert timed(data, "oversize_ms", fixture.send, "invalid", oversized).status_code == 413
        for _ in range(3):
            assert fixture.upload().status_code == 201
        with patch("medical_reports.store.monotonic", return_value=10**12):
            timed(data, "sweep_three_ms", fixture.vault.sweep)
        assert not fixture.vault.records
        out = json.dumps(data, indent=2)
        Path("docs/phase6/phase6b/performance.json").write_text(out+"\n")
        print(out)
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    benchmark()
