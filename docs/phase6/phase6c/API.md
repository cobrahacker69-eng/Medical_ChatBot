# Reading API

Same /api/documents blueprint, signed-in identity and X-Document handle as [intake](../phase6b/API.md). POST requests also require X-CSRF-Token. No owner, body text or file path accepted from the browser. No query parameters. Private no-store responses.

|Operation|Response|
|---|---|
|POST /extract|Synchronous, returns 200 metadata after publication. Indeterminate UI during work. No raw page body in this response.|
|GET /metadata or GET base|Current document or owned list with state, extraction, can_extract, read_pages, review_pages and extraction_available. No page text.|
|GET /page|X-Page selects a one-based page after review_required. Returns document_id, page, method, primary character count, quality, warnings, text, optional alternate_ocr and nullable ocr_confidence.|
|POST /cancel|202 signals the current attempt. Wait for cancellation and worker teardown before retry.|
|POST /delete|Existing deletion revokes source, result pages and active job.|

Extraction statuses include waiting, extracting, review_required, partial, ocr_required, cancelled and failed. Per-page status also distinguishes blank, unreadable and text_extracted. Direct PDF, OCR and mixed methods are distinguished. No text means no claimed reading method. A partial response can have readable text and warnings. All pages require human review. No public raw-text write or approval operation.

400 invalid page or headers, 401 missing or expired identity, 403 origin or CSRF, 404 unknown or removed handle, 409 state conflict, cancellation, busy or retry limit, 410 expiry at lookup, 415 unavailable image OCR, 422 resource or unreadable document failure, 429 rate limit, 503 worker or service failure, 504 timeout. No exception detail or worker output in an error. Retrying starts a new attempt from the validated source, once only. After two terminal attempts delete and resubmit.
