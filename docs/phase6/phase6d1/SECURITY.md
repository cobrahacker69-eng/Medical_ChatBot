# Security checks

Authenticated owner scope, same-origin and CSRF, revision checks, guest denial, isolation, file validation, size/page constraints, sanitization, expiry, deletion and untrusted text rendering remain covered by the regression suite. New previews use bounded validated grayscale bytes and canvas. Extracted strings use textContent. Full document content stays local. Reader replay recorded zero external requests. No medical persistence or interpretation. Synthetic failure artifacts contain only generated fields.

Preserve the 5 MiB, ten-page, 30 s and 256 MiB limits. Existing malformed input and oversized/decompression checks remain in place. The restricted worker lacks complete OS isolation and the store remains single-process. [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) remains relevant to installed 13.0.0. No ImageMath integer division or modulo in this path. No dependency change.

Supabase Google and email providers enabled, confirmation required. Client TLS and RLS passed. Warm median 751.5 ms. Backend session SSL reported off through the pooler and optional preference column absent. No hosted changes. The certificate and DPAPI store remain ignored.
