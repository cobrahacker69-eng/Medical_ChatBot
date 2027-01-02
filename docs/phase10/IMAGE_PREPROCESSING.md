# Development comparison

Run python -B -m tests.phase10 variants. [Raw trials](variants.json) contain numeric hits, unit hits and elapsed milliseconds by development image. Four synthetic Arial and Times pages, five rows each. Page variants measure exact token presence without row identity. The crop probe uses known development rectangles and single-line mode, an optimistic localization test.

All nine configurations found 20/20 numeric tokens. Original block, columns, sparse, autocontrast, smoothing, 1.5× and crops each found 8/20 unit tokens. Binarization and 0.8× each found 7/20. No new default transform justified.

Retain EXIF handling, bounded grayscale, existing small-print enlargement, grid suppression, orthogonal orientation probes and deskew. Enlarge the left crop margin within bounds for possible signs. Skip overlapping crops. Synthetic perspective is a stressor only. No arbitrary rectification from guessed corners. See [paired results](paired.json) for low contrast, rotation and oblique rendering.
