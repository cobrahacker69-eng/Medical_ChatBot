# Local synthetic testing only

The previous [intake restrictions](../phase6b/SECURITY.md) remain. One single-process registry ties the opaque document to the verified server UID, current session ID and independent binding. The declaration records an explicit acknowledgement separately from health memory, conversation retention and external AI choices. The blueprint calls checked for each operation, checks the live registry under the session lock and distinguishes neither foreign IDs nor other sessions from missing records. Read and cancel require the matching acknowledged document. All POSTs retain origin and CSRF checks. No raw data in URLs, file paths, logs, provider calls, chat memory, browser storage or SQL.

## Resource accounting

|Resource|Limit or bound|Reason|
|---|---|---|
|Source|5 MiB, ten pages, three documents and 10 MiB per session, 32 MiB and 32 records globally|Existing quotas include reserved input bytes|
|Concurrency|One transfer, validation or reading worker across the local process, no queue|Prevents multiple simultaneous decoders. No Flask session lock held during expensive processing|
|Job|30 seconds including worker startup, rendering and OCR, 256 MiB child memory, one process in the Windows Job Object, one OpenMP thread requested|Bounds native libraries and temporary decode allocations separately from Flask|
|Input copies|Original immutable bytes referenced in the parent, bounded pipe input, at most 5 MiB source per worker plus parser copies|No base64 uploads or disk spool. BytesIO, decompression and native decoding count toward the worker cap|
|Image|12 million validated source pixels, 4096 per axis. RGB/RGBA decode may require about 48 MB per full raster. Prepared side at most 2600, up to 6.76 million pixels|Reduce before rotation, use grayscale for OCR, close intermediate images promptly|
|PDF render|Positive page dimensions through 14,400 points, at most six million pixels, side at most 2600|One bitmap at a time. Converted image and raw pixel copy can temporarily coexist with PDFium buffers|
|Result|20,000 characters per page and 60,000 per document across both readings. At most 1.92 million retained characters globally, up to 7.68 MB of Unicode character storage plus object overhead|Independent of the 32 MiB source budget. Truncation is visible. No global duplicate text cache|
|Worker pipe|512 KiB plus one sentinel byte on the receiving side|Cap before JSON parsing. Child also checks serialized length. Transient output bytes, decoded strings, response JSON and one browser page add overhead|

The parent supervises the process while a separate bounded pipe exchange runs. Deadline, cancellation and deletion trigger termination and joining. Cleanup drops the body and result tuple under lock and signals the active operation before permitting publication. Publication checks the live owner, original record, job identity and absolute expiry. The sweeper runs every five seconds. Access checks do not wait for the sweep. Logout, eviction and session rotation revoke the document. The 20-minute lifetime is never extended by extraction. Revocation cannot recall an already delivered response or an explicit clipboard copy.

## Isolation limits

The worker starts with isolated Python flags, an explicit package directory, stripped environment, no service keys, discarded stderr, and the same audit restrictions as validation. Python socket and subprocess events are denied. OCR receives raw pixels with a fixed local model. No document-controlled filename, argument, executable, URL or callback is followed. Browser fixture networking was restricted to loopback. No external request was observed in the reader fixture. Existing account validation may still contact its configured authentication service with session credentials only.

A separate process plus a memory cap and audit hook does not constitute a complete OS sandbox. No kernel-enforced network policy or system-wide packet capture was installed. A compromised native library could evade Python hooks. Do not accept real documents. Host paging, crash dumps, browser display, clipboard and in-flight data can outlive an operation. No physical erasure guarantee. Upstream PostgreSQL TLS remains unresolved. No hosted changes or permanent medical storage.
