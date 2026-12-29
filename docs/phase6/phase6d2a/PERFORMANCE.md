# Local synthetic timings

24 documents per split. Timings include worker startup and extraction, exclude upload and review. Nearest-rank p95. Same Windows host and existing Python, Pillow, Tesseract English and one worker. Concurrent regression activity was not controlled. Latency varies substantially under load.

|Set|Median ms|p95 ms|Peak worker bytes|Median orientation ms|
|---|---:|---:|---:|---:|
|Development baseline|2059.5|2668|62091264|–|
|Development adaptive|4322.5|5812|62525440|1550|
|Holdout adaptive|4291|8465|62050304|1514|

[Development probe](comparison.json) reconstruction excluding orientation took 30.41–277.86 ms. [Ten-page tests](limits.json) direct 1233 ms, scan 8874 ms, last-page source previews 1352 and 1033 ms, processed scan preview 920 ms. Both returned all ten pages and deletion cleared results and body. Tests include timeout, cancellation, worker failure and expiry. No worst-case throughput guarantee.

[Reader](reader.json) mixed 2930 ms, PNG 1926 ms, JPEG 1405 ms, browser source navigation 1046–1685 ms, concurrent chat 267 ms, cancel 969 ms, deletion 58 ms. Browser figures include Playwright interactions. Tests used disposable local identities.
