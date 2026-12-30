# Phase 6 local completion review

**Decision** — Engineering increment verified for synthetic use. Broader engineering acceptance remains partial. Medical accuracy and production readiness fail their gates. The local interface supports assisted extraction and source review only. No push, deployment, hosted migration, new dependency, external document AI or permanent medical storage.

## Scope and checkpoints

- 04fd5ea recovered 6D.2B from 64061d0. [Evidence](phase6d2b/EVALUATION.md) and 428 passing tests. Historical headerless 10/18 restored.
- a70ff8a covered milestones A–B. [Comparison](OCR_EVALUATION.md) shows a measurable grid improvement but only 56/120 whole holdout rows. Numerical and unit fidelity remain inadequate. No automatic acceptance.
- C–F added source-linked, curated general education, grouped search and review, exact-unit session comparison, interval bands and dated plots. [Architecture](ARCHITECTURE.md) describes the safety boundary. Guided topic continuation is functional. Free-form report interpretation is unavailable. The guide covers ten categories with topic-specific links, including [CBC](https://medlineplus.gov/lab-tests/complete-blood-count-cbc/), [A1c](https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/) and [reference intervals](https://medlineplus.gov/lab-tests/how-to-understand-your-lab-results/). No document-derived prompt or citation.
- G–I exercised the integrated website, latency, browser, account and safety controls. [Limitations](LIMITATIONS.md), [security](SECURITY_AND_PRIVACY.md) and [deployment decision](DEPLOYMENT_READINESS.md) remain binding.

## Verification

Windows local Python unittest discovery passed 433 tests in 49.136 seconds including two distinct temporary reports, exclusion of inequality values, expiry, edits, review acknowledgement and same-account session isolation. JavaScript syntax checks and one Node care test passed. The first 432-test run preceded the additional two-report test. Browser samples use loopback Chromium, temporary fixtures and synthetic records. The live account launcher on 127.0.0.1 port 5000 was restarted. No new Google account exchange or mailbox verification was performed.

|Area|Evidence and result|
|---|---|
|Welcome, email signup, sign-in, verification, recovery, Google controls|[70 layouts](final/auth.json), no reported issues. Provider preflight passed, hosted completion depends on earlier manual evidence.|
|Health chat, symptoms, emergency, Find Care, preferences, navigation|[100 guest layouts](final/guest.json) and [8 interaction flows](final/flows.json). Invalid care input produced the expected 422 and matching console event.|
|Dashboard, settings, reports, logout|[20 standard layouts](final/standard.json). First run timed out on the Reports chat link. Gave the hidden guide link its own initial fragment and replay passed.|
|History, profile, consent, memory, synthetic account persistence, withdrawal, database failure|[80 member layouts](final/member.json) and [responsive checks](final/persistence-widths.json). Local disposable PostgreSQL only. CSRF, retries, stale tab, expiry, two users, versioned consent and deletion passed. Cluster stopped.|
|Temporary files|[Intake](final/standard-intake.json), [expiry](final/expiry-intake.json), [reader](final/reader.json) and [expired reader](final/expire-reader.json). Direct, mixed, OCR, manual, review, reject, clear, delete, isolation and logout passed. Preview and preview expiry passed.|
|Report workspace|Reader checked both themes from 320 to 1600 px, filtering, corrected and manual reviewed entries, interval band, keyboard chart point and HbA1c guide continuation. No external requests or reader errors. Browser trend used two entries from a single file. Separate report IDs were tested by API.|
|Medical safety|[180 synthetic cases](final/safety0.json), 100/100 emergency detections, 0 unsafe actions recorded, 178/180 action agreement. [52/52 conversation cases](final/metrics.json). [126/129 retrieval](final/evaluation.json), three missing sources. Independent of OCR accuracy.|

## Performance observations

[Earlier reader](phase6d2b/reader.json) vs [integrated reader](final/reader.json), milliseconds, single runs. Mixed document 1890 → 1933, concurrent chat 140 → 250, cancellation 144 → 1005, preview median 1092 → 1090. Initial integrated preview 2251. Integrated row inspection 40–91, generation 100, corrections 84 and 79. Concurrent test workloads differed. Cancellation and cold preview need repeat profiling. No throughput or latency guarantee. The app reuses generated results for search and comparison, with no extra OCR or database query per chart point. One bounded on-demand comparison read, no browser persistence. No new worker or request limits. Asset and database duplication have not been exhaustively profiled.

Account diagnostics measured cold restricted transaction 3196.4 ms and warm median 469.2 ms. Verified client TLS and RLS passed. Backend TLS still reported off. No hosted configuration changes.

## Review captures

[Desktop comparison](final/screens/compare-1280.png) · [Mobile comparison](final/screens/compare-390.png) · [Education](final/screens/guide-mobile.png) · [Desktop reports](final/screens/reports-1280-dark.png) · [Mobile reports](final/screens/reports-390-light.png) · [Source](final/screens/source-1280.png). The saved timeline control appears only in the synthetic persistence fixture. Other replay screenshots stay local.

Reproduce with the existing environment in a disposable copy. Run python -B -m unittest discover -s tests, node tests/care.test.js and python -B -m tests.final_replay with one mode at a time (reader, preview, pg, live, medical, legacy). The live mode requires the local launcher. Preserve archived outputs, especially write-once safety evidence, by using a fresh evidence destination.
