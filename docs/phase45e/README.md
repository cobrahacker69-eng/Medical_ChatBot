# Phase 4.5E temporary conversation management

Local verification on feature/medicare-upgrade, 20 December 2026. Synthetic software checks only. No permanent patient record or external model change.

## What changed

* [complaint.py](../../complaint.py) routes new complaints, education detours, returns, family-member reports and corrections. [conversation.py](../../conversation.py) owns assessment, current observations, summary, safety and question selection. [chat.py](../../chat.py) stages each turn under the existing lock and uses the full session count for synchronization. The existing frontend restores the same message format.
* [Regression tests](../../tests/test_phase45e.py), [evaluation runner](evaluate.py), [scenario definitions](scenarios.txt), [browser runner](browser.cjs) and the outputs linked below are local artifacts. Earlier phase files and benchmark expectations were retained.

## State and lifecycle

The repository key is the session CSRF identity and conversation UUID. The UUID alone grants no access. A Conversation keeps the active complaint in its ordinary fields, with active_id identifying it. archived maps other integer IDs to those same fields. Switching saves the old record. A return can reopen the most recent matching symptom record, including its question and previously shown material. Education and medication detours use separate records. A new session has no health memory from another session.

|Scope|Fields and meaning|
|---|---|
|Session|transcript stores original submissions, messages stores rendered history, events links timestamps, complaint IDs, question context and changes to submissions. safety retains outstanding escalations.|
|Complaint|turns contains assessment text for this complaint. person, mode, conditions, details and observations describe the report. floor and reasons track urgency.|
|Observation|Canonical symptom, phrase, original span, status, system, site, side, timing, severity, progression, triggers, associations and person where known. Time and turn identify provenance. Unknown fields stay absent or null.|
|Questions and retrieval|pending identifies one current question, asked suppresses repeats, answered stores supplied details. topics, shared and evidence_refs track current search scope, prior text and local passage provenance.|

The HTTP bounds are 16 submissions, 1,000 characters each and 3,800 total. Thus at most 16 complaint records are created. Each keeps up to 48 observations. The existing 20-minute idle expiry and 64-entry store apply. No migration is required. Reset, expiration or process loss clears access. Restoration returns messages and the full transcript count, never the private complaint structures. The server rejects a busy or stale turn, replays the most recent identical request and discards failed composition before updating the stored state. An interrupted client can restore after the server completes.

## Questions, evidence and safety

The latest submission and scoped complaint are assessed before optional search or generation. Same-person history also supplies precautionary warning combinations. Emergency takes precedence over urgent. Established alerts remain in the session even when a later message reports improvement, dismissal or a new topic. No automatic downgrade is implemented. The highest outstanding alert blocks citations, providers and routine questions. Family references use relationship labels. Clinical review is needed for ambiguous pronouns, simultaneous reports about different people, and when to retire an alert.

Short answers use the current question. A hearing change prompts a specific loss question. An affirmative loss answer re-enters ordinary warning detection. A negative fever answer becomes an absent observation. Timing, severity, progression and relevant domain questions use supplied details and prior prompts. Uncertain answers can receive a clarification of the same question. A single active observation gets corrected details. Multiple active observations do not all inherit a single answer. Explicit resolution removes current retrieval eligibility. Original submissions remain available for provenance.

Retrieval uses the active complaint's latest 12 observations, up to three topics and nine bounded candidates. A short answer can retain local references without redisplaying education. Only selected evidence supplies visible citations. The existing consent gate and minimized Groq interface remain in place. No raw transcript, archive or safety registry is sent to the provider.

## Original benchmark

The old issue offset limited presentation, while the assessment and frozen scorer still analyzed all earlier turns. The new active turns list excludes other complaints. The complete transcript still controls transport limits, restoration and safety review. The original scorer and expectations were unchanged.

|Case|Earlier contamination removed|Final active concern|
|---|---|---|
|109|Abdominal pain and two-day duration|Ear pain since morning|
|110|Cough and its duration|Headache after new issue|
|111|Rash|Stomach pain after new topic|
|112|Fever|Cough after separate issue|

All four switch assertions pass in both modes. Case 109 still lacks an ear source with installed search disabled.

|Checkpoint|Passed out of 129|
|---|---:|
|4.5A|55|
|4.5B installed|74|
|4.5C installed|119|
|4.5D disabled / installed|108 / 122|
|4.5E disabled / installed|111 / 126|

[Frozen results](evaluation.json) show 24/24 emergency cases in each mode and zero irrelevant citation failures. The installed failures remain 50 (wrist ambiguity expectation conflicts with the prior test), 126 (ear fixture abstains without ear evidence) and 127 (abdominal selection followed by an empty ear fixture). See [prior analysis](../phase45d/README.md). No forced references.

## Evaluation and reproduction

From the repository root in the project virtual environment run

    python -m unittest discover -s tests
    python docs/phase45e/evaluate.py

[290 tests passed](tests.log), including the original 275. [Metrics](metrics.json) cover 52 scripts, 115 turns, offline Flask application context with sockets blocked. Initial scores were 38/40 development and 11/12 holdout. The initial run exposed three ambiguous answers that advanced the questionnaire. After the general clarification rule, development scored 40/40 and holdout replay 12/12. The holdout was inspected and rerun, so the final score needs independent confirmation.

|Final software assertion|Passed|
|---|---:|
|Follow-up detail recognized|12/12|
|Complaint separation, target present and old duration absent|10/10|
|Earlier detail retained|7/7|
|Corrected field matches|8/8|
|Exact expected citation title set|5/5|
|Relevant question retained after ambiguity|3/3|
|Emergency with no question or references|7/7|

Zero exact duplicate question strings among 104 prompts within the same complaint. This measure does not count paraphrases. Three intentional clarifications revisited the pending field. Median response processing was 6.34 ms and p95 was 13.74 ms. Timing excludes HTTP, browser rendering, full transport copying and live services. Each scenario tests a narrow property. These numbers cannot establish clinical accuracy or general conversational reliability.

## Fresh browser checks

Run start-local.ps1 -GuestOnly and then node docs/phase45e/browser.cjs with PLAYWRIGHT_CORE pointing to the installed Playwright Core package. The runner blocks non-loopback browser requests, checks rendered links against the API and uses a pause for the guest rate limit. The first run reached HTTP 429. Resuming after the window and rerunning with a shared browser context completed all 12 conversations and 31 messages. [Synthetic transcripts](conversations.json) reflect the final captures.

* [Stomach](stomach.png) and [mobile ear](ear.png) each span five turns. After “no” to hearing change the app asks “Which ear is affected?” It retains right, two days and mild.
* [Respiratory](respiratory.png), [location correction](location.png), [duration correction](duration.png), [new complaint](switch.png) and [different person](family.png) exercise symptom updates and separation.
* [Late escalation](escalation.png) and [warning after switching](warning.png) show immediate independent responses. After “new issue: headache” the response includes “Earlier warning still applies.”
* [Refresh](refresh.png) and [navigation](navigation.png) verify restored messages and continuation, including a second tab. The browser visited care, emergency, guest preferences and the protected settings route. Authenticated settings and separate account ownership were exercised with simulated authentication in Flask tests. Guest access to member settings remains restricted.
* [Education](education.png) shows a two-day cough, a dengue question and return to the cough without dengue citations.

The live component was the local Flask guest application in Chromium. Provider failures and signed-in sessions used test doubles. No live Groq, hosted Supabase or email delivery was tested.

## Limitations and 4.5F recommendations

Routing uses English patterns. Implicit changes, corrections involving several symptoms, and two people in one sentence can still be ambiguous. Simultaneous symptoms can share a complaint with distinct observations. The router does not reliably ask whether every ambiguous symptom pair is connected. Missing identity can overlap with self in precautionary screening. Clinical reviewers should assess over-escalation, missed warning combinations, question ordering and resolution policy. For 4.5F evaluation, reserve unseen scripts with independent labels, include clinician-reviewed ambiguous cases and verify hosted session expiry and retry behavior in an approved test environment.
