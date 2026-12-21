# Local temporary document API

Base `/api/documents`. All requests require the verified member session. POST requires the existing X-CSRF-Token and same-origin handling. No query parameters, cross-origin support, ownership fields, download or preview route. The opaque handle travels in X-Document after reservation. Dynamic responses use no-store.

|Method and suffix|Input|Success|
|---|---|---|
|POST base|JSON exactly name, mime, size (integer bytes), acknowledged (true)|201 with id. This reserves capacity only.|
|POST /content|X-Document, fixed length raw body matching application/pdf, image/png or image/jpeg|201 with validated metadata only after the worker succeeds|
|GET base|Session|200 with items containing only accepted documents|
|GET /metadata|X-Document|200 with the owned, unexpired snapshot|
|POST /delete|X-Document|200 with deleted true. Cancels pending or removes accepted entry.|

The JSON acknowledgement is mandatory before a handle can be issued. A pending ticket must finish within 90 seconds even though the public expires field gives the final document lifetime. Metadata includes id, neutral filename, kind, size, pages, created, expires, state, extraction_available and review. Dates are ISO timestamps. The client formats local times. Received and validating can be seen through metadata. Validated is the last available state. Extraction remains false. Failed, cancelled, expired or deleted entries cannot be listed or reused. Start over with a new reservation.

Errors have a fixed error message. 400 indicates invalid declaration, incomplete body or header limit. 401 requires sign-in. 403 covers CSRF or local access restrictions. 404 covers absent or foreign handles, including already swept entries. 408 is a transfer timeout. 409 indicates a busy slot or replay. 410 indicates expiry detected at lookup. 413 covers payload limits. 415 covers unsupported or mismatched formats. 422 means structural validation failed. 429 covers quota and request limits. 503 covers unavailable verification, worker failures and unexpected service errors. Never display success based on the reservation alone.

The browser uses native XHR upload progress only when measurable. It switches to indeterminate progress after transfer while awaiting the validated result. Reload retrieves server state. A failed cancellation response prompts a refresh. The submit action supports explicit re-selection and duplicate filenames with separate IDs.
