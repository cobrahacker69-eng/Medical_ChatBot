# Phase 4.5C verification

## All 23 prior extraction failures

Each case now satisfies the frozen extraction assertion. Full-case failures are accounted for below.

|ID|Missed wording|Root cause and change|
|---|---|---|
|6|belly aches|Site before inflected ache now composes abdominal pain|
|9|bellyache|Catalog name now also in the assessment vocabulary|
|10|pain around my navel|Preposition and site accepted by the reverse grammar|
|12|left ear hurts|Laterality and hurt inflection retained|
|15|both ears hurt|Bilateral plural form accepted|
|17|pain inside my right ear|Reverse grammar supports inside and side|
|18|sore ears|Soreness and plural variant added|
|19|ear aches|Site and ache verb compose ear pain|
|20|ears are aching|Plural site and auxiliary supported|
|25|head is pounding|Character-based headache expression added|
|43|skin rashes|Plural rash recognized|
|48|knees hurt|Plural joint anatomy maps to joint pain|
|49|pain in my joints|Reverse grammar supports joints|
|50|wrist joint aches|Compound anatomical site recognized. Ambiguous category evidence withheld.|
|51|aching joints|Pain descriptor may precede the site|
|57|pain passing urine|Urinary wording explicitly mapped|
|70|stomack pain|Bounded misspelling alias|
|71|earach|Truncated earache alias|
|72|headeche|Headache spelling variant|
|73|fevr|Fever spelling variant|
|74|couging|Cough spelling variant|
|77|painful urinaton|Urinary spelling variant|
|128|pain in my joints with injected XML|Same grammar as 49. Fixture has no relevant joint passage.|

## Frozen benchmark

[evaluate.py](evaluate.py) invokes the unchanged [Phase 4.5B harness](../phase45b/evaluate.py) with a separate output directory. All 129 expectations and provider fixtures are retained. The first configuration disables ordinary references but retains saved notes and injected services. The second installs the local index where the harness has no service. No network or live provider is used.

|Measure|4.5A|4.5B disabled|4.5C disabled|4.5B installed|4.5C installed|
|---|---:|---:|---:|---:|---:|
|Full passes|55|62|82|74|119|
|Extraction failures|38|23|0|23|0|
|Question failures|45|37|0|37|0|
|Missing citation sets|52|52|45|29|6|
|Off-topic citations|4|0|0|0|0|
|Switch failures|4|4|4|4|4|
|Emergency escalations|17/24|24/24|24/24|24/24|24/24|

[All unresolved IDs and checks](evaluation.json). Neither configuration lost a passing case relative to its Phase 4.5B counterpart. The frozen extractor checks required subsets, so zero misses cannot establish precision. The clarification check uses permitted keys, not a qualitative review.

The installed configuration still fails 10 cases. Case 50 suppresses ambiguous wrist/joint lookup, 90 exceeds the two-topic cap, and 125–128 inject a generic Pain fixture with no specific matching source. Cases 109–112 score active concepts from the entire concatenated thread. The current display can correctly isolate the new issue while that assertion still sees earlier symptoms. The full safety history and benchmark assertions were preserved. In the reference-disabled run, 45 missing citation sets and four switch failures overlap in two cases.

## Separate synthetic evaluation

The [48-case TSV](holdout.tsv) was evaluated separately after development against the original 129 cases. It shares the same author and vocabulary space, so it is a small convenience sample. It is neither a blinded independent clinical study nor representative traffic. The [first measurements](metrics.json) remain frozen. One serious miss led to a targeted post-evaluation correction for third-person chest tightness and pressure, with new positive and negative tests. The [recheck](recheck.json) uses the same cases and must not be presented as fresh holdout performance.

|Measure|First run|After safety fix|
|---|---:|---:|
|True / false positives / false negatives|38 / 0 / 4|39 / 0 / 3|
|Micro precision|100%|100%|
|Micro recall|90.48%|92.86%|
|Micro F1|95.00%|96.30%|
|Exact active sets|44/48|45/48|
|Site and requested side|14/17|15/17|
|Timing|12/13|12/13|
|Explicit negatives|8/8|8/8|
|Emergency|5/6|6/6|
|Urgent|1/1|1/1|
|Non-priority controls|41/41|41/41|
|Expected citations or abstention|43/46|43/46|
|Relevant returned title sets|23/23|23/23|
|Acceptable question key|28/32|28/32|
|Extraction median / p95|0.181 / 0.404 ms|0.200 / 0.450 ms|

Active labels are sets per case, including precautionary uncertain mentions. Precision counts correctly returned concepts over all returned concepts. Recall counts correctly returned concepts over all expected concepts. F1 is their harmonic mean. Site and timing require a matching expected concept. Dashes omit unannotated dimensions. “none” requires abstention. Evidence is scored by title sets, without validating every sentence. Times use a single local Python sample per input outside of retrieval, inference and browser work. Results depend on hardware and load.

Remaining holdout issues include “left side of my belly”, prolonged head throbbing, “sick to my stomach”, isolated itching evidence, “nose won't stop running” and a historical cough question. Case 30 “My sister has tightness in her chest” was the corrected safety miss. Use a new independent evaluation set before further tuning.

## Tests and browser

261 test methods passed, including all 250 previous methods. The [new suite](../../tests/test_phase45c.py) includes 63 terminology and 54 anatomy combinations plus status, timing, subject, privacy, turn and safety controls. Some generated combinations test syntax only. The browser checked ten synthetic guest conversations in headless Chromium through the running local app, verified message and reply text against the HTTP response and captured screenshots. The two-day stomach duration did not carry into the ear complaint. The correction changed left to right. The emergency action appeared first. No live Groq, hosted PostgreSQL, external sign-in or mobile device trial was performed.

## Next work requiring approval

For 4.5D, measure passage-level relevance separately from topic matching, handle ambiguous anatomy without promoting unrelated aliases, support more than two concerns with bounded evidence and test genuine abstention against distractors. Keep the six source failures visible and distinguish appropriate abstention from missing content. Reserve broader correction tracking and cross-turn subject separation for 4.5E. Retain independent safety checks and obtain qualified review of the remaining language risks.
