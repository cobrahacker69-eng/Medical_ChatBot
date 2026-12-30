# Functional verification

The integrated Python run passed 433/433 in 55.184 s after the public tour assertion was updated for the tenth disclosure and its fictional safety text. Final affected entry, account and application suites passed 63/63. These overlap the 433. Node care test passed 1/1. All six changed application scripts passed syntax checks.

[Baseline](before/review.json) and [final](final/review.json) each cover 14 routes × seven widths (320, 375, 390, 768, 1024, 1280, 1440) × two themes. No root overflow or page errors recorded. [Intermediate](after/review.json) is retained. Layout counts below overlap.

|Check|Evidence|
|---|---|
|Entry, navigation, guest and recovery UI|[70 auth](checks/auth.json), [100 guest](checks/guest.json), [20 code-entry](checks/digits.json), [10 disclosures](checks/navigation.json). Guest invalid care input produced an expected 422 and console entry. No real code submitted.|
|Provider start|[Google handoff](checks/oauth.json) stopped at the provider boundary. [Live page](final/live.json) intercepted two synthetic failures, checked duplicate blocking and retry, theme persistence and registration acknowledgement.|
|Settings and keyboard|Final fixture verified keyboard destination search with empty and matching results, arrow navigation, system theme, large text, reduced motion, contrast, consent selection without submission, synthetic profile save, history filtering, logout and protected reports.|
|Chat, assessment, emergency, directory|Four [phone/tablet](checks/flows.json) and four [desktop](checks/desktop.json) completions. Theme, title rename/delete, references, copy, area search and emergency navigation. [Context](checks/focus.json) and [fault cases](checks/controls.json) cover retry, blocked storage, chips, sort, empty results and expired access. Six expected network/console events include an aborted chat and care 503/403. No call initiated.|
|Temporary documents|[Intake](checks/standard-intake.json), [expiry](checks/expiry-intake.json), [reader](checks/reader.json), [expired viewer](checks/expire-reader.json). Upload, cancel, file filtering, extraction, original preview, search and category selection, manual entry, correction, confirmation, rejection, comparison, guide, deletion, logout, expiry and isolation. No reader external requests.|
|Disposable PostgreSQL|[20 standard](checks/standard.json), [80 member](checks/member.json), [persistence widths](checks/persistence-widths.json). Consent revision, withdrawal, CSRF, profile, export, stale tab, memory, two users, failure and purge verified in isolated fixtures. Temporary cluster stopped.|

The original live suites timed out during a care listing wait and a chat reply wait. Serial retry passed controls. The interrupted flow file contains four completed cases and a partial next navigation. Only the four missing desktop cases were run separately. No application limit was relaxed.

For replay use a disposable project copy to avoid replacing evidence. Run python -B -m tests.phase6x_browser final, node tests/phase6x_live.cjs and python -B -m tests.phase6x_controls desktop. The latter two require port 5000. tests.phase6x_replay supports reader, pg and live. Run live cases serially. Use unittest discover -s tests and node tests/care.test.js for regression.
