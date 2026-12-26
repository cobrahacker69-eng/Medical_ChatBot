# Phase 6D · Temporary laboratory transcription

Baseline 3ea2b659a020768ef1834869fa4a7b83fd495371 on feature/medicare-upgrade. Synthetic use only. Open [Reports](http://127.0.0.1:5000/reports) after signing in. Upload a fictional report, extract, open the text viewer and select Lab results. Generate candidates, inspect each row, check its source and record a decision. No interpretation, clinical advice, external processing, permanent record, medical history or chat linkage.

[Architecture](ARCHITECTURE.md) · [Contracts](LAB_CONTRACTS.md) · [Parser](PARSER.md) · [Review](REVIEW_WORKFLOW.md) · [Safety](SAFETY_GATES.md) · [API](API.md) · [Security](SECURITY.md) · [Evaluation](EVALUATION.md) · [Performance](PERFORMANCE.md) · [Captures](screens/)

Implementation in medical_reports/labs.py and lab_review.py, with api.py and store.py extensions. Viewer in templates/documents.html and public/documents.js and documents.css. Local CA fallback in start-local.ps1. Tests in tests/test_phase6d.py, lab_evaluation.py, lab_browser.py and checks.cjs here. Earlier evidence and benchmark expectations remain unchanged.
