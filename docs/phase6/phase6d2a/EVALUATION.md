# Frozen evidence

## Independent holdout denominators

|Measure|Result|
|---|---:|
|Unconditional complete-row accuracy|61/144 (42.36%)|
|Conditional accuracy among extracted rows|61/108 (56.48%)|
|Extraction coverage|108/144 (75.00%)|
|Withheld rows|36/144 (25.00%)|

Withheld rows receive no exact-match credit in the unconditional score. The conditional score excludes them. Neither score establishes clinical validity.

[48 documents](frozen.json), six fictional rows each, generated before pipeline changes. SHA-256 e35ed9ab710c26861bd0124b16fa44a6b8e84ccc6a7735eb50b22e5bffa409c3. Per-image PNG hashes are verified on every run. IDs 0–23 development and 24–47 independent holdout. Similar templates across splits limit external validity. No tuning against the holdout. Changes after scoring concern preview transport, outline coordinates and regression tooling only. Prior holdouts are now exposed. Use new data for future blind claims.

Run from the repository root with the existing virtual environment. tests.reconstruction_data creates the manifest exclusively and refuses overwrite. tests.reconstruction_eval accepts development or holdout. Direct new evidence to separate paths to preserve this run. The baseline used the original code before implementing reconstruction. tests.reconstruction_summary reads the saved results. tests.reconstruction_comparison is a synthetic development probe. tests.reconstruction_replay supports preview, reader, live, pg, medical and legacy. Use python -B -m followed by the module name and optional mode.

|Metric (144 expected rows each)|[Old development](baseline.json)|[New development](development.json)|[New holdout](holdout.json)|
|---|---:|---:|---:|
|Test|41|107|107|
|Number|44|107|104|
|Unit|27|62|63|
|Interval|43|106|108|
|Name/value association|40|106|103|
|Complete|26|61|61|

Each row records five exact string comparisons in name, number, unit, interval, flag order followed by exact name and number with no ambiguous association. All six checks must pass. Denominators include every abstention. Complete-row development accuracy rose from 18.06% to 42.36%. No comparison across dissimilar benchmarks should be read as a paired gain.

Holdout orientation correct 20/24, withheld 4/24, wrong accepted 0/24. Correct or withheld 24/24. Two contradictory and two grid pages abstained. Border contact suppressed both deliberately clipped pages. No automatic page crop. Both tilted holdouts corrected by +3 degrees, zero absolute error for these two. No perspective corrections applied to the two perspective cases. The input simulation is a mild projective warp, not a corner detection benchmark.

108 displayed holdout rows. 61 complete (56.48%), 104 numeric matches, 63 unit matches, 108 interval matches and 103 name/value associations. Four numeric misses (ID 28 row 6, 29 row 6, 40 row 6, 42 row 3) and one name miss (40 row 1) account for the five association failures. Row numbering here is one-based. 36 rows withheld. No human or clinical validation.
