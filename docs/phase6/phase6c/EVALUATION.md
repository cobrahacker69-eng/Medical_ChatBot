# Synthetic verification

[Measurements](measurements.json) from tests/reading_evaluation.py use generated fixtures in tests/reading_fixtures.py. The image variants repeat one English template. Character and word columns count Levenshtein edits over reference length, retaining whitespace for characters and splitting on whitespace for words. Other columns count exact ordered matches over expected tokens by longest common subsequence. Numbers include dates and interval endpoints. Page coverage counts nonempty results for expected nonblank pages.

| Source | Pages | Character edits | Word edits | Numbers | Decimals | Inequalities | Units | Ranges | Negative value |
|---|---|---|---|---|---|---|---|---|---|
| Selectable PDF |3/3|0/348|0/41|21/21|12/12|7/7|4/4|4/4|2/2|
| Image OCR |6/6|337/1164|25/150|83/84|65/66|18/18|12/24|24/24|5/6|
| Scanned PDF |1/1|56/194|4/25|14/14|11/11|3/3|2/4|4/4|1/1|

Image character and word errors were 28.95% and 16.67%. Scan errors were 28.87% and 16%. PNG, JPEG, EXIF rotation, faint, blurred and small-print samples exercise preprocessing. Targeted resizing improved the small sample from 3 to 13 of 14 numbers. It still missed the exact negative decimal. Only half the OCR unit strings matched. Repeated examples and token recall cannot establish general accuracy, correct row association or absence of inserted text. Compare every page with the source.

## Regression

- Python suite passed 389 tests in 52.517 s including 19 new cases. Node care test passed and documents.js syntax passed.
- [Retrieval](evaluation.json) remained 126/129 with wrist 50 and ear 126/127 missing expected sources. [Safety](safety0.json) passed 180/180 safety and 100/100 emergencies with zero emergency provider calls. Action agreement 178/180 with aspirin and seizure education abstentions. [Metrics](metrics.json) passed 52/52.
- Live [authentication layouts](auth.json) covered 70 cases, [guest](guest.json) 100 and [flows](flows.json) eight responsive runs including cited chat, follow-up, emergency and care. Deliberate invalid postal code produced the expected 422 and console entry. No fresh hosted login.
- Disposable PostgreSQL browser run passed after fixing harness error reporting and extending the test wait. See standard.json, member.json and persistence-widths.json for 20 and 80 layouts plus 30 width checks. Synthetic sessions, isolation, failure handling, memory and Saved Timeline exercised.
- Synthetic account browser tested upload and expiry (standard-intake.json, expiry-intake.json). After correcting second-tab context handling, [reader](reader.json) passed ten layouts across 320, 390, 768, 1280 and 1600 px in both themes without overflow, page errors or external requests. Five-page mixed PDF, blank page, separate OCR, inert markup, keyboard navigation, reload, long names and text, PNG and rotated JPEG were exercised. Chat stayed responsive during six-page processing. Cancellation allowed retry. Another account and deleted access returned 404, logout revoked access with 401. [Accelerated expiry](expire-reader.json) cleared the viewer after 18 seconds and denied access. Normal lifetime remains 20 minutes. Raw viewer content is masked in [screens](screens/).
