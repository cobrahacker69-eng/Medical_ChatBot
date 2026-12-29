# Performance

Same local Windows interpreter, CPU, Flask disposable session and restricted child. Timings measure extraction plus generation after upload. Thirty documents per split, nearest-rank p95. Development median 630.5 ms and p95 1333 ms, maximum observed worker working set 90,791,936 bytes. Holdout median 644 ms and p95 1209 ms, maximum 90,624,000 bytes. Parent and browser memory excluded. [Samples](holdout.json).

[Chromium](reader.json) mixed document 2947 ms, PNG 1934 ms, JPEG 1422 ms, lab generation 207 ms, opening rows 46–127 ms, edits 98–103 ms, source navigation 295–706 ms, concurrent chat 409 ms, cancel 890 ms and deletion 71 ms. Browser regression ran under concurrent test load. No general ten-page throughput or worst-case memory guarantee.
