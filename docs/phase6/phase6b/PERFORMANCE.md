# Synthetic local measurements

One sample per format from [tests/documents_performance.py](../../../tests/documents_performance.py), CPython 3.14 on Windows. Run `python -B -m tests.documents_performance` in the project environment with AI off. The in-process Flask test client uses the synthetic identity adapter. Both posts include validation, worker startup and IPC. The probe column measures the subprocess call inside those posts. Worker peak is Windows PeakWorkingSetSize on the direct Python child. It excludes the Flask parent and browser. See [raw measurements](performance.json).

|Fixture|Bytes|Both posts ms|Probe ms|List ms|Delete ms|Worker peak MiB|
|---|---:|---:|---:|---:|---:|---:|
|Blank PDF|431|2065.26|2008.92|2.14|3.13|31.36|
|Small PNG|69|1900.42|1872.92|3.69|9.70|21.80|
|Small JPEG|631|2344.93|2336.96|1.32|0.80|22.01|
|4,000 × 3,000 PNG|35018|851.12|846.77|2.42|2.95|67.74|

A request one byte over 5 MiB was rejected with 413 in 3.16 ms. A forced expiry sweep of three accepted records took 0.30 ms, separate from the normal five-second sweep interval. The global 32 MiB quota counts reserved payloads. Additional transient input, IPC and decoder buffers consume memory outside that quota.

[Chromium timings](standard-intake.json) measured from Upload click through visible acceptance and a rendered row on a separate loopback fixture. PDF took 2,318 ms, JPEG 943 ms and PNG 1,654 ms. The last deletion through empty list took 93 ms. These runs were separate from the server timing run. Process startup, machine load, caching and scheduling varied. No speedup or percentile inference is justified.
