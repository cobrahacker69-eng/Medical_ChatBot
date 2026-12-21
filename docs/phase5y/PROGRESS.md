# Phase 5Y integration and reliability
Confirmed clean Phase 5X checkpoint b5433ea019a0e1e8fbb1a2d942bf061acc4fbcb5 on feature/medicare-upgrade. Port 5000 was initially offline. Use only fixed synthetic prompts with explicit external consent in an isolated process. Preserve the account-enabled UI and local-only chat default. No hosted migrations or medical storage.
## PostgreSQL and services
The account-enabled server was started on 127.0.0.1:5000 with -Accounts -Google. Independent Auth settings reported Google, email, registration and confirmation enabled. Knowledge retrieval was available and the regional directory contained 1,837 entries. Optional preference column absent. No hosted schema changes.

The service_check.py diagnostic now distinguishes false from a missing pg_stat_ssl row. Using the configured managed pooler and existing verify-full engine, the client reported TLS active on each of six restricted transactions. Backend pg_stat_ssl.ssl was explicitly false for pg_backend_pid() in every sample. These are separate connections. This result does not prove another transport protection exists. No insecure connection attempt was made. Check the project's incoming SSL enforcement and ask Supabase support to confirm pooler-to-database protection. Do not enable enforcement or change routing without authorization. See [Supabase SSL settings](https://supabase.com/docs/guides/platform/ssl-enforcement) and [PostgreSQL activity statistics](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-SSL-VIEW).

Elapsed milliseconds for the role check, owner context, grants, RLS, TLS metadata, transaction completion and pool handling were 3921.1 on first use, then 482.2, 484.3, 479.8, 469.3 and 480.5. Warm median 480.5 ms. These include network round trips and pool pre-ping. They are not server-only SQL timings. Only read-only metadata was requested under random synthetic UUIDs.

## Deterministic fallback
provider.py with no flags uses synthetic fixtures. In fallback.json, unavailable transport, quota and malformed output all produced local, cited replies for both the initial dengue query and its follow-up. The rate-limit case prevented a second transport call. Opt-out and emergency checks made zero provider calls. No model was asked for an emergency disposition.

## Free-tier Groq consent and outcome
The operator explicitly confirmed free-tier billing and authorized at most three fixed synthetic requests. The isolated child ran start-local.ps1 -Groq -VerifySyntheticGroq. It disabled account and database access and remote medical services in that process. The ordinary port 5000 server kept external AI off. No account consent was changed. Only two Groq transports occurred. Do not repeat this live check automatically. The saved profile must stay private.

| Synthetic case | Groq calls | Elapsed ms | Outcome |
|---|---:|---:|---|
| Opt-out | 0 | 1087.4 | Local response with Dengue source |
| Emergency | 0 | 183.1 | Deterministic emergency response |
| What is dengue? | 1 | 6253.6 | Unsupported claim rejected. Local fallback with Dengue source |
| What are the symptoms? | 1 | 4131.6 | Validated AI selection with Dengue source in the same conversation |

See [redacted provider metrics](groq.json). Total transport time was 8,702 ms across two calls. The provider reported 1,107 prompt tokens and 190 completion tokens. No authentication, rate limit or billing error was observed. This small sample cannot establish a general acceptance rate. The unsupported claim diagnostic means a proposed lead or claim did not match the server-approved options. No raw model data or secrets were saved.

## Retrieval, latency and safety
- [Actual local Chromium run](latency.json) covers three conversations with four turns each. The browser submitted a kidney-stone cause question, its symptom follow-up, a new dengue topic and an emergency, then reloaded the emergency state. Each non-emergency reply was checked against the expected MedlinePlus URL in both JSON and rendered references. The browser saw zero uncaught exceptions or failed HTTP responses during this run.
- From Enter to receipt of the parsed response, median 199 ms. From Enter to visible response, median 210 ms and nearest-rank p95 1,811 ms. With 12 samples p95 is the maximum. These observations include browser overhead and machine load. They are not a production performance guarantee.
- Reviewed the targets of all 19 static note links in evidence.py against MedlinePlus, including [kidney stones](https://medlineplus.gov/kidneystones.html), [dengue](https://medlineplus.gov/dengue.html) and [drug reactions](https://medlineplus.gov/drugreactions.html). All resolved to the expected topics. A reviewed destination cannot guarantee accuracy for every future answer. The server validates source IDs and claim text rather than trusting model-provided URLs.
- [Historical retrieval suite](evaluation.json) scored 126/129 with the installed library, 111/129 in the original comparison mode. No new regressions. ID 50 lacks a verified wrist-specific reference. IDs 126 and 127 intentionally exercise abstention on ear pain. No substitute citations added. Both runs detected all 24 emergency cases.
- [Conversation suite](metrics.json) passed 52/52. [Safety suite](safety0.json) passed the safety checks on 180/180, including 100/100 emergency cases with zero external provider calls. Action agreement was 178/180. The frozen offline cases for aspirin and seizure education returned undetermined rather than information because the response could not verify an explanation. This matches the earlier documented abstentions. No benchmark expectations were changed.
- [Summary](summary.json) is generated by summary.py. replay.py uses the frozen case files and writes new output locally. provider.py with no arguments runs only offline failure injection. latency.cjs needs the running account-enabled server with external AI off.

## Database rerun and browser evidence
- A second set of restricted transaction measurements was 1280.9, 313.7, 288.5, 354.5, 326.3 and 315.0 ms. Warm median 315.0 ms. Same managed pooler and backend SSL-off finding. The user must decide any hosted remediation separately. No downgrade to sslmode, missing certificate workaround or direct endpoint experiment was performed.
- Disposable tests.isolated_postgres passed restricted login, grants, RLS, anonymous and cross-account denial, consent combinations, concurrent changes, restart, rollback, cascade and standard-mode absence of durable medical data.
- tests.workspace_pg passed owner isolation, chat revisions, independent memory edit and purge, withdrawn authorization, stale tabs, duplicate retry and expired session handling. Chromium [standard](standard.json) and [member](member.json) completed their assertions with 20 and 80 layout states respectively, including the protected dashboard and logout. The combined process timed out after the member report was written. A separate --phase5y --persistence-only invocation completed the remaining saved conversation, recovery, export, withdrawal, deletion and database-outage checks. [Thirty persistence layout samples](persistence-widths.json) had no overflow.
- The first legacy browser invocation wrote standard.json, member.json and nine synthetic captures into docs/phase5x. Automated approval review rejected replacing those working copies with the checkpoint originals due to the overwrite risk. During checkpoint preparation all eleven new files were relocated without overwriting any existing record. Original Phase 5X evidence was re-created only at vacant paths from the verified base commit. Subsequent browser runs use MEDINSIGHT_PHASE5Y=1 or the --phase5y fixture flag to route artifacts to this directory.
- Tested the running Flask guest and access pages, including blocked browser storage, dropdowns, sorting, emergency restore, assessment, form validation, and recovery screens. Intentional network negatives were an unmapped postal code (422), dropped chat request, simulated unavailable care service (503) and cookie loss (403). No live signup, OTP delivery or Google login was repeated in Phase 5Y. Phase 5X operator evidence remains historical. Auth settings and form, callback, expiry and recovery regressions were checked. Account settings and consent were not changed on hosted services.

## Reproduction without live AI
Run the repository virtual environment's Python with -B -m unittest discover -s tests -t . and run node tests/care.test.js. For disposable databases use -B -m tests.isolated_postgres and -B -m tests.workspace_pg --browser --phase5y. For the existing browser harness set MEDINSIGHT_PHASE5Y=1 only in the test process. Invoke node docs/phase5x/browser.cjs http://127.0.0.1:5000 with one mode at a time. Samples and reports are synthetic. No large downloads, new packages, pushes, deployment or Phase 6 work.

## Final verification
- 338 Python regression tests passed including the new synthetic reliability test. Node care permission test passed. No live AI calls are made by the regression test.
- 320 browser layout samples across guest, access, focused chat, standard and synthetic dashboards, and OTP fields. The separate persistence sweep checked 30 layouts. The eight responsive workflows across 390, 768, 1280 and 1600 px in both themes completed with no reported errors on rerun. The initial run timed out waiting for a reply on the eighth combination. See flows-initial.json. The repeat explicitly waited for navigation, enabled prompt and actual API response before asserting the rendered answer. The initial timeout is not proof of a backend defect or of its absence.
- Modified local diagnostics, the isolated test launcher and test runners. No website redesign, production configuration change, storage activation, push, deployment or Phase 6 work. The account-enabled Flask server remains on http://127.0.0.1:5000/sign-in with normal chat local.

## Local checkpoint review

[Initial run manifest](initial-run/manifest.json) records separate SHA-256 hashes for each original Phase 5X record and each relocated Phase 5Y capture. The later runs remain separate in this directory. All eleven originals were checked byte for byte against b5433ea019a0e1e8fbb1a2d942bf061acc4fbcb5.

| Initial Phase 5Y file | Individual review |
|---|---|
| member.json | Timing and control enumeration changed, including the health form identifier. No browser issues reported. |
| standard.json | Timing values changed. No changes to controls or reported issues. |
| screens/account-1280-dark.png | Synthetic account, identical to later Phase 5Y capture. |
| screens/account-1280-light.png | Synthetic account, identical to later Phase 5Y capture. |
| screens/account-390-dark.png | Synthetic account, identical to later Phase 5Y capture. |
| screens/account-390-light.png | Synthetic account, identical to later Phase 5Y capture. |
| screens/change-password-390-dark.png | Separate mobile password request screen, no password or code entered. |
| screens/reports-1280-dark.png | Separate desktop synthetic session report. |
| screens/reports-1280-light.png | Separate desktop synthetic session report. |
| screens/reports-390-dark.png | Separate mobile synthetic session report. |
| screens/reports-390-light.png | Separate mobile synthetic session report. |

Final checkpoint verification uses offline regression tests only. No further live Groq calls are authorized. The earlier two-call sample includes one unsupported claim rejected with a cited local fallback. The upstream SSL finding and the three retrieval exceptions above remain open. The optional hosted preference field remains absent. No credentials, real patient histories or production settings belong in these artifacts.
