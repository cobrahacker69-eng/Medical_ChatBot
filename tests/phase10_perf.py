"""Measure local synthetic report admission and cleanup in the existing worker."""
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
from tests.ocr_matrix import LabAPI, Worker
from tests.reading_fixtures import report
from tests.test_phase6c import API

out = Path("docs/phase10")
events = []


class TimedWorker(Worker):
    def __exit__(self, *args):
        times = [c.c_ulonglong() for _ in range(4)]
        assert c.windll.kernel32.GetProcessTimes(c.c_void_p(int(self._handle)),
                                                *(c.byref(t) for t in times))
        events.append(round((times[2].value+times[3].value)/10000, 2))
        return super().__exit__(*args)


def timed(call):
    start = perf_counter()
    result = call()
    return result, round(1000*(perf_counter()-start), 2)


def exercise():
    t = LabAPI()
    t.setUp()
    try:
        _, native = timed(lambda: t.add(report()))
        first = t.headers
        _, scan = timed(lambda: t.add(report(("",)*3, (1, 2, 3))))
        second = t.headers
        client = t.c
        def extract(headers):
            return timed(lambda: client.post(API+"/extract", headers=headers).status_code)
        with patch("subprocess.Popen", TimedWorker), ThreadPoolExecutor(2) as pool:
            a = pool.submit(extract, second)
            b = pool.submit(extract, first)
            results = [a.result(), b.result()]
            assert sorted(x[0] for x in results) == [200, 409]
            retry = extract(first if results[1][0] == 409 else second)
            assert retry[0] == 200
        t.rev = 0
        response, layout = timed(lambda: t.post("generate"))
        assert response.status_code == 200
        return dict(nativeUpload=native, scanUpload=scan, concurrent=results, retry=retry,
                    childCPUms=events, peakBytes=Worker.peak, generateMs=layout)
    finally:
        t.doCleanups()


if __name__ == "__main__":
    stats = exercise()
    print(stats)
    (out/"performance.json").write_text(json.dumps(stats, indent=2)+"\n")
