# Phase 6 extraction evaluation

The [manifest](final/frozen.json) was fixed before changing orientation. SHA-256 17ef4cf1d35aaa6a8f382822b5e79e456659345d5b5163c1d7ec46fcebe7898b. IDs 0–19 development, 20–39 held out. Each split has 120 expected positions. New digits use a fixed substitution over the earlier generator. Shared names, layout templates and Arial mean this is a controlled regression sample with limited independence. Photos are compressed renders. Each split includes an adversarial two-page searchable PDF with repeated headers, direct and scanned PDFs, missing fields, qualitative labels, collisions, low resolution, grid lines, headerless rotations and opposed orientations. No rows removed. No actual patient inputs.

|Measure|[Baseline](final/baseline.json)|[Development](final/development.json)|[Holdout](final/holdout.json)|
|---|---:|---:|---:|
|Whole rows, unconditional|49/120|56/120|56/120 (46.7%)|
|Whole rows among displayed|49/96|56/108|56/108 (51.9%)|
|Displayed|96/120|108/120|108/120 (90%)|
|Withheld|24|12|12 (10%)|
|Incorrect displayed|47|52|52|
|Incorrect with signal, issue or layout warning|47|52|52|
|Exact with warning|5|6|7|
|Numbers in displayed rows|59/78|67/88|68/88|
|Units in displayed rows|38/78|45/88|43/88|
|Name and value associated|75/96|85/108|87/108|
|Intervals|95/96|107/108|108/108|
|Median / p95 ms|1291.5 / 1614|1253.5 / 1655|1157.5 / 1484|
|Peak worker bytes|90755072|91021312|91516928|

The paired change removes thin repeated rules on both axes of an orientation copy before resizing. Geometry and the original remain intact. All 12 previously withheld grid positions appeared, seven exact and five incorrect on development. A coverage gain comes with more erroneous candidates. No measured speedup claim. Opposed orientation controls remained withheld. No extra rows, incorrectly displayed quarter turns or automatic acceptances observed. Holdout had 96/108 unresolved, 12/108 review required, 18/18 qualitative, 14/16 minus signs, 32/36 operators, 4/45 micro units, 2/18 exponent units and 48 conflicting crops. No automatic replacement. Mandatory acknowledgement is separate from warning detection. No reviewer rejection rate can be inferred from this automated benchmark.

Replay with the existing Windows environment using python -B -m tests.final_matrix development or holdout. Baseline used the same harness and 04fd5ea application. Preserve archived evidence by running in a disposable copy. Do not regenerate the manifest. The [historical precision results](phase6d2b/EVALUATION.md) retain their original denominators and engineering targets. Headerless 10/18, direct 18/18, manual 12/12 in [legacy replay](final/measurements.json). The prior four value and 45 unit errors remain open. The earlier 180-row holdout is separate.

## Offline engine decision

[Paired engine evidence](phase6c2/EVALUATION.md) used identical synthetic pixels. Positioned image numbers RapidOCR 128 vs Tesseract 117 of 144, units 64 vs 60 of 138, aligned labels 140 vs 127, whole rows 63 vs 60 of 144. On scans numbers 101 vs 92, units 37 vs 50, aligned labels 111 vs 103, whole rows 40 vs 49. Neither retained any of 36 micro units. The old study did not score current warning logic or coverage on this new manifest. No fresh RapidOCR execution is claimed.

[CPU probes](phase6c2/PERFORMANCE.md) took 4241 vs 2366 ms on one page. RapidOCR peak 169533440 bytes across the evaluation, three bundled models of 31749509 bytes plus native runtime. [Inventory](phase6c2/DEPENDENCIES.md) covers Apache-2.0 models, MIT runtime and transitive licenses. Keep it isolated. No additional classifiers or downloads. Local PDF text first, existing Tesseract English and manual review retain the smaller runtime surface. No validated automatic transcription.
