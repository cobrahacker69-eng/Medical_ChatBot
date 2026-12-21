# Contract reference

Implemented in medical_reports/contracts.py, lifecycle.py and config.py. Frozen slotted Python records prevent ordinary mutation. Private records suppress generated value repr. Constructors are for trusted in-process assembly. Never deserialize client state, approvals, IDs or scores directly into these types. No report endpoint exists.

## Types and missing data

|Type|Contract|
|---|---|
|Metadata|Distinct UUID4 document_id and server binding, positive byte size, aware created and expires, optional detected kind and pages, state and optional Failure. Validated through ready requires kind and count. Images have one page. display_name is generated as Report with a detected extension when known. No client name or path field.|
|Metadata.public(now)|Explicit id, filename, kind, size, pages, ISO creation/expiration, state, extraction_available and review. No owner, failure detail, path, text or token. Rejects expired time, cancelled and deleted objects. Caller must authorize before projection.|
|Source|UUID4 document_id, one-based page_number bounded by page_count, Method.PDF or OCR and optional location anchor. Future registry must verify count and ID against the actual document.|
|ExtractedText|Source, nonempty text, tuple of warnings and optional finite Decimal quality from 0 to 1. Only pass a documented calibrated measure. Leave None when absent. No default OCR confidence.|
|Result|Source and verbatim source_text, name, value, optional test_id, finite Decimal numeric, comparator, unit, normalized_unit, interval, lower, upper, qualitative_reference, lab_flag, review and corrected. Negative and fractional values allowed. Comparators include inequality signs. A missing value requires UNCERTAIN with no number. Positive, negative and trace can remain strings. Missing units and intervals stay None. Normalization needs an original unit. Bounds require a printed interval and cannot be inverted.|
|Interpretation|Unedited original plus optional corrected Result with matching source and excerpt. Selected value requires CONFIRMED. Optional range_comparison separates numeric below/within/above from qualitative matches/differs. Explanation, reference IDs, limitations and optional questions are separate. Reference membership, applicability, arithmetic and medical validity need later validators.|
|Comparison|Selected test_id, first and second confirmed Results from distinct report UUIDs, ordered pair of optional report dates, Compatibility, limitations, optional normalized Decimal pair and common_unit, absolute_change and optional percentage_change. No normalized output or deltas for unknown/incompatible units. Censored values cannot be used in normalized pairs. No percentage from a zero baseline. Dates are report dates, never inferred from upload order.|

Example fictional row `Example X <−2.5 u` retains the exact glyphs in source_text and value. A later verified parser could supply comparator `<` and Decimal("-2.5"). Missing is None, never zero or an inferred negative. Records validate structure only. They do not parse text, calculate changes, prove equivalence of numeric and original fields, verify citations or establish clinical meaning. Future comparison uses second minus first in a common unit after method and date checks. Suppress directional claims for unknown chronology.

## Transitions

|Current|Allowed next states|
|---|---|
|received|validating, failed, cancelled, expired, deleted|
|validating|validated, failed, cancelled, expired, deleted|
|validated|extracting, failed, cancelled, expired, deleted|
|extracting|review_required, failed, cancelled, expired, deleted|
|review_required|ready with explicit approval, failed, cancelled, expired, deleted|
|ready|expired, deleted|
|failed, cancelled or expired|deleted only|
|deleted|none|

validate_transition checks edges, exact Boolean approval and failure type. Metadata.transition also checks the clock and builds a new snapshot. Use a new ID for retries. Only review_required and ready expose extraction, with pending and user_confirmed respectively. None of these states represents clinical verification. Callers must take a revision lock, validate actual review and use transitions exclusively. Direct construction represents snapshots and cannot prove history. Revocation and disk cleanup are separate future responsibilities.

Failure is required only on entry to failed. error_response maps the closed enum to an error field with unsupported_format, limit_exceeded, invalid_document, extraction_failed, timeout or unavailable. Other inputs fall back to unavailable. Do not relay exception strings. Future HTTP mapping should distinguish invalid input, 413, 415, 422, stale review and unavailable service without revealing whether another owner's object exists.

## Policy

Existing local_demo.config reads opt-in environment switches. The separate immutable Policy has no environment activation path. LIMITS is the default structural ceiling. Smaller custom limits must also be enforced by a future adapter. These are proposed budgets pending profiling.

|Field|Default and intent|
|---|---|
|processing, permanent_storage, external_processing|All False, constructor rejects activation|
|max_bytes|5 MiB per file, independent of multipart envelope|
|max_pages|10 PDF pages|
|max_side, max_pixels|4096 pixels per axis and 12 million pixels total per image|
|timeout_seconds|30 seconds per extraction job including retries|
|ttl_seconds|1200 seconds maximum from creation|
|concurrency|One local operation|
|formats|pdf, png, jpeg candidate whitelist only|

Limits are positive integers with no Boolean coercion. No settings change the current Flask request cap, account choices or deployment.
