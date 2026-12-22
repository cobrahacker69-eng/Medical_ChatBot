# Phase 6C · Local document reading

Local synthetic development only. Baseline 55310817b037294c8888fffe3e0d80872ff5f998 on feature/medicare-upgrade was clean. [Open Reports](http://127.0.0.1:5000/reports) after sign-in. Acknowledge the temporary notice, choose a fictional file, upload, then choose Extract Text. Use View Extracted Text to inspect pages, switch pages, copy a selected page with explicit clipboard confirmation, close or delete. A separate OCR section appears when the same page has direct text and an OCR reading. Neither source is verified.

The existing upload workflow, assessment summaries and synthetic Saved Timeline remain. No document download, inline PDF preview, clinical conclusions, laboratory parsing, stored corrections, comparisons, chat integration or persistent medical records. No Phase 6D work. No hosted change or external AI. Production use and real records remain out of scope.

## Implementation map

- medical_reports/api.py and store.py extend the existing verified API and memory registry. extraction.py coordinates a bounded child and atomic publication. extraction_worker.py reuses probe restrictions. reading.py selects page methods. pdf_text.py, image_processing.py, rendering.py and ocr.py handle the approved engines. quality.py builds page contracts and warnings.
- templates/documents.html, public/documents.js and public/documents.css reuse the Reports card, theme and dialog patterns.
- requirements.txt adds the approved renderer. The Windows OCR installation is private to this machine and outside Git.
- tests/reading_fixtures.py, test_phase6c.py, reading_evaluation.py and reader.cjs here exercise generated documents. tests/documents_browser.py, tests/phase5_browser.py, docs/phase5/browser.cjs, docs/phase5x/browser.cjs and docs/phase6/phase6b/intake.cjs route current evidence separately. Earlier results and captures remain unchanged.
- See [extraction](EXTRACTION.md), [dependencies](OCR.md), [security](SECURITY.md), [API](API.md), [test results](EVALUATION.md) and [performance](PERFORMANCE.md).

## Review boundary

Review the raw text against the source. Small print and units remain unreliable. Printed English only. Stop before any structured interpretation. The next decision is whether to improve OCR further or approve separate later work. A successful reading alone never authorizes using any value as a medical fact.
