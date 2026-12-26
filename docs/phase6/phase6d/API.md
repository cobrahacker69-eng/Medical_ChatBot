# Authenticated document API

GET /api/documents/labs with X-Document lists the structured set, revision, generated and partial flags. Optional X-Result selects an individual result with provenance. POST to the same path requires the existing origin and CSRF protections plus an exact JSON object with action, revision, id and fields. Read the revision before submitting. A successful write increments it. Stale revisions return 409. Never put document identifiers or values in URLs.

Generate with action generate, empty id and empty fields. Manual uses action manual, empty id and seven strings name, value, unit, interval, flag, page and note. Correct uses action correct, one result ID and the first five strings. Confirm or reject with action confirm or reject, one ID and empty fields. Clear with action clear, empty ID and empty fields. All successful calls return the current snapshot. A new generation requires clearing the previous set.

400 invalid input, 401 sign-in required, 403 CSRF or origin, 404 missing or foreign object, 409 state or capacity, 410 expiry before sweep. No-store responses and sanitized failures. The API derives ownership from the verified session.
