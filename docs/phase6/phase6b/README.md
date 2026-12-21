# Phase 6B intake

Open [Reports](http://127.0.0.1:5000/reports) in a signed-in local session. Read and acknowledge the notice. Choose or drop one fictional static PDF, PNG or JPEG. Upload, check the neutral metadata and expiry, reload and delete. Upload accepts a validated file only. No analysis, preview or report-aware chat. The existing chat snapshots and conditional Saved Timeline stay separate.

## Changes

- app.py, local_demo.py and demo_sessions.py register the blueprint, scope the request limit and revoke data with the session.
- medical_reports/api.py, store.py and probe.py implement the adapter, memory registry and bounded validation. Existing 6A contracts and transition rules are reused. The design replaces proposed disk quarantine with private RAM to avoid file permissions, spool files and restart orphans. Each process has its own store.
- templates/base.html, reports.html and documents.html plus public/documents.css and documents.js implement the guest notice and member interface.
- requirements.txt adds the two pins below. Downloads were 441 kB and 7.3 MB. Installed distribution files measured 4,353,508 bytes for pypdf and 16,497,600 bytes for Pillow including local generated files. No system package, renderer or OCR engine.
- tests/test_phase6b.py, documents_browser.py and documents_performance.py plus intake.cjs here cover the new feature. tests/phase5_browser.py and the existing docs/phase5 and docs/phase5x browser.cjs harnesses route evidence separately and synchronize fixture controls. Historical output files were preserved.
- [Security](SECURITY.md), [API](API.md), [tests and screenshots](TEST_RESULTS.md), [timings](PERFORMANCE.md). The parent progress file tracks phase status.

## Selection record

Dependency review before installation, 2026-12-22. The clean 6A parent is f765e73cc969311368963df60443c5562393a7a9. The project runs CPython 3.14 on Windows. The official index offers [pypdf 7.4.2](https://pypi.org/project/pypdf/7.4.2/) (BSD-3-Clause, Python 3.10+, about 441 kB) and [Pillow 13.0.0](https://pypi.org/project/Pillow/13.0.0/) (MIT-CMU, Python 3.11+, Windows wheel around 7 MB). Select those maintained versions for isolated structural checks only, binary wheels in the local virtual environment. No OCR or renderer. Check [PDF advisories](https://github.com/py-pdf/pypdf/security/advisories) and [image advisories](https://github.com/python-pillow/Pillow/security/advisories) before future updates. Treat parsers as untrusted and cap resources.
