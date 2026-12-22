# Measured Windows development timings

[Stage samples](stages.json) in milliseconds per row, in order of execution. PDF render 2069.47 / 276.64 / 99.82, small JPEG preparation 412.95 / 222.17 / 150.91, primary OCR with word metadata 1599.12 / 614.42 / 455.78, region selection, preview and secondary OCR combined 68.18 / 16.84 / 19.18. Engine initialization excluded. The render uses a separate document.

[End-to-end worker samples](measurements.json) include startup, processing and IPC. PNG 10853.8 / 3123.8 / 2068.7 ms, scan 10462.6 / 3758.1 / 3868 ms, selectable page 6981.4 / 1345.2 / 2507 ms. Largest observed peak working set 83.32 MiB on mixed PDF. Baseline peak 83.48 MiB. System load varied substantially with concurrent browsers, database initialization and tests. Even standalone worker startup reached 3167.6 ms. The current timings exceed historical samples. No claim of latency parity.

[First browser](reader-first.json) and [second browser](reader.json) measured extract click through availability. Mixed 5646 / 5669 ms, PNG 10690 / 2463, rotated JPEG 7498 / 2486, small 10692 / 2434, chat during extraction 463 / 339, cancel to retry 361 / 1115, delete to empty 139 / 130. Six-page cancel and retry succeeded. Job timeout 30 seconds and memory ceiling 256 MiB unchanged.
