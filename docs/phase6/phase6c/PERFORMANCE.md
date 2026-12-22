# Local Windows measurements

[Raw data](measurements.json) include process startup and communication for each independent sample. Peak working set uses Windows GetProcessMemoryInfo for the child. Wire size is serialized result bytes. Timings overlap in scope and should not be summed.

| Operation | Wall time ms | Peak MiB | Wire bytes |
|---|---|---|---|
| Startup |209.8, 202.8, 218.7|25.43|2|
| One selectable page |450.3, 409.1, 422.5|31.99|221|
| Image preparation |328.3, 280.3, 295.4|27.84|10|
| Render |389.4, 370.5, 375.3|42.10|12|
| PNG including OCR |548.5, 499.5, 483|52.06|171|
| Scan including OCR |887, 754, 1264.6|82.18|172|
| Three selectable pages |541.3|31.88|418|
| Mixed PDF |1263.3|83.48|781|
| JPEG |669.6|52.36|171|
| EXIF rotation |687.9|51.93|171|
| Faint |691.9|52.31|171|
| Blurred |671.2|52.62|174|
| Small |817.5|60.19|172|

[Browser](reader.json) click to viewer availability during concurrent testing took 5097 ms mixed, 2509 ms PNG, 1389 ms rotated JPEG and 1952 ms long text. Concurrent local chat took 322 ms. Cancel to retry took 1235 ms and delete to empty took 277 ms. These are local samples under variable load. They establish neither throughput nor worst-case bounds.
