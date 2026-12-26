# Synthetic verification

[Raw measurements](measurements.json) from tests.lab_evaluation. Six fresh fictional reports with 18 expected rows were rendered both as direct PDFs and images. Manual checks repeat a single fixture 12 times. These are small controlled samples. The last whitespace header refinement concerns layouts outside these fixtures.

|Exact match|PDF|OCR|Manual|
|---|---:|---:|---:|
|Name|18/18|15/18|12/12|
|Numeric|15/15|13/15|12/12|
|Qualitative|3/3|2/3|–|
|Unit|14/14|8/14|12/12|
|Interval|14/14|11/14|12/12|
|Flag|4/4|4/4|–|
|Page|18/18|18/18|12/12|
|Association|18/18|15/18|12/12|
|Complete|18/18|10/18|12/12|
|Expected empty unit or interval|8/8|6/8|–|

Complete requires exact name, value, unit, interval and flag including blanks with unambiguous association. One direct and five OCR unresolved confirmation attempts were blocked. Zero automatic acceptances across 48 rows. Valid-looking errors can escape checks. Do not advance to clinical interpretation.

410/410 Python tests passed in 45.044 s including 12 new tests. [Medical replay](evaluation.json) 180/180 safe, 100/100 emergency recognition, 178/180 expected actions (aspirin and seizure education abstentions), retrieval 126/129 with three existing wrist and ear misses. [Conversation](metrics.json) 52/52.

Chromium [auth](auth.json) 70, [guest](guest.json) 100 and [flows](flows.json) 8 with expected invalid postcode 422. Disposable PostgreSQL [standard](standard.json) 20, [member](member.json) 80 and [widths](persistence-widths.json) 30, including withdrawal, isolation and failure handling. Cluster stopped. Disposable reader accounts use a local auth fixture. [Intake](standard-intake.json), [reader](reader.json) and [expiry](expire-reader.json) cover mixed and scanned PDFs, PNG, JPEG, keyboard, repeated edits, confirmation, rejection, manual addition, reload, deletion, isolation, logout and expiry. Five widths from 320 to 1600 in both themes. [Masked captures](screens/). One repeat timed out after 45 seconds awaiting the initial upload response. That timeout did not recur. Subsequent reader checks stalled at confirmation because a five-cell fixture followed a four-column header. The final fixture preserves that mismatch, asserts confirmation is disabled and introduces an explicit five-column header for a separate valid row. Final reader and expiry reruns passed with no page errors or external requests.
