# Frozen holdout

Original [Phase 6 inputs](../phase6/final/frozen.json) and [digest](digest.txt) verified. The historical evaluator checked source hashes before extraction. Read-only rescoring matched [Phase 10 results](holdout.json). The separate rotation metadata correction does not apply here.

|Metric|Baseline|Phase 10|
|---|---:|---:|
|Overall complete|56/120|56/120|
|Conditional complete|56/108|56/108|
|Displayed|108/120|108/120|
|Withheld|12/120|12/120|
|Incorrect displayed with warning|52/52|52/52|
|Row association|87/108|87/108|
|Numeric|68/88|68/88|
|Unit|43/88|43/88|
|Micro unit|4/45|4/45|
|Exponent unit|2/18|2/18|
|Minus sign|14/16|14/16|
|Operator|32/36|32/36|
|Interval|108/108|108/108|
|Automatic acceptance|0|0|

Current decimal-position fidelity 68/88. No extra rows. Overall 46.67%, conditional 51.85%. Withholding 10%. Warnings do not guarantee users will detect every error. Accuracy acceptance remains unmet.
