# Synthetic precision benchmark

[Manifest](frozen.json) SHA-256 ef6bdf491c89d438e935230342dbc37471f41568258e8b8428d003a3d233d2d1. Frozen before refinement with per-input byte hashes. 60 reports and 360 expected rows. IDs 0–29 development and 30–59 unseen holdout. Both share layout families, English font and generation procedures. Includes searchable PDFs, raster PDFs, JPEG compression, small print, tables, gaps, signed numbers, qualitative terms, overlapping rows, headerless quarter turns and opposed text directions. Headers and repeated synthetic structures limit generalization. The negative controls deliberately obscure some expected rows, retained in every overall denominator.

|Metric|[Before](before.json)|[Development](development.json)|[Holdout](holdout.json)|
|---|---:|---:|---:|
|All complete|52/180|74/180|74/180|
|Complete among displayed expected positions|52/108|74/144|74/144|
|Coverage|108/180|144/180|144/180|
|Withheld|72/180|36/180|36/180|
|Excess candidates outside expected positions|3|0|0|
|Name|93/108|141/144|138/144|
|Numeric|60/87|88/117|88/117|
|Unit|39/87|55/117|62/117|
|Reference|101/108|143/144|144/144|
|Association|77/108|114/144|111/144|
|Qualitative|15/18|24/24|24/24|
|Negative sign|13/15|19/21|19/21|
|Decimal location|66/87|92/117|91/117|
|Comparison|30/36|42/48|42/48|
|Scientific notation|13/18|22/24|21/24|
|Unit exponent|3/18|3/24|3/24|
|Missing cells|6/6|6/6|6/6|
|Automatic acceptance|0|0|0|

Literal fields are paired by ordinal position. Association requires exact label, exact value and no uncertain assignment. Complete requires those plus literal unit, interval, flag and missing-cell agreement. Conditional measures exclude withheld rows and fields with no expected text. Extra proposals are recorded separately. Before had 111 actual proposals, 59 incorrect including extras and 52/111 complete across all proposals. No normalized term, user edit, alternate or confirmation contributes to these scores. Minus and operator test the prefix, decimal tests the count and character offset, and exponent tests superscript identity. These can pass with other glyphs wrong.

Holdout coverage 80%, unconditional 41.11%, conditional 51.39%. 70 incorrect displayed rows and 74 correct. A selective alert means parser issue, uncertain layout or field signal, excluding the blanket OCR review rule. It marked 70/70 incorrect and 9/74 correct, giving 70/79 alert precision. 126 OCR rows unresolved, 18 direct rows awaiting review, no automatically confirmed, corrected or user-rejected rows in the score. Three conflicting-direction controls withheld all 18 rows. All 18 grid rows also withheld, a coverage loss. No false rotation accepted on three rotated pages. No accuracy is assigned to an unproduced candidate. Treat the 18 withheld grid positions as missed coverage and the 18 negative positions as intended rejection. [Detailed counts](summary.json) · [Errors](field_errors.json).

[Historical before](audit.json) and [after](audit_after.json) show 10/18 exact headerless versus 0/18. On the separate previous 144-row holdout complete remained 61/144, numeric 104/108, units 63/108, intervals 108/108 and association 103/108. Its four numeric, 45 unit and five association errors remain. Historical name-gated metrics differ from this benchmark's per-field exact comparisons. All historic evidence remains intact.
