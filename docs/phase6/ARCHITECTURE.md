# Temporary medical documents

## Integrated local design

The Reports page uses the existing account-only document API. Native text and bounded OCR workers supply candidates. Rule suppression is restricted to the orientation copy. The original viewer, row evidence and manual path remain available. The backend checks session binding, document, row, source page and revision before acknowledgement. Corrections revoke acknowledgement. Confirmation records human transcription review only.

The comparison endpoint reads current confirmed rows under the same lock. Simple decimal literals up to 14 characters with a unit are eligible. The browser groups by the exact name and exact printed or corrected unit. No conversion or alias merging. It shows source labels, literal values, flags and optional two-sided intervals. Dates are explicitly entered for each selected source and never submitted. Distinct dates drive a time-scaled dot plot with a keyboard equivalent and exact text list. Closing removes the DOM. It also closes on tab hide or a bounded expiry timer. No long-term history.

A separate guide in Reports and Health chat uses ten fixed topics in medical_reports/education.py. Only an explicitly selected topic index travels in a URL fragment, removed on opening. No measurement passes to the guide. Follow-up controls cover units, intervals and clinician questions. The normal chat thread, emergency routing and Groq consent logic are unchanged. Source links go to public articles only when chosen. The [lab guide](../../templates/lab_guide.html) and topic inventory supply source links. Categories are literal labels for browsing, never diagnostic classifications.

The interpretation flag remains false. There is no individualized interpreter. A future implementation must independently authorize and validate an interpretation path. Changing a display flag would not implement one.

## Boundary in 6A

medical_reports is a pure Python package, like the existing database package with a narrower remit. config owns disabled policy, contracts owns immutable data, lifecycle owns transitions and public errors. No import by app.py, blueprint, upload, worker, storage, OCR, interpretation or new UI. Tests use fictional objects only. Field validation cannot determine whether extracted data is true.

## Proposed sequence and ownership

Subphase labels below describe proposed gates beyond 6A. Each needs review. The Flask composition root would register a thin blueprint only after the implementation passes its gate. Services receive verified server context and bounded inputs. Workers receive no Flask context, provider configuration or account credentials.

|Step|Responsible component and handoff|Reject or abstain when|
|---|---|---|
|6B submission|Member-only adapter checks verified UID, new session binding, specific temporary notice, CSRF, rate and capacity before reading. Reserve an opaque handle.|Guest, expired session, unavailable verifier, unexpected fields or excess work|
|6B file validation|Count a bounded stream independently of Content-Length. Check exactly one part, declared format, extension and header before accepting quarantine.|Missing, mismatched, ambiguous or oversize input|
|6B temporary isolation|Private store writes under generated names and records owner, creation, deadline and revision. Untrusted bytes stay quarantined.|ACL, quota, ownership or atomic creation fails|
|6B type detection|Restricted structural probe determines format from bytes and page or image bounds. 6C decoder must independently confirm before use.|Unsupported, encrypted, active, malformed, mixed or unverifiable content|
|6C text extraction|Resource-limited local process yields page-indexed text fragments, source anchors and warnings. Preserve reading order uncertainty.|Limit exceeded, unreadable structure or partial output|
|6C OCR fallback|Only approved raster inputs or safely rendered missing-text pages, within the same total budget. Record method for each region and avoid duplicate text.|No renderer, ambiguous layering, OCR unavailable or unreliable|
|Later structured extraction|Group candidate rows by page and region. Preserve raw names, values, comparators, units, flags and printed intervals beside parsed candidates.|Never infer absent fields or combine unrelated columns|
|Quality gate|Check provenance, decimal separators, limits, duplicates, contradictory layers and missing information. Mark uncertain and route successful extraction to review.|No usable source yields failure|
|Review and correction|Owner sees original and editable copy side by side. Explicit approval commits one reviewed revision. Exclude unresolved rows.|Stale revision, missing evidence or incomplete confirmation|
|Knowledge retrieval|Map approved test IDs to vetted topics. Query only the local library, with bounded passage IDs.|No credible test-specific evidence|
|Explanation|Build separate reported, edited, calculated and educational sections with cited sources and limitations.|Unsupported advice, identifiers outside selected evidence or inadequate context|
|Report conversation|Bind a dedicated temporary context to owner, document and reviewed revision. Screen each user turn for urgency first.|Expired, superseded, unreviewed or withdrawn material|
|Optional comparison|Authorize and lock both reviewed sources in consistent ID order. Show dates, original units, normalized measurements and limitations.|Unknown alignment, assay, units, censored values or invalid baseline for percentage|
|Cleanup at every stage|Revoke access, stop jobs and remove dependencies, previews, OCR text, corrections, discussions and comparisons.|Unconfirmed cleanup stays inaccessible and schedules retry|

## Temporary storage design for review

The existing Chats lock, capacity check and prune pattern are useful examples. Its CSRF-keyed in-process transcripts, idle refresh, retry snapshots, summary traversal and absence of durable orphan cleanup are unsuitable for document payloads. Do not extend chat memory, saved messages, health profiles, session cookie, sessionStorage or localStorage with document data.

- One local coordinator first. Keep an in-memory registry keyed by UUID4. Bind a second random UUID server-side to the verified account and rotated session generation. Require both matches and a live deadline for every action including metadata, status, preview and deletion. Treat a handle as a locator only. Do not put names or handles in logged query strings. Deny on expiry, restart, lost state or verification failure.
- app.py currently caps requests at 64 KiB and local_demo.py checks the same setting. Design a route-specific ceiling with bounded multipart overhead before parsing, a private stream factory and header CSRF. Leave ordinary requests unchanged. Avoid implicit Werkzeug spooling into shared temp. Reject unknown sizes unless actual bytes can be enforced. Validate while streaming, then probe in quarantine. Never trust a signature alone.
- Use an application-owned non-synced root outside the repository, public tree and shared downloads. Restrict Windows DACL to the service identity and necessary system principals, or 0700 directories and 0600 files on POSIX. Verify inheritance. Use exclusive creation, random names, safe parent handles and no reparse points or symlinks. Refuse an unsafe root. Keep scratch files and subprocess temp there. No static file mapping, public URL, shell invocation, external renderer or automatic link fetch. Return only authorized inert previews with no-store.
- Absolute 20-minute ceiling from receipt, shortened by logout, expiry, withdrawal or explicit deletion. Never extend by polling. Check wall deadline and a monotonic budget at claim, read and publish. A job holds a lease with revision. Deletion locks the registry, marks revoked and advances revision before waiting, then cancels and joins workers outside the lock. A finishing worker rechecks owner, state, revision and deadline under lock before publishing. Drop stale outputs. Revoke comparisons referencing either source. Distinguish immediate denial from confirmed erasure.
- Close readers and handles, unlink only owned entries, verify absence and then acknowledge deletion. Retry sharing failures under quarantine. Use finally blocks, periodic sweep and exclusive startup sweep of orphaned private job directories before accepting work. Never follow links or traverse unknown entries. Fail closed if recovery cannot be proved. Avoid content-bearing crash dumps and backups. File unlink cannot guarantee physical media erasure. No permanent store or hosted dependency.

## Medical safety requirements for later stages

Run deterministic conversation and emergency checks on the user's current words before retrieval or any explanation. Preserve prior urgency floors and the emergency link through errors. A historical phrase or negation in a file must neither assert current symptoms nor suppress an alert. Treat all document text, metadata and corrections as untrusted data, never instructions, URLs, code, tools or executable markup.

Use knowledge.Library, retrieval.rank and local evidence with a closed set of verified test topics. Do not send report content or derived searches to Groq, Medline web adapters, medicines, maps or ordinary chat. Adapt chat.validate_plan's passage membership and question checks, then verify relevance and support for each statement. Resolve references only from curated records. Reject unknown citations or unsupported claims and show the reviewed facts with an abstention. Existing topic coverage does not guarantee laboratory evidence.

Keep source page and verbatim excerpt, proposed correction and lab's own flag distinct. Use only the applicable printed interval with matching unit, method and population. Never invent a normal range or infer an applicable demographic. Flag ambiguity, incompatible values and missing inputs. Require user correction or exclusion. Invalidate dependent views on edits. Label confirmation as user review only. No diagnosis, reassurance from a single result, medication or dosage instructions, independent urgency thresholds from lab numbers or conclusions about clinical significance from a delta. Offer supported general education and questions for a professional. No claim of clinical validation.
