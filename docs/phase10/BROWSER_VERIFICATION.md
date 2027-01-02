# Local Chromium verification

[Port 5000](live.json) redirected unauthenticated report visits to sign-in at widths 390 and 1366. The account-enabled launcher was restored on resume. Live hosted authentication was not repeated.

An isolated loopback Flask instance used synthetic accounts and the actual document endpoints. [Intake](standard-intake.json), [expiry](expiry-intake.json), [reader](reader.json) and [reader expiry](expire-reader.json) cover upload, consent, preview, extraction, unavailable and unreadable states, correction, review, comparison, account isolation, cancellation, logout and removal. The source-region preview replay passed for result and unit. [Focused range test](range.json) activated Inspect range region with Enter, verified native detail, removed the report and observed no external requests or page errors.

[Matrix](themes-after.json) covered 90 route, theme and width combinations across light, warm, dark, midnight and system. Zero recorded overflow or page errors. Reader scenarios include widths 320 through 1600 in light and dark. This does not imply every control was tested in every theme. See [synthetic captures](screens/).

Reproduction entry points are tests/phase10_live.cjs, tests.phase10_browser with reader, preview or themes, and tests.phase10_range. Redirect outputs before future repeats to preserve historical results.
