# Local synthetic timings

[Samples](measurements.json) in milliseconds. Six reports per path. Parser excludes decoding. Generation, read and mutation measurements use a local Flask test client and disposable sessions.

|Operation|Range (ms)|
|---|---:|
|Direct PDF extraction|788.534–1547.400|
|OCR extraction|703.291–2185.124|
|Direct structured parser|0.253–1.028|
|OCR structured parser|0.314–3.893|
|Direct candidate generation API|1.603–8.112|
|OCR candidate generation API|1.590–5.444|
|Read|0.829–7.836|
|Correction|1.037–3.262|
|Delete|0.536–1.922|

Peak observed child working set 54,534,144 bytes (about 52 MiB). This measurement excludes browser and parent Flask memory. No changes to worker limits. The bounded parser runs under the registry lock.

First passing Chromium run, before final header handling changes, measured 8914 ms mixed extraction, 580 ms generation, 452 and 840 ms edits, 132–296 ms row opening across ten layouts, 527–2415 ms preview round trips, 118 ms deletion, 396 ms concurrent local chat and 942 ms cancellation. [Reader](reader.json) records browser timings including automation and loopback overhead. The final reader run measured 1492 ms mixed extraction, 76 ms generation, 81 and 86 ms edits, 38–101 ms opening rows, 190–232 ms previews, 107 ms deletion, 142 ms concurrent chat and 135 ms cancellation. Small local samples do not predict throughput or hosted performance.
