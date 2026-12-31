# Verification record

Local unittest discovery passed **433/433** in 52.377 seconds after the settings wording and redirect fixes. No frozen medical expectation changed. Syntax checks passed for the 14 public JavaScript files and both new browser runners. The Node care denial test passed.

| Check | Result and scope |
|---|---|
| [Safety](safety0.json) | 180 cases, 100/100 emergencies, zero false positives on 80 negative cases, zero unsafe outcomes, 178/180 action agreement. Aspirin and seizure education returned undetermined. |
| [Retrieval](evaluation.json) | Installed knowledge 126/129, original comparison 111/129, no new regressions. Wrist-specific source unavailable for 50. Ear-pain abstentions on 126 and 127. |
| [Multi-turn](metrics.json) | 40 development and 12 holdout conversations passed. The completed frozen runs were retained after interruption. |
| [Chromium](final/review.json) | 14 pages at 320, 375, 390, 768, 1024, 1280, 1440 and 1920 pixels, both themes. 224 layouts, 56 theme stability checks, no overflow or probe warnings. No uncaught script errors. The only console error was the intentional missing-page 404. |
| Access and navigation | Registration, verification, reset, recovery, account and password screens, notice, resend redirect, callback and missing-page recovery. Keyboard search, escape, profile saving, preference persistence, reduced motion, temporary history dialog, privacy, appearance preview, text size, accent, shortcuts and logout exercised. |
| Chat and care | New and restored conversations, saved versus temporary ownership, Enter mode, emergency response and report, assessment text review, facility tabs, area search, location plot, sort/filter and denial fallback. No emergency call or external directions request. |
| [Live public checks](final/live.json) | Enabled Google button, duplicate suppression, retry after intercepted failures, registration notice, theme persistence, callback cancellation and malformed code handling. Duplicate code rejected before exchange. Single test code reached an intercepted unavailable token endpoint. |
| Callback success | Separate browser fixture intercepted both exchange endpoints and dashboard navigation. Exactly one POST with fixture state and CSRF, verify then success phases, dashboard navigation observed. No real OAuth session was created. Empty-code rejection verified by code inspection and missing-code browser path. |
| [Standard](checks/standard.json) and [member](checks/member.json) | 20 and 80 configurations without recorded layout issues. Synthetic sign-in and sign-out, session invalidation, account consent and dashboard access. Standard uses a disposable signed-in fixture. |
| Disposable database | Embedded PostgreSQL exercised restricted users, isolation, withdrawal and re-grant, expiry, stale state, CSRF, profile editing, export, history deletion, purge and unavailable database. [Responsive checks](checks/persistence-widths.json). No hosted migration. |
| [Intake](checks/standard-intake.json) and [expiry](checks/expiry-intake.json) | Synthetic PDF, JPEG, PNG, invalid inputs, drop, refresh, cancel, deletion, logout, ownership and expiry. |
| [Reader](checks/reader.json) and [expired reader](checks/expire-reader.json) | Ten layouts. Extraction, original and processed views, review gates, rejection, correction, individual acknowledgement, confirmation, comparison, keyboard points, education, cancellation, deletion, isolation and expiry. No recorded external request or reader script error. |

This distinguishes service checks and synthetic testing from an actual hosted credential exchange. Fresh Google, inbox delivery, OTP and password recovery were not repeated. No exhaustive accessibility, cross-engine, real-device, provider or clinical certification.
