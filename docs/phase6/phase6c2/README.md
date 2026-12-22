# Phase 6C.2 isolated OCR evaluation

Baseline 4f8f1d4e0ff5ec50865eb7a2bceeb812e62f84e5, feature/medicare-upgrade. The running application remains on its existing dependency set. No production OCR switch, clinical interpretation, genuine reports, remote AI, persistence activation, deployment or hosted migration.

[Audit](BENCHMARK_AUDIT.md) · [Candidate review](ENGINE_COMPARISON.md) · [Install review](DEPENDENCIES.md) · [Evaluation](EVALUATION.md) · [Performance](PERFORMANCE.md) · [Security](SECURITY.md) · [Decision](ENGINE_SELECTION.md)

tests/ocr_lab_pages.py generates the corpus. tests/ocr_lab_job.py supervises a disposable worker in tests/ocr_lab_worker.py. tests/ocr_lab_probe.py measures feasibility first. tests/ocr_lab_compare.py scores fixed inputs without saving raw text. tests/ocr_lab_regression.py redirects browser captures to this phase using temporary copies of the earlier harnesses. No engine package is imported by the Flask process. The supervisor calls the installed CPython interpreter with -I -S -B and adds only the candidate's isolated site-packages to its standard library paths in the candidate worker.

## Existing application checks

Final rerun passed 398/398 in 27.189 seconds including four evaluator checks for symbol substitution, repeated tokens, row ordering and missing geometry. The initial row test counted a deliberately omitted interval as an expected field. The test now verifies the missing source interval explicitly. No fixture or evaluator expectation was changed to improve OCR scores.

394/394 Python tests passed in 31.765 s and the Node care test passed. [Medical safety](safety0.json) 180/180, emergency 100/100, action agreement 178/180. Previous educational abstentions on aspirin and seizure questions remain. [Retrieval](evaluation.json) 126/129, three missing sources, zero new regressions. [Conversation](metrics.json) 52/52. Frozen inputs and earlier artifacts untouched.

Live browser passed [auth](auth.json) 70 layouts, [guest](guest.json) 100 including expected invalid care input 422 and console event, and [flows](flows.json) eight responsive workflows. Disposable PostgreSQL passed consent, withdrawal, session isolation, CSRF, retries, failure and expiry, 20 standard and 80 member layouts plus 30 persistence widths. The disposable server stopped. No fresh hosted login.

[Reader](reader.json) and [intake](standard-intake.json) each covered five widths in two themes. Synthetic accounts, actual existing Tesseract extraction, original text, missing unit, disagreement, preview, temporary correction, deletion, retry, isolation and logout passed. [Reader expiry](expire-reader.json) and [intake expiry](expiry-intake.json) used accelerated lifetimes only in fixtures. [Screenshots](screens/) mask reader content. The candidate was never connected to Reports.
