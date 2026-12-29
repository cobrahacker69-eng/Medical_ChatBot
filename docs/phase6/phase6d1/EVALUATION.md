# Frozen synthetic evaluation

[Fixtures](fixtures.json) SHA256 4bedfef86439b695493d3d66442c72ef27440bbe8120318279b230478f9a77fd. Generated before pipeline changes. Development IDs 0–29 and unseen IDs 30–59 use different seeded content with shared layouts. Thirty six-row documents per split. These are engineering fixtures, not representative patient data. No tuning after holdout. The initial PDF image helper used zero-based indices with a one-based writer. Corrected before final scoring. The PDF text helper lacks superscript six, so IDs 14, 15 and 59 use scan equivalents with unchanged strings. Exclude all PDF categories from the original [development baseline](before.json) because of that fixture defect.

Paired image-only development comparison across 22 documents, excluding scan, repeat, pdf and mixed categories. Exact rows increased from 33/132 to 79/132. Numeric 65/106 to 103/106, unit 40/108 to 61/108, interval 77/132 to 130/132 and association 44/132 to 121/132. [Legacy replay](measurements.json) direct 18/18 and OCR 10/18 unchanged. All 18 legacy OCR confirmations blocked until review. Manual 12/12.

|Metric|[Dev](development.json) all|[Holdout](holdout.json) all|Holdout pure OCR|
|---|---:|---:|---:|
|Name|172/180|168/180|150/162|
|Numeric|143/146|140/146|125/131|
|Qualitative|30/30|29/30|26/27|
|Unit|93/148|100/148|85/133|
|Interval|178/180|174/180|156/162|
|Flag|30/30|29/30|26/27|
|Page|180/180|180/180|162/162|
|Association|169/180|165/180|147/162|
|Complete|119/180|125/180|107/162|
|Incorrect rows blocked|61/61|55/55|55/55|
|Deliberately problematic rows withheld|6/6|6/6|6/6|
|Extra candidates|0|2|2|
|Automatic acceptance|0|0|0|

Pure OCR excludes searchable IDs 30, 45 and mixed 44. The fixed nominal image and scan subset excluding ID 59 scored 103/156. Complete counts literal matches, including blanks, together with correct association. Association requires exact name, value, page and no ambiguous assignment. Fields are compared positionally. Blank and deliberately ambiguous values do not enter numeric denominators. Extra rows counted separately. The failure arrays list zero-based row index, mismatched fields, withheld status and observed synthetic fields. Page credit alone does not establish correct association.

The conservative unresolved gate withheld every erroneous row, including the wrong sign. It also withheld every correct OCR row. This measures containment, not discrimination. No evidence of reliable selective error detection. Numeric, unit, complete and association targets failed. Interval and zero automatic acceptance targets passed.
