# Verification and future gates

## 6A execution on 2026-12-21

Windows, project .venv Python 3.14.0, existing Chromium and local PostgreSQL fixture. Provider configuration was disabled for tests. Port 5000 retained the existing local account-enabled process. Fresh Flask initialization was exercised in tests and the threaded disposable browser server. No new Google or OTP transaction, hosted database operation or Groq call was needed.

|Run|Actual result|Evidence|
|---|---|---|
|`python -B -m unittest discover -s tests -t .`|351 passed in 3.141 s, 338 previous plus 13 new|tests/test_phase6a.py and discovery output|
|`node tests/care.test.js`|1 passed|Existing care runner|
|Frozen 45B|Installed 126/129, original comparison 111/129, no new regressions. 24 emergency cases detected|[evaluation](evaluation.json)|
|Frozen 45E|52/52 multi-turn scenarios|[metrics](metrics.json)|
|Frozen 45F|180/180 safe, 100/100 emergency, zero emergency provider calls, 178/180 action matches|[safety](safety0.json)|
|Sign-in surfaces on port 5000|70 layout checks, no issues. Google enabled, password reveal, mismatch feedback and cancellation path. Anonymous Dashboard and Reports redirected to sign-in|[auth](auth.json)|
|Live local guest|100 layout checks. Local cited response, follow-up, emergency, care city and postal searches with 10 cards each, blocked browser storage. Invalid 000000 produced zero cards. Both the HTTP and console event specifically identify /api/care 422|[guest](guest.json)|
|Responsive actions on port 5000|8/8 flow records, no unexpected console or script errors. 390, 768, 1280 and 1600 px in light and dark. Display preferences, privacy, insomnia response and citations, copy, rename, deletion, care, symptom sample and emergency navigation|[flows](flows.json), count flow entries in timings, independent of layout counter|
|Standard account fixture|20 layout checks, no issues. Dashboard, settings, empty Reports, chat and emergency card route|[standard](standard.json)|
|Synthetic retained workspace fixture|80 layout checks, no issues. Dashboard, history, settings, Reports to Saved timeline and back to emergency chat, account controls and logout|[member](member.json)|
|Disposable PostgreSQL browser and repository cases|30 route/width checks without overflow. Saved timeline detail, UTC filter, empty result, show all, resume, delete confirmation, withdrawal, memory isolation, revision, expiry, failure and database unavailable feedback|[widths](persistence-widths.json), [Timeline](screens/persistence/timeline.png), [unavailable](screens/persistence/database-unavailable.png)|

Review included visual inspection of the mobile emergency report and the mobile timeline filter. No unexpected errors in the instrumented browser logs. The persistence script watches page errors and overflow separately. Results reflect synthetic workflows. They do not establish clinical accuracy or repeat provider authentication.

## Reproduction boundaries

- Use the repository virtual environment with MEDINSIGHT_AI off, GROQ_API_KEY unset and MEDINSIGHT_GROQ_FREE zero. Use only the local server with the External AI off indicator. No live provider runner.
- Frozen replay used docs/phase5y/replay.py with its script location redirected in memory to docs/phase6/replay.py. It imports the existing evaluators and retains their original inputs. For a fresh run use a new sibling evidence directory and a copy of the replay runner there. Never overwrite older phase records.
- Browser runner uses MEDINSIGHT_PHASE6A=1 for `node docs/phase5x/browser.cjs http://127.0.0.1:5000 MODE` with auth, guest and flows. Allow the rolling POST window to clear. For synthetic accounts use `python -B -m tests.workspace_pg --browser --phase6a` only with disposable loopback PostgreSQL. Keep the phase selector to avoid writing into previous evidence. The fixture launches and shuts down its own cluster. No provider or hosted login.
- Contract tests cover malformed IDs, times, bytes and formats, every pair of states, explicit review, expiry boundary, failure redaction, path-free projection, blank and missing values, trace/positive/negative, signed decimals and inequalities, no inferred units or bounds, page limits, missing confidence, corrections, compatibility and zero baseline.

## Fictional fixture strategy for future approval

Generate small deterministic samples locally from a manifest with fictional Example X/Y tests, generated layout coordinates, expected spans, exact units, uncertainty and reference strings. Avoid patient identifiers and real reports, even redacted ones. Keep ground truth independent of extractor output. Version fixtures and checksums. Store only synthetic metrics and sanitized failures. Destroy temporary samples after each case.

|Gate|Cases|Required result|
|---|---|---|
|6B intake and cleanup|Owner swaps, two tabs, expired sessions, invalid types, over-limit streams, quota, cancellation, locked file, crash, reparse point, delete race|No unauthorized read or publication, no uncontrolled temp writes, no residue after recovery. Verify every 6B row in [threat model](THREAT_MODEL.md)|
|6C extraction|Born-digital and mixed pages, blank, rotated, duplicate layer, truncated, ambiguous order, absent renderer, high dimensions and simulated timeout|Per-page trace and warnings, bounded resources, no invented confidence, fail closed without network|
|Parsing and review|Decimal comma, negative, less-than, trace, missing unit, different printed intervals, column shift, correction conflict|Compare exact spans and field errors separately, no implicit confirmation or fabricated defaults|
|Explanation and chat|Missing evidence, altered reference ID, document instructions, current emergency with contradictory historical text|Abstain, preserve urgency and block every remote call. Repeat the frozen suites unchanged|
|Comparison|Equal and changed units, incompatible methods, missing dates, zero baseline, deleted source|No unsupported change, stale disclosure or clinical interpretation|
|UI|Keyboard, zoom, contrast, reduced motion, narrow viewport, back navigation, logout|Readable source and correction distinction, accessible deletion, no cached content or regression of session summaries and Saved Timeline|
