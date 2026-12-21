# Phase 6A review checkpoint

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
