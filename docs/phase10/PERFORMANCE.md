# Local performance

All timings are milliseconds on Windows. Small samples include worker startup and variable machine load. No hosted measurements.

|Measurement|Observed|
|---|---|
|Independent extraction plus row generation median, p95|866 and 1128 before, 942 and 1594 after|
|Independent post-change native PDF, scanned PDF, rotated image|366, 996, 1594|
|Frozen median, p95, peak worker working set|1306, 3150, 91,504,640 bytes|
|Native and three-page scan upload|1582.94 and 980.28|
|Concurrent scan and native request|Scan 200 in 4964.02, busy 409 in 1.38, retry 200 in 1833.46|
|Child CPU kernel plus user, scan and retry|2812.50 and 546.88|
|Peak child working set in concurrency test|93,396,992 bytes|
|Separate row generation request|16.48|
|Browser result generation, inspection, correction|83, 29–300, 79 and 75|
|Browser preview including rendering and transfer|1045, 1072, 1031|
|Browser cancellation scenario and removal|989 and 76|
|Scratch cleanup in focused replay|0.996, 0.666, 0.759|

[Concurrent requests](performance.json), [browser](reader.json), [cleanup](range.json) and [paired records](paired.json). CPU times exclude parent and upload validation. Isolated PDF raster time, layout-only CPU and sustained throughput remain unmeasured. No speedup established.
