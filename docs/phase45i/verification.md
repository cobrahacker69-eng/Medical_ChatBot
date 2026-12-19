# Integration, privacy and operational evidence

## Live and simulated services

- [Live run](live.json) used the saved Windows runtime through start-local.ps1 -Groq -Smoke and live.py. The catalog returned HTTP 200 and listed both approved models. The configured openai/gpt-oss-20b received at most three free synthetic guest requests. Asthma and Ear Disorders were accepted with matching local titles and relevant focus or hearing questions. Malaria returned local evidence and a focus question. Acceptance 2/3, fallback 1/3. Transport observations were 429, 510 and 359 ms. End-to-end observations were 451, 536 and 379 ms. The two metered replies used 1,184 prompt and 246 completion tokens combined. No usage or exact failure cause was available for the third. Model listing does not verify the account billing plan. No paid service was enabled.
- The 84 offline and 84 fixture executions exercise controller policy. They cannot measure live model quality. Quota, timeouts, malformed output, prompt boundaries, consent, retries and tab opt-out use synthetic tests. No deliberate live rate-limit exhaustion. The independent safety path bypasses generation. No identifiable patient or account input was used for live AI.
- [Hosted configuration](hosted.txt) used start-local.ps1 -Accounts -Google -Check. The restricted PostgreSQL grants and RLS checks passed. Email signup, confirmation and Google provider switches were enabled. [Prior operator verification](../authentication.md) covers actual code delivery, reset, Google return and a two-user check. No authorized synthetic login secrets were supplied for a fresh hosted session. No hosted records changed. Real sign-in, profile persistence, token revocation, browser session restoration and cross-user access under current hosted identities remain open. Avoid repeating delivery tests until an auth change warrants them.
- python -m tests.isolated_postgres returned exit 0 against disposable PostgreSQL 19 with fresh credentials, verified local TLS and hosted settings removed. Migration, restricted roles, owner-only access, forged identity denial, pooled identity cleanup, rollback, consent combinations, profile edits and concurrent operations are covered in tests/postgres_cases.py. This confirms local policies only. Local fixture browser verification separately covers account editing and logout.

## Security and data flow

|Path|Evidence and limit|
|---|---|
|Browser to Flask|local_demo.py checks loopback, trusted hosts, POST origin, CSRF, 64 KiB size and process-local throttling. CSP, frame denial, MIME protection, limited permissions and no-store cover private pages. Session cookie is HttpOnly and Strict. Secure transport remains a deployment requirement. No external proxy support.|
|Account and database|accounts.py verifies identity, rotates the session and checks current sharing permission. Bound SQL and role-restricted transactions in database/accounts.py use the verified owner. Login and callback credentials never belong in chat. Profile lookup failure denies AI. Guest and signed-in histories are separated.|
|Temporary chat|Session storage selects a conversation and holds the per-tab switch. localStorage holds display preferences. Chat state stays in process memory and expires after 20 idle minutes with lazy cleanup. Report reads do not refresh it. Server restart clears it. Browser copies, screenshots and memory dumps are outside this guarantee.|
|External services|groq_ai.py sends a reduced context, selected passages and allowed follow-ups. Explicit short terminology lookup has a separate path. Guest processing follows configuration and tab opt-out. Signed-in processing also requires current consent. Optional live terminology and medication lookups have separate switches. Withdrawing AI consent cannot recall data already sent. No durable health memory was enabled.|
|Rendering and errors|Jinja escaping, DOM textContent and restricted source origins protect the main rendering paths. Provider error handling returns generic text. Log review and synthetic tests cover sanitized paths. No exhaustive infrastructure or hosted-log inspection. Keep requests, raw provider bodies and session tokens out of diagnostics.|
|Supply chain|pip check passed. pip-audit was unavailable. [PyPI release metadata](packages.json) showed no reported non-withdrawn advisories across 23 installed versions. This omits OS, browser, native binary, JavaScript and unpublished vulnerabilities. Version ranges are not a lockfile.|

[audit.json](audit.json) records the initial Git-visible inventory scan including pending files. The one credential-pattern candidate in tests/isolated_postgres.py is a dynamically formatted local URI with random per-run secrets. No live credential was confirmed by the scan. Keep instance, runtime.dpapi, certificate material, environment files and archives ignored. Rotate any previously shared or potentially exposed provider keys, database passwords, session secrets and auth tokens at their issuers, revoke affected sessions and refresh the local vault. Rotation was not performed. Pattern matching cannot certify absence of sensitive data.

## Knowledge and evaluation provenance

SQLite integrity and foreign key checks passed. Counts matched at 1,017 topics and 5,129 passages including search rows. No malformed topic URLs, empty or orphan passages were detected. The local archive digest matches the release table for 17 December 2026. This establishes internal consistency, not an independent signature. Missing and corrupted disposable databases returned no matches. Rebuild with [import instructions](../phase45b/README.md) and [current v2 notes](../phase45d/README.md). Never overwrite a valid index with an unchecked download.

Courtesy of MedlinePlus from the National Library of Medicine. Retain [NLM reuse boundaries](https://medlineplus.gov/about/using/usingcontent/) and release attribution. Exclude licensed encyclopedia articles, images and linked content from redistribution. The importer uses English topic summaries and metadata. The live medication path is informational, with formulation and version limitations. No prescription, dosing, comprehensive interaction or diagnosis validation is implied. URL shape, topic provenance and fixture grounding were checked. No exhaustive external link crawl or independent clinical relevance review. Keep OpenStreetMap attribution and review ODbL obligations before distributing a derived directory.

## Browser and accessibility

The guest launcher served loopback port 5000. The [separate fixture](../phase45h/preview.py) on 5001 simulated accounts and zero available Groq calls. [Browser checks](browser.cjs) covered the [H control inventory](../phase45h/audit.md), including registration validation, masked OTP/countdown, reveal, login, dashboard resume, follow-ups, multiple complaints, opt-out, interrupted delivery retry without duplicate turns, refreshed conversations, a second tab, emergency escalation and reports, display and privacy settings, account edits, sign-out and denied reports. The second tab tests restoration, not a simultaneous mutation race. [Additional flows](flows.cjs) passed public emergency, notice, synthetic verification, password challenge and cancellation, recovery, device search and empty results.

Bengaluru area search used the local directory, facility filter, alphabetical sort and simulated location radius. Denial was handled without blocking manual entry. Directions are outbound links. No hospital was contacted, emergency link activated or real GPS location transmitted. No real-world verification of listings, opening times or capabilities.

[Browser results](browser.json) cover 320, 390, 768, 1280 and 1600 px widths in Chromium with reduced motion. No measured container overflow, uncaught page errors or missing labels under a basic visible-control heuristic. Closed disclosure contents were excluded. This heuristic does not compute full accessible names. Keyboard send, drawer dismissal, visible text, dialog behavior and focus styles were checked. Native labels, live log and status roles are present. Primary teal on white has approximately 6.6 to 1 contrast. No comprehensive WCAG audit, physical-device testing, screen reader, high-zoom, Safari or Firefox testing. External destinations, every control permutation and clipboard success were not independently verified.

## Performance

Windows 11, Python 3.14, loopback Flask and headless Chromium. Values are milliseconds with median and nearest-rank P95. Browser samples span different viewport sizes, so small-sample tails are maxima. DOMContentLoaded excludes later async work. Startup includes interpreter import and first test-client GET. Concurrency uses four in-process workers and 40 synthetic guest workflows with alternating ordinary and emergency messages and owner checks. Timing varies substantially with host load.

|Operation|n|Median|P95|
|---|---:|---:|---:|
|Startup|7|2293|4253|
|SQLite title search|100|0.928|1.853|
|Symptom processing|100|0.188|0.427|
|Emergency detection|100|0.198|0.451|
|Four-worker workflows|40|23.206|268.209|
|Offline chat across checkpoint runs|418|2.740|12.496|
|Live Groq transport|3|429|510|
|Live chat end-to-end|3|451|536|
|Dashboard DOM|5|71|91|
|Chat DOM|5|116|206|
|Care DOM|5|77|342|
|Reports DOM|5|75|146|
|Sign-in DOM|5|47|394|

The audit process measured 83.6 MiB working set and 84.4 MiB peak after scanning and tests. This is not production capacity. Microbenchmarks preceded the last vocabulary corrections. Checkpoint offline timings include them. Repeat under controlled host load before optimizing. No evidence warranted caching private pages or weakening validation.
