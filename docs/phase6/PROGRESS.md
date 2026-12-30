# Phase 6 integration

Phase 6D.2B checkpoint 04fd5ea passed 428 tests. Headerless recovered to 10/18. Accuracy remains blocked. A–B measured 56/120 exact holdout. C–F delivered a guided education and reviewed session comparison workspace. G–I local integration checks finished. Final regression 433/433 in 49.136 s. Disposable PostgreSQL and browser rerun passed after navigation fix. See [final report](FINAL_REPORT.md) for remaining limitations. Next safe action is manual synthetic review. Production, clinical acceptance and Phase 7 remain closed.

# Phase 6D temporary laboratory transcription

Baseline 3ea2b659a020768ef1834869fa4a7b83fd495371. [Implementation and evidence](phase6d/README.md) · [Evaluation](phase6d/EVALUATION.md) · [Security](phase6d/SECURITY.md) · [Performance](phase6d/PERFORMANCE.md).

410 Python tests passed. Direct PDF complete rows 18/18 and OCR 10/18 on synthetic reports. Require individual source review. Keep interpretation disabled. Account launcher restored with verified CA. Upstream pooler TLS remains unresolved. No Phase 6E or commit.

## Historical Phase 6C.2 isolated evaluation

Checkpoint 4f8f1d4e0ff5ec50865eb7a2bceeb812e62f84e5 contains Phase 6C.1. [Evaluation evidence](phase6c2/README.md) and [decision](phase6c2/ENGINE_SELECTION.md) remain local. RapidOCR CPU improved numeric recognition but lost scan units and row accuracy. Keep it outside Flask. No clinical use or Phase 6D. Synthetic input and individual source review remain required.

## Historical Phase 6C.1 local review

Phase 6C was committed at d543d22e166047bf7475b232e49f32da4c5d50c8 after all 389 tests passed. Phase 6C.1 remains uncommitted. See [review and verification](phase6c1/README.md) and [expanded benchmark](phase6c1/EVALUATION.md). Current suite passes 394 tests. Raw OCR unit and numeric targets missed. One secondary region recovered the original small decimal and the viewer records the conflict. No automatic clinical use. Maintain synthetic-only restrictions. Phase 6D deferred.

## Historical Phase 6C local technical review

Started from 55310817b037294c8888fffe3e0d80872ff5f998. Implemented local selectable PDF reading, approved PDFium rendering and English Tesseract OCR, bounded processing, page review, cancellation and retry. [Manual review and file map](phase6c/README.md) · [Results](phase6c/EVALUATION.md) · [Performance](phase6c/PERFORMANCE.md) · [Isolation](phase6c/SECURITY.md).

All 389 Python tests passed. Synthetic browser verification passed. Review unit loss and missed negative decimal before considering any downstream use. Single-process storage and partial worker isolation remain development limitations. The previous upstream PostgreSQL SSL concern remains unresolved. No permanent storage or hosted changes. Await manual review and separate authorization before Phase 6D.

## Historical Phase 6B local review

Baseline f765e73cc969311368963df60443c5562393a7a9, feature/medicare-upgrade. Phase 6B technical verification accepted for a local checkpoint. No Phase 6C work started.

**Completed.** Temporary PDF, PNG and JPEG intake in Reports with privacy acknowledgement, account and session isolation, bounded process-memory storage, validation worker, real transfer progress, cancellation, metadata, expiry and deletion. Existing assessment summaries and synthetic Saved Timeline retained. Account-enabled server at http://127.0.0.1:5000/reports with local chat.

**Verification.** 370 Python and one Node care test passed. Safety 180/180, emergency 100/100, multi-turn 52/52, retrieval 126/129, eight responsive workflows, ten document layouts, disposable account isolation and Saved Timeline passed. See [implementation and files](phase6b/README.md), [security](phase6b/SECURITY.md), [API](phase6b/API.md), [test evidence](phase6b/TEST_RESULTS.md) and [measurements](phase6b/PERFORMANCE.md).

**Open.** Manual review pending. No current intake blocker in the single-process fictional-data environment. No fresh live identity-provider transaction. Structural validation has limits. Host isolation, physical erasure and production readiness are unverified. The upstream PostgreSQL concern and three historical retrieval exceptions remain. No hosted or permanent storage.

**Next step.** Review temporary uploads using fictional files only. Await separate instructions before Phase 6C.

## Historical Phase 6A review checkpoint

2026-12-21 · feature/medicare-upgrade · baseline 7fcc31847fd2f7fddccdaf937e28d0fa6c1a474f

**Completed.** Audited Flask, identity and session handling, migration grants, Reports, Timeline, account surfaces, design tokens and local medical evidence. Implemented isolated immutable contracts, disabled policy, typed failure codes and lifecycle validation. Ran unit, frozen medical, care and Chromium regressions. Inspected actual Reports and Timeline in the synthetic app. The existing server remains available at http://127.0.0.1:5000/sign-in with local chat.

**Checkpoint.** Phase 6A technical verification accepted for a local commit. No implementation running. Phase 6B awaits separate instructions.

**Decisions.** Keep the current navigation and temporary chat summaries. Preserve the gated Saved Timeline. Separate document ownership and expiry from both chat storage and the reserved database tables. Avoid adding a framework or environment activation switch. Plan text-first offline extraction after approval. No file acceptance, storage, OCR, parsing, diagnosis, document conversation or UI delivered in 6A.

**Changed files.** Added medical_reports/__init__.py, config.py, contracts.py and lifecycle.py, tests/test_phase6a.py and the eight Markdown files here. Adjusted only test infrastructure in tests/phase5_browser.py, docs/phase5/browser.cjs and docs/phase5x/browser.cjs to separate output and verify the local AI indicator, care console source and Timeline link. Evidence here includes auth, guest, flows, standard, member, persistence-widths, evaluation, metrics and safety0 JSON files and 126 synthetic or public-screen PNGs in screens/. Existing phase evidence outputs remain untouched.

**Results.** 351 Python tests, one Node care test, 180/180 safety, 100/100 emergency, 52/52 multi-turn, 126/129 retrieval, 8/8 responsive flows, 270 layout checks plus 30 persistence width checks. Only the intentional out-of-coverage care 422 appeared as a response and matching console message. See [test plan and evidence](TEST_PLAN.md).

**Blocked or limited.** No blocker for 6A review. Retrieval case 50 lacks wrist-specific support and cases 126 and 127 abstain for ear pain. Safety action agreement is 178/180 with aspirin and seizure education abstentions. No benchmark changes. Upstream pooler TLS remains unverified despite client verify-full. The optional hosted preference field was previously absent. No hosted change or storage activation. Scanned PDFs lack an approved local rendering dependency. No clinical validation.

**Operator actions.** Review this phase before authorizing 6B. Independently verify pooler-to-database protection with the provider before considering any hosted medical path. Keep TLS verification intact. Review dependency hashes, licensing, Windows isolation and size before any 6C installation. No new OTP, Google login or credentials needed for 6A.

**Exact next step after approval — Phase 6B.** Write failing synthetic tests for authenticated session-bound intake, including guest denial before reading bytes, wrong-owner access, bounded streaming, TTL and deletion racing a job. Then implement only the approved isolated intake and cleanup boundary with stricter per-route limits and the existing global cap preserved elsewhere. Stop before extraction. No activation implied.

## Review map

[Source and migration inventory](BASELINE.md) · [Pipeline and medical safeguards](ARCHITECTURE.md) · [Contract reference](DATA_CONTRACTS.md) · [Threat model](THREAT_MODEL.md) · [Dependency review](DEPENDENCIES.md) · [Interface plan](INTERFACE_PLAN.md) · [Tests](TEST_PLAN.md)
