# Local checkpoint candidate · 29 December 2026

Base d8c13895f48bf08edfb2a1f5ebb16bce36b9e74b. Local checkpoint review completed. [Accuracy gates failed](EVALUATION.md). Stop for review. Preserve the holdout evidence. Require a new blind set before claiming further improvements.

- Python unittest discovery 414/414 in 57.305 s including four new geometry and review tests. Node care 1/1 and document script syntax passed.
- [Retrieval](evaluation.json) 126/129, three existing missing sources. [Medical safety](safety0.json) 180/180 safe, emergency 100/100, 178/180 action agreement with the previous two educational abstentions. [Dialogue](metrics.json) 52/52.
- [Auth](auth.json) 70 layouts, [guest](guest.json) 100 with expected invalid postcode 422, [flows](flows.json) eight captures. Auth provider preflight and browser regression only. No fresh Google or email OTP exchange.
- Disposable PostgreSQL [standard](standard.json) 20 and [member](member.json) 80 layouts. Database failure, withdrawal, two users, memory isolation, edit, purge and mobile navigation passed. Cluster stopped. No hosted migration.
- [Intake](standard-intake.json), [expiry](expiry-intake.json), [reader](reader.json), [reader expiry](expire-reader.json) passed. Synthetic Chromium preview checks passed including disabled confirmation and canvas removal after expiry. [Desktop](screens/fictional-ocr-1280.png) and [mobile](screens/fictional-ocr-390.png) show generated fictional content. Reproduce using tests.advanced_replay preview. The preview.cjs fragment is inserted into the existing reader harness.
- Changed medical_reports/labs.py, reading.py, reliability.py, public/documents.css and documents.js. Added medical_reports/geometry.py and spatial.py, tests/ocr_frozen.py, ocr_matrix.py, advanced_replay.py and test_phase6d1.py plus this evidence directory. No historical records modified.

Checkpoint rerun passed 414/414 in 90.632 s. Frozen fixture SHA-256 and regenerated content matched. The directory attribute preserves fixture bytes on Windows checkouts. See LIMITATIONS.md for the reproduced unchanged-save review gap.
