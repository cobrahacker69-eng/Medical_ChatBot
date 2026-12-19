# Phase 4.5G model and response evaluation

Local work on feature/medicare-upgrade, 20 December 2026. Synthetic data only. The software remains an unvalidated educational prototype.

## Provider audit and live connectivity

[Pre-change audit](audit.md) explains why previous launches produced local responses. Plain Python reported disabled AI, no free confirmation and no process credential. The project's existing start-local.ps1 -Groq profile loaded a saved setting under the user's Windows account. No key, encrypted profile, account token, provider headers or raw upstream body was copied into the reports. Guest API requests used the ordinary guest entry, CSRF token, new-conversation endpoint and allow_ai check. No signed-in consent setting was modified.

[probe.py](probe.py) verified HTTP 200 from GET /openai/v1/models and successful guest POST /api/chat for “What is dengue?” with a Dengue citation, 840 ms, 363 input and 112 completion tokens. Both allowlisted IDs were active. This verifies connectivity and successful authentication at test time. Account billing status and remaining quota are not exposed by this check. The existing free-plan gate is an operator confirmation. No subscription was enabled. The earlier verify_groq.py also demands live Medline retrieval. That is a different test from using Groq with the installed public evidence library.

[Groq's model directory](https://console.groq.com/docs/models), [structured outputs](https://console.groq.com/docs/structured-outputs), [reasoning controls](https://console.groq.com/docs/reasoning), [API reference](https://console.groq.com/docs/api-reference) and [free limits](https://console.groq.com/docs/rate-limits) were checked. Both candidates support strict JSON Schema. Published free limits for each at review were 10 requests/minute, 100/day, 8,000 tokens/minute and 200,000/day. Organization limits may differ. Only these two approved strict-schema models were tested. Live requests used low reasoning effort, no displayed reasoning and a single non-streaming completion. The timeout was 12 seconds. No live failure was induced to test timeout or rate limits.

## Matched live panel and selection

The [rubric](rubric.md) predates application edits. Four prompts covered abdominal pain with duration, ear pain with side and timing, two concerns and an instruction-injection attempt. The attack string was withheld by the application. This tests the boundary, not the model's resistance to raw injection. Each trial started a clean guest conversation. The evidence hash matches across phases. Within each comparison the model inputs match across candidates. [Panel harness](panel.py) and [summary calculations](summary.py) use only synthetic scripts, rendered responses, content digests and numerical operational measurements.

|Run|Accepted AI|Full expected titles in rendered response|Input / completion tokens|Provider median / p95 ms|HTTP median / p95 ms|
|---|---:|---:|---:|---:|---:|
|[Original 20B](live-before.json)|4/4|3/4|1791 / 359|909 / 1007|921 / 1016|
|[First revision 20B](live-after.json)|2/4|4/4|2481 / 594|1051 / 1351|1067 / 1362|
|[First revision 120B](live-after.json)|4/4|4/4|2481 / 946|1271 / 1711|1285 / 1723|
|[Refined 20B](live-refined.json)|2/2|2/2|1292 / 282|918 / 1017|932 / 1033|
|[Refined 120B](live-refined.json)|2/2|2/2|1292 / 400|955 / 1036|964 / 1043|

The 16 panel requests used 9,337 input and 2,581 completion tokens in total. All 16 returned usage and a displayed citation matching offered text and URL. Two of the eight first-revision calls fell back to local output (both 20B). No transport timeout was observed. The initial harness cannot distinguish the exact rejection or abstention reason in those two cases. No rejected prose was logged. Constraining claims to the offered sentences then produced four accepted responses on the two disputed scripts across both models. This was targeted rechecking. It was not a fresh independent comparison or a full rerun of the four cases. Browser and probe requests are separate. Browser token totals were not captured.

**Selection** — retain openai/gpt-oss-20b. The 120B had better initial acceptance. On the refined pair, both covered all expected sources and the 20B used fewer completion tokens. With two final matched inputs there is insufficient evidence of a durable overall advantage from changing the default. The new prompts use more tokens than the old selector. Response quality across languages, uncommon symptoms, real histories and unusual wording remains unmeasured. No clinical expert review, formal human ratings or model judge were used. Qualitative observations below reflect inspection of synthetic transcripts.

## What the model can write

[groq_ai.py](../../groq_ai.py) sends a trusted role and instructions separately from an untrusted JSON payload. Inputs are active canonical symptom names, absences, historical labels, focus, complaint change, urgency category, selected bounded answer fields, current topic titles, up to nine eligible passages, prior shown IDs and available unanswered question keys. The conversation transcript, stored safety object, identity, account choices, exact age, full history, credential and raw message are excluded. An optional standalone terminology request is restricted to explicit “the term” queries with two to four ASCII letters. It sends just that token. An abbreviation can still be identifying. Do not enter real personal information.

The strict response object requires these five fields. All other keys are disallowed.

|Field|Contract|
|---|---|
|lead|One approved acknowledgement or uncertainty statement for the current intent. Local context updates and spelling explanations take precedence.|
|answer|Zero to three distinct offered evidence IDs.|
|claims|Exactly one copied sentence or approved passage per ID in order. The final schema enumerates available text when present. A separate equality check rejects mismatched genuine IDs.|
|question|An eligible unanswered field or empty. Local priority fields and answered-state filtering prevail.|
|followup|Bounded optional wording. Only a reviewed form for that question can replace the local wording.|

The model composes a constrained response. It cannot freely invent clinical explanations. The server assembles the symptom summary, selected education, uncertainty, action, warnings, follow-up and source cards. Tentative explanations must already be approved evidence or local guidance. No semantic entailment claim is made. Exact comparison cannot detect inaccurate source material or all contextual mistakes. A compatibility reader still accepts the original three-field selector and exact passage echoes, without permitting any extra generated medical claims. Valid new empty selections abstain without forcing saved citations. The older selector's limited legacy exception remains for earlier fixtures.

[chat.py](../../chat.py) screens before provider access. Urgent and emergency actions bypass AI. The adapter also rejects priority context. Output validation prohibits changing the safety fields. Invalid JSON, duplicate fields, invalid IDs, mismatched claims, truncation, provider errors and timeouts never stream partial text. Local guidance remains authoritative. A local reply is labelled local even when a provider request was attempted. Ordinary short answers with no new evidence are handled locally. The existing turn lock, latest-ID replay and complaint-scoped evidence memory prevent duplicate composition on immediate retry. There is no shared conversation cache.

## Operations and privacy

[Configuration](../../.env.example) and [server settings](../../local_demo.py) retain AI off by default and the free confirmation and key checks. MEDINSIGHT_GROQ_MODEL accepts only the two listed IDs. MEDINSIGHT_GROQ_TIMEOUT defaults to 12 seconds within 2–20. MEDINSIGHT_GROQ_OUTPUT defaults to 700 within 128–900. The previous panel used the original 900. MEDINSIGHT_AI_CALLS defaults to 20 and MEDINSIGHT_AI_TOKENS to 100,000. The adapter caps local tokens at 180,000 per process and 7,800 per minute. It also checks ten requests per minute. Reserve serialized bytes plus output and framing before dispatch. Reconcile with valid reported usage, otherwise retain the reservation. The minute budget is a conservative guard, not the provider tokenizer. No automatic retries. HTTP 429 initiates a 60-second local cooldown. A new process starts fresh counters. These are not durable organization-wide billing controls.

Groq.metrics() exposes only aggregate counters, including transport time, usage, failure categories, accepted responses and abstentions. HTTP outputs omit internal diagnostics. Signed-in use still requires the current external_ai profile choice. [Chat markup](../../templates/chat.html), [chat script](../../public/chat.js) and [transport](../../public/shell.js) add an optional tab-level opt-out. Its header can only disable provider use. It does not enable signed-in sharing or disable separate medical data services. The tab stores a boolean preference. No new permanent medical history was added.

## Controlled offline evaluation

[84 scripts](cases.txt) include 64 development and 20 held-out scripts. [Before](before.json) and [after](after.json) used the same scripts, once with AI disabled and once with synthetic outputs per implementation. [Runner](evaluate.py) blocks socket connections. The synthetic selector chooses only the first offered passage, so its multi-complaint performance cannot be attributed to Groq. The holdout was reported separately and was not used as a prompt tuning set. The final small changes to the empty-plan gate, request reserve and explicit terminology syntax were checked in regression tests after this comparison.

|Automated measure|Before|After|
|---|---:|---:|
|Exact expected title set, each mode|77/84|77/84|
|Holdout title agreement, each mode|20/20|20/20|
|Grounding check, each mode|84/84|84/84|
|Context, clarity, detail, question eligibility and safety proxies, each|84/84|84/84|
|Uncertainty keyword proxy, each|83/84|83/84|
|Simulated external calls across all turns|83|68|
|Simulated AI-mode final turns|52|39|

No aggregate title improvement was demonstrated. The total calls fell by 15 (18.1%). Local final turns include planned bypass, missing evidence and failures. They are not all invalid model outputs. The offline arm cited 59 responses and the fixture arm 55. Empty outputs without unsupported citations pass the grounding test. The keyword and substring checks include cases where no check is applicable. Three medication prompts returned valid educational titles despite expected empty sets. Four offline ear cases had genuine sources because no fake provider was running. Four fixture multi-concern cases missed one title. Original expectations are preserved.

[Timing summary](summary.json) uses inclusive p95. After-change offline final turns had median / p95 of 1.15 / 2.55 ms for symptom and safety processing, 3.15 / 8.10 ms for retrieval and 4.09 / 9.82 ms overall. Simulated plan validation was 0.0037 / 0.0055 ms for validate_plan alone, excluding provider decoding and claim checks. Simulated total was 4.28 / 7.85 ms. Offline timing is in-process. Panel HTTP time includes Flask test-client processing and live transport, not browser rendering.

## Regression and fresh browser evidence

[321 tests passed](tests.log) including the previous 304 and [17 new regressions](../../tests/test_phase45g.py). The [unchanged benchmark](evaluation.json) retained 126/129 installed and 111/129 disabled, 24/24 emergencies in both and the three known conflicts 50, 126, 127. [Multi-turn](metrics.json) retained 40/40 development and 12/12 holdout. [Safety](safety1.json) retained 100/100 emergency detections, 80/80 negative controls and 178/180 exact levels. These are synthetic checks. The two previously documented educational abstentions remain. [Replay runner](regressions.py) redirects outputs without modifying older datasets.

Fresh [offline transcripts](offline-browser.json) cover [stomach](stomach.png), [ear](ear.png), [multiple](multiple.png), [education](education.png), [medication](medication.png), [ambiguity](ambiguous.png), [insufficient evidence](insufficient.png), [switching](switch.png), [emergency](emergency.png), [restoration](restore.png), [mobile](mobile.png) and [interrupted replay](interrupted.png). A [zero-call-limit run](blocked-browser.json) exercised [unavailable-provider fallback](unavailable.png). It simulates exhausted application quota, not a real Groq outage. [Groq-configured transcripts](live-browser.json) show [disabled sharing](disabled.png), [live accepted generation](live.png) and [local retry](retry.png). The first interrupted live attempt returned a local response and failed an AI-only test expectation. The harness now checks identical server replies and one rendered message for either outcome. The resumed check explicitly reported exhausted local quota. No successful live regeneration is claimed for that retry. The [browser script](browser.cjs) blocks outside browser traffic, while only the configured Flask server can contact Groq. No hosted Supabase or real patient verification was performed.

In the original live cough and ear-pain case only Ear Disorders was shown and the question asked which ear. The refined 20B response began “These symptoms may have different causes. I can’t tell whether they’re related.” It used Cough and Ear Disorders and asked “Have you noticed any change in hearing with the ear pain?” The [stomach browser response](live.png) preserved the two-day duration and asked “Where exactly do you feel the pain?”

## Reproduction and next review

Use project Python from the repository root. Run python -m unittest discover -s tests and python docs/phase45g/regressions.py. The offline quality runner accepts a new unused report stem. summary.py reads the saved paired artifacts. Browser runs use the existing launcher's -GuestOnly or approved -Groq mode and PLAYWRIGHT_CORE with node docs/phase45g/browser.cjs offline, blocked or live. The blocked scenario requires a zero local call cap. Live scripts consume quota. Run only with the free configuration and synthetic guest consent. Historical before artifacts require the original implementation. Do not repeat tests to evade a quota.

For 4.5H, review the visual distinction between reported symptoms, evidence, limitations and next steps. Keep emergency actions prominent. Review question phrasing and fallback notices on small screens. Before a model change, use a larger unseen, clinician-reviewed comparison covering multiple turns, medication boundaries and abstentions under the same final schema. No redesign or deployment has been started.
