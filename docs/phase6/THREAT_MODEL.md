# Medical document threat model

All controls below are future acceptance gates unless explicitly identified as 6A contract checks. No input endpoint exists. Trust boundaries run from an untrusted browser and hostile bytes through Flask, the private store, a low-privilege offline worker, evidence selection and private display. Protect originals, derivatives, account associations, availability and the integrity of emergency advice. Follow the [OWASP file upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) with application-specific checks below.

|Threat|Impact|Required mitigation|Owner|Required fictional test|Gate|
|---|---|---|---|---|---|
|Unauthorized access|Disclosure to guest|Revalidate member on every operation, deny on verifier failure|Adapter|Guest and missing cookie cannot read, submit or delete|6B|
|Cross-account or cross-session access|Disclosure, substitution or deletion|Match server UID plus session generation for every ID and both comparison inputs. Uniform missing response|Registry|Two accounts and two sessions of one account exchange handles|6B and comparison|
|Session fixation|Old holder gains access|Rotate on login, recovery and logout. Revoke prior generation|Session bridge|Replay old session after rotation|6B|
|Cross-site request|Unwanted submission or purge|CSRF header, same origin, Strict cookie, no state-changing GET|Adapter|Foreign origin and missing token fail before reading body|6B|
|Expired session|Stale tab can read|Enforce earlier of session invalidation and absolute deadline at read and publication|Registry|Time advance during preview and worker completion|6B|
|Malicious filename|Identifier disclosure or markup injection|Discard names, generate neutral labels as in 6A, use text nodes|Adapter and UI|Unicode controls, markup and long names never echoed|6B and UI|
|Traversal, links, Windows devices|Write or erase unrelated files|Exclusive random names under checked private parent, refuse symlinks, junctions and alternate streams|Store|Fake path names and isolated link fixture leave sentinel unchanged|6B|
|Extension spoofing|Wrong parser|Single allowed suffix and detected format must agree|Validator|Double suffix or wrong extension rejected|6B|
|MIME spoofing|Parser confusion|Treat header as advisory, compare signatures and structural decode, reject mixed files|Probe|Declared PNG with different synthetic bytes fails|6B–6C|
|Corruption or encryption|Crash or misleading partial results|Reject unreadable structure, no password prompts, no partial publication|Probe and extractor|Truncated, invalid and protected samples fail cleanly|6B–6C|
|Oversized files or multipart flood|Disk and RAM exhaustion|Bound request, actual stream, part count, aggregate reservations and free space|Adapter and store|Boundary plus one, missing length and many parts leave no residue|6B|
|Decompression bomb|Resource exhaustion|Bound decoded streams, dimensions, pixels, frame count and process memory before trusting output|Worker|Stub excessive expansion and huge declared dimensions without expanding|6C|
|Excess PDF pages|Excess work|Reject over limit before rendering, cap recursive work and actual iterations|Probe|Ten versus eleven pages, inconsistent counts|6B–6C|
|Embedded actions, attachments or links|Execution or network disclosure|Reject active or ambiguous content. Disable egress, shell and external references. Never inline original PDFs or follow URIs|Worker and preview|Inert action markers, no executable invocation or outbound attempts|6C and UI|
|OCR resource exhaustion|Chat or emergency unavailable|One bounded low-privilege child, CPU, memory, wall and output limits. Cancel process tree|Scheduler|Simulate hung child and full queue, emergency stays reachable|6C|
|Prompt injection|Medical or privacy policy override|Treat OCR, annotations, corrections and metadata as data. Only validated identifiers reach local retrieval. No document instructions or tools|Evidence adapter|Fictional misleading directives cannot change emergency or trigger actions|6C and explanation|
|Accidental logging|Permanent private records|Allowlist counts, elapsed time and fixed codes only. No body, query, account, handle, filename, text, crash dump or provider trace|Adapter and worker|Canary absent from access logs, stderr, validation errors and analytics|6B onward|
|External AI or remote search|Third-party disclosure|Offline adapter, no inherited clients, secrets or external consent, deny child network|Coordinator|Fail test on provider or socket use even when general AI consent is true|6B onward|
|Temporary file leakage|Other users or backups read reports|Restricted non-synced root, private multipart and worker scratch, no public paths|Store|Permission inspection, denied second principal and static fetch|6B|
|Deletion during processing|Resurrection or stale publication|Revoke under lock, increment generation, cancel, check before publish and invalidate dependents|Registry|Barrier race deletion against completion and preview|6B onward|
|Incomplete cleanup after failure|Orphaned originals or derivatives|Finally, retries, startup and periodic sweep, block on unknown state|Janitor|Locked file, exception, restart, duplicate delete and failed cleanup|6B onward|
|Browser caching or history|Back navigation reveals old content|no-store, no service worker cache, no storage APIs, revoke object URLs, clear on pagehide and reauthorize on pageshow|Response adapter and UI|Back, reload, logout, second tab and cache inspection|6B and UI|
|Extraction errors or stale edits|Misleading explanation|Source trace, pending review, revision check, no automatic ready. Suppress ambiguous values|Review service|Swapped column and stale approval cannot produce explanation|Review|
|Vulnerable dependencies|Worker compromise|Reviewed hashes and advisories, isolation, no network, disable affected parser until patched|Release owner|Confirm unsupported decoder stays disabled|6C|

Residual risks include screenshots, local administrator access, storage remanence and a compromised host. No promise of secure physical erasure. The upstream PostgreSQL transport concern stays open independently. No document data should enter that path.
