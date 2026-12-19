# MedInsight AI · Phase 4.5H

[Frontend audit and evaluation comparison](audit.md) · [50 screenshots](gallery.html) · [Automated test log](tests.log) · [Browser checks](browser.json) · [Benchmark log](metrics.log)

## Local implementation

- Updated app.py and chat.py for member-only dashboard and report views, UTC turn timestamps and current-question answer options. No change to model configuration, scoring, medical rules, evidence selection or database schema.
- Added templates/dashboard.html and updated templates/base.html, chat.html, reports.html, settings.html, emergency.html, care.html, access.html and tour.html. The shared shell also styles symptom assessment, results and guest preferences.
- Updated public/access.css, style.css, shell.js, chat.js and care.js. Retained native controls, Flask, Jinja and the existing scripts for account validation, OAuth callback and assessment actions.
- Added tests/test_workspace.py, this report, audit.md, gallery.html, preview.py, browser.cjs, flows.cjs, regressions.py, logs, six JSON files and 50 PNGs under the phase documentation directory except for the test module.

## Results

All 321 original tests and three new workspace tests passed in 4.308 seconds. The new tests cover quick replies and escalation, separate session ownership, and expiry without extending retention. All frozen evaluations completed. See the [medical results](audit.md#medical-comparison) for remaining deviations.

| Browser pass | Result |
|---|---|
| 320 × 844, 390 × 844, 768 × 900, 1280 × 900, 1600 × 900 | 110 sampled states, zero measured horizontal overflows on the document and checked containers, zero uncaught page errors |
| Guest launcher | Guest entry, interrupted response after server acceptance, same-request retry, single restored turn and reference disclosure passed |
| Synthetic member | Registration validation, six-digit verification and resend cooldown, password reveal, sign-in, profile update, sharing preference withdrawal and restore, display persistence, sign-out and protected redirect passed |
| Chat and navigation | Quick answer, follow-up, multiple complaints, refresh, dashboard resume, emergency escalation, new chat, rename and delete, keyboard send, sidebar open and close, modal and Escape passed |
| Medical tools | Assessment chip, sample and result, guest emergency access, India dial link inspection, manual search, denied location, alphabetical sort, simulated coordinates, radius and clinic filter, empty area passed |
| Separate recovery pass | Notice, password-change challenge and cancel, recovery code and password reset passed with a simulated provider |
| External AI | Forced unavailable budget with local evidence, then explicit tab opt-out passed. No live inference requested |

Visual review identified empty status space, outdated tour text and low visibility of the mobile fallback notice. Corrected these and repeated the browser run. Screens include [desktop dashboard](1280-dashboard.png), [mobile emergency assistance](390-emergency.png), [quick replies](390-multi.png), [eligibility and consent](390-privacy.png) and [mobile results](390-results.png).

## Performance

Combined uncompressed public CSS and JS grew from 47,028 to 54,895 bytes (+7,867 bytes). This is a source inventory across all pages. There are no new runtime dependencies or third-party asset requests. Restoring a conversation now requests one scroll to the last response instead of one per response. Median DOMContentLoaded completion across the five local Chromium widths measured 150 ms for sign-in, 125 ms for chat, 79 ms for dashboard, 80 ms for care and 83 ms for reports. These are navigation timings with browser instrumentation, excluding asynchronous chat completion. No comparable pre-change navigation run was available.

## Reproduction and scope

Run the project unittest discovery from the repository root and run docs/phase45h/regressions.py with the project interpreter. For browser checks start start-local.ps1 with -GuestOnly and launch docs/phase45h/preview.py separately. Use Node with PLAYWRIGHT_CORE pointing to the installed Playwright core directory. Run browser.cjs then flows.cjs once against a fresh fixture. Restart the fixture to reset one-time codes. The fixture is for local synthetic use only. It replaces the account and profile services and has a zero-call Groq budget.

No hosted OAuth, email, real PostgreSQL writes, real GPS, calls or paid services were exercised. Live provider acceptance remains covered by prior work. External destinations and phone actions were not activated. Clipboard success, every external link, every control permutation, screen readers, physical touch devices, Safari and Firefox remain unverified. These are scoped functional checks and visual inspection, not WCAG certification. The directory retains source limitations and may contain names that differ from the mapped facility category. Reports skip busy or expired chats and show the most recent qualifying response per thread. Refresh after a pending response completes. No permanent history, export or map embed was added.

For Phase 4.5I, prioritize authorized hosted account integration tests, real-device and screen-reader checks, and a repeatable browser performance baseline. No subsequent phase was started.
