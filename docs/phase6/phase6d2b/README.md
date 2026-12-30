# Phase 6D.2B · Precision transcription

Baseline 64061d0145aa5a55c038b2c636f0446e9d39c16f. Synthetic local review only. Accuracy acceptance failed. No automatic medical interpretation.

[Progress](PROGRESS.md) · [Audit](AUDIT.md) · [Architecture](ARCHITECTURE.md) · [Headerless recovery](HEADERLESS_RECOVERY.md) · [Numbers](NUMERIC_RECOGNITION.md) · [Units](MEDICAL_UNITS.md) · [Fields](FIELD_VERIFICATION.md) · [Security](REVIEW_SECURITY.md) · [Engines](OCR_ENGINE_RECOMMENDATION.md) · [Results](EVALUATION.md) · [Performance](PERFORMANCE.md) · [Limitations](LIMITATIONS.md)

Open [Reports](http://127.0.0.1:5000/reports) in a disposable account. Upload a synthetic report, extract text, open Lab results and generate. Inspect individual results. Where available, Inspect result region and Inspect unit region open native detail centered on the original field. Compare with neighboring labels and original page. Save corrections before acknowledging comparison. Reopen the row for individual confirmation or reject it.

[Desktop](screens/fictional-ocr-1280.png) · [Mobile](screens/fictional-ocr-390.png) · [Full evidence](screens/)

Use the existing Windows project interpreter and python -B -m followed by the module. tests.precision_data generates the fixture manifest once, refusing overwrite. tests.precision_eval supports development, holdout and audit_after. The before and audit artifacts were produced against the 6D.2A implementation. tests.precision_summary, tests.precision_inventory and tests.precision_history produce derived evidence. tests.precision_replay supports preview, reader, live, pg, medical and legacy. Preserve collected evidence separately on replay. Future changes need a fresh blind split.
