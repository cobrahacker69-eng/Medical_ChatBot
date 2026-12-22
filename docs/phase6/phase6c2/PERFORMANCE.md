# Windows CPU measurements

Verification covered 168 paired single-page jobs per engine. Each completed with one process, zero remaining active processes, blocked test socket and, for RapidOCR, three CPU-only sessions. Largest observed RapidOCR aggregate job commit 169533440 bytes (161.68 MiB), slowest job 7166.70 ms. No limit increased.

|Fresh cohort|Engine|Median wall ms|Init ms|OCR ms|CPU % of one core|Cleanup wait ms|
|---|---|---|---|---|---|---|
|Images|Tesseract|406.69|195.71|80.84|81.41|0.01|
|Images|RapidOCR|3321.17|2277.40|747.22|89.19|0.02|
|Scans|Tesseract|472.77|200.07|131.79|82.66|0.02|
|Scans|RapidOCR|3619.26|2311.98|999.92|91.06|0.02|

The [RapidOCR probe](rapid-probe.json) required three verified CPUExecutionProvider sessions, one thread per ONNX pool, batch size one, 512-pixel detector long-side bound, basic graph optimization and disabled CPU memory arena and memory patterns. No GPU execution. A first [harness check](lazy-init-check.json) stopped before any input because the constructor deferred loading. Explicit initialization of all three modules fixed that test assumption. No resource cap changed.

|Probe|RapidOCR|Tesseract|
|---|---|---|
|Single initialization ms|3025.67|1270.41|
|Single recognition ms|921.93|532.99|
|Single total ms|4240.84|2366.34|
|Three-page total ms|6025.39|1659.06|
|Three-page first then warm ms|887.19, 866.60, 897.42|170.71, 82.99, 64.62|
|Scan total ms|3869.67|749.94|
|Startup termination to exit ms|3.63|4.35|

RapidOCR model construction alone took 307.63, 229.56 and 209.72 ms across the three probes. Initialization includes imports and construction. [Tesseract probe](tesseract-probe.json) initialization includes its English data load. Timings are individual samples under different host load. The comparison uses one fresh child per page per engine. OCR timing excludes raster preparation by the parent. Job wall time includes child startup, transfer and shutdown. CPU is aggregate kernel plus user time divided by elapsed time as a percentage of one core. Memory is peak aggregate job commit, not just resident memory of the supervisor. The supervisor itself is outside the worker job. Cleanup wait measures deferred Windows job accounting after process exit. The first Tesseract timing run caught a transient active count, so the harness polls for completed accounting before declaring cleanup.

[Concurrent chat](concurrent-chat.json) during the comparison measured 160, 105 and 147 ms from click to visible cited reply in three local guest sessions with external AI disabled. One prior click timed out before a reply appeared. Repeating with an enabled prompt and an 800 ms initialization wait passed. A separate existing Reports browser run measured 399 ms chat and 934 ms cancellation to retry while processing the existing six-page scan. These are distinct from startup termination timings and do not prove performance on arbitrary reports.
