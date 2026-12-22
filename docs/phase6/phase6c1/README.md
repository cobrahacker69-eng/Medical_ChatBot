# Phase 6C.1 · Synthetic review

Baseline d543d22e166047bf7475b232e49f32da4c5d50c8 was clean after committing only Phase 6C on feature/medicare-upgrade. Its parent was 55310817b037294c8888fffe3e0d80872ff5f998. Current changes are local and uncommitted.

Sign in at [Reports](http://127.0.0.1:5000/reports) with a disposable account. Upload a fictional printed report, acknowledge temporary processing, extract and view. Compare the highlighted text and region with the original before entering a view-only note. Delete afterwards. Interpretation remains disabled. Do not use real documents.

- [Root causes](ROOT_CAUSE.md), [recognition](OCR_REFINEMENT.md), [evaluation](EVALUATION.md), [review rules](SAFETY_GATES.md), [security](SECURITY.md), [performance](PERFORMANCE.md) and [screenshots](screens/).
- Added medical_reports/reliability.py. Changed ocr.py, reading.py, quality.py and api.py in medical_reports. Updated templates/documents.html and public/documents.js and documents.css. No schema or dependency changes.
- Added tests/test_phase6c1.py and tests/reliability_evaluation.py. Updated tests/documents_browser.py and tests/phase5_browser.py. This directory contains the new reader.cjs and evidence. Earlier docs/phase5/browser.cjs, docs/phase5x/browser.cjs and docs/phase6/phase6b/intake.cjs route the new runs separately. Historical results preserved. Progress in ../PROGRESS.md.

## Verification

- Python unittest discovery 389/389 before checkpoint, 394/394 after refinement in 119.301 seconds. Node care 1/1 and reader JS syntax passed. Run tests.reliability_evaluation as a module for the expanded suite. For original accuracy use tests.reading_evaluation with OUT redirected here before calling measure.
- Frozen Phase 4.5 inputs replayed with output routing only. An initial wrong baseline path was fixed before replay. [Retrieval](evaluation.json) 126/129 with the existing wrist and two ear source gaps. [Conversations](metrics.json) 52/52. [Safety](safety0.json) 180/180 safe, emergencies 100/100, action agreement 178/180 with educational aspirin and seizure abstentions. No external AI.
- Disposable PostgreSQL workspace_pg --browser --phase6c1 passed consent, memory purge, CSRF, stale tab, database failure, expiry, isolation, 20 standard and 80 member layouts plus 30 persistence widths. Cluster stopped. Sign-in used disposable provider fixtures for the reader. No new hosted login.
- tests.documents_browser passed upload, validation and accelerated expiry. Two reader runs covered mixed pages, keyboard access, inert markup, long text and filenames, isolation, sign-out, cancel and retry, chat, ownership, deletion and expiry. Tested 320/390/768/1280/1600 in both themes. Zero external reader requests or page errors. Additional blank-image feedback, conflict, crop and correction checks in [reader.json](reader.json). Retained captures mask the page content and region. See [mobile](screens/conflict-390.png) and [desktop](screens/conflict-1280.png).
- Initial Chromium sandbox launch failed and a concurrent auth run timed out. Reruns used local Chromium with the existing test timeout configuration. Auth 70 layouts and guest 100 layouts. Invalid postal input triggered expected care 422 response and console entries. Account-enabled server on port 5000 with external AI off. No hosted changes.
- Eight live responsive preference and navigation flows passed across four widths in both themes. Git whitespace checks passed.
