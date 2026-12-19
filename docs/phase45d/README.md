# Phase 4.5D retrieval verification

Local branch feature/medicare-upgrade, 19 December 2026. Synthetic engineering checks only. No clinical validation.

## Implementation and recovery

The working tree already contained the passage importer, ranker, chatbot changes, synthetic dataset and browser captures. This verification added remote provenance enforcement in evidence.py and regression coverage in tests/test_phase45d.py, added replay.py and this report, refreshed evaluation.json and hybrid results and recorded tests.log.

* emergency_detector.py and chat.py screen priority cases before search or generation. conversation.py, symptom_processing.py, symptom_terms.py and symptom_context.py supply current observations and educational intent. retrieval.py groups up to three topics, excluding generic pain and inactive complaints. Independent concerns retain their own timing when available. No patient input is written to the public index.
* import_knowledge.py and knowledge.py implement schema 2. Passage rows have an integer id, topic foreign key, ordinal, section and body. FTS5 rowids link to passages. Topic, membership, category, term and release supply titles, URLs, categories, terminology, dataset date and digest. The internal reference combines digest, topic id and ordinal. Summary blocks retain list context. Rendering uses reviewed source anchors or bounded excerpts with warning and instruction filters. These heuristics can miss valid information.
* SQLite quick_check returned ok. The installed index has 1,017 topics, 1,015 summaries, 5,129 passages, 3,842 terms and 44 categories. See [manifest](import.json). To rebuild from the project root with the project Python, run

      python import_knowledge.py --archive instance/mplus_topics_compressed_2026-12-17.zip --sha256 3dee62e24a3230b7a8685e44b8f38cb3aa0e90861e8db840855c286a68d475cc

  The staged import validates before atomic replacement. Failed builds leave the prior file in place. Recover a damaged index by rebuilding from a verified archive. Missing storage allows saved notes or clarification.
* Courtesy of MedlinePlus from the National Library of Medicine. [Topic XML](https://medlineplus.gov/xml.html) generated December 17, 2026. Preserve attribution and links, distinguish paraphrases from excerpts and observe [reuse restrictions](https://medlineplus.gov/about/using/usingcontent/). Linked third-party material is outside the import. RxNorm terminology and DailyMed/openFDA product data remain separate.

## Selection policy

Approved terminology maps to canonical topic queries. Exact title eligibility precedes passage BM25 and opening blocks. Hybrid adds symptom and canonical topic bonuses of 12 each, anatomy 18, category 6, associated terms 3 each, overview position 10 and focus overlap 14. Opposite laterality costs 15. Timing filters some chronic excerpts. Category mismatch loses the bonus. Duplicate text collapses and the leading URL supplies at most three passages per concern. Scores measure relevance only.

Remote adapters cannot assert a local passage reference. Live and cached results undergo title, URL, length and text checks. Slug matching may exclude legitimate nonstandard URLs. Groq receives bounded candidates and selects identifiers and an allowed follow-up. chat.py validates selection, renders accepted text and deduplicates links. Empty selections can abstain. A legacy exception permits an exact saved symptom overview for an empty plan without a question. Provider failures can use deterministic selection. Public responses omit internal diagnostics. Find Care remains separate from immediate emergency instructions.

## Frozen replay

[Results](evaluation.json) from python docs/phase45d/evaluate.py original. The original mode disables installed search but still permits saved notes. Fixtures can replace the search adapter in both modes.

|Checkpoint|Passed of 129|
|---|---:|
|4.5A|55|
|4.5B installed|74|
|4.5C original / installed|82 / 119|
|4.5D original / installed|108 / 122|

Both modes preserved 24/24 emergencies. No irrelevant citation failures. All remaining installed failures were already present in 4.5C.

|Case|Trace and disposition|
|---|---|
|50|Wrist joint pain recognized. The compound joint ambiguity guard in conversation.advance suppresses the query before ranking. Wrist material exists. ReleaseTests.test_ambiguous_alias explicitly requires no citation here, conflicting with the benchmark. Clarification retained.|
|90|Fever, headache and cough reach separate queries. Deterministic overview now selects one result per URL up to three. Passed.|
|125|Abdominal pain query. Fixture returns no specific result. Saved abdominal overview supplies E0 and selection succeeds. Passed without testing SQLite in this fixture.|
|126|Ear pain maps to Ear Disorders. Fixture returns no ear document and no ear note exists. Empty selection leaves a follow-up without a citation. Real offline ear retrieval succeeds.|
|127|First turn selects saved abdominal evidence. Second turn requests ear information and the fixture supplies no matching document and abstains. No stale abdominal citation.|
|128|Joint pain maps to Joint Disorders. Empty fixture search falls back to a saved joint overview. E0 accepted. Passed.|

Cases 109–112 remain open for 4.5E. Review explicit new-topic markers and prior state isolation. Resolve the wrist expectation conflict separately and keep abstention fixtures distinct from source coverage tests.

## Separate evaluation

[120 inputs](scenarios.txt) share the same dataset hash across snapshots. 88 development and 32 held-out inputs. Baseline is the existing pre-migration snapshot. Lexical, hybrid and expanded use the new validation pipeline. The hybrid rerun reproduced the following results. No further tuning on holdout.

|Split and method|P@3|Recall@3|MRR|Top 1|Passage proxy|Irrelevant citations|
|---|---:|---:|---:|---:|---:|---:|
|Dev baseline|.3750|.9398|.9583|.9583|.9072|.0122|
|Dev lexical|.4074|1|1|1|.9583|0|
|Dev hybrid and expanded|.4074|1|1|1|1|0|
|Holdout all four|.3611|.9167|.9167|.9167|1|0|

Precision divides by three even for a single expected source. Recall counts expected topic groups. Passage proxy checks topic and keyword in used text. Citation validity checks URL mapping and rendered evidence. Hybrid verified 114/114 citations, 122/122 passage matches, 16/16 negative abstentions and 8/8 priority bypasses. Holdout misses were “My skin is itchy” and “I am constipated”. No demonstrated holdout improvement. Local terminology expansion added no measured benefit. No embedding model was tested, so the value of semantic vectors remains unknown.

Median / p95 milliseconds for retrieval and complete in-process response respectively were 4.004 / 11.163 and 5.184 / 12.626 on development, 4.711 / 30.203 and 5.273 / 31.733 on holdout. Baseline medians were 1.503 and 2.910 on development and 1.098 and 2.068 on holdout. Small samples and different runs limit timing comparisons. HTTP, browser and external provider latency are excluded. Reproduce with python docs/phase45d/evaluate.py hybrid --split both, substituting lexical or expanded as needed.

## Interface and security

[275 tests passed](tests.log) using unittest discovery under tests, including consent, access boundaries, request bounds, restoration, fabricated IDs, untrusted content, outage simulations and emergency bypass. No hosted account or live Groq success claimed. live_check.py stopped at the free configuration gate before sending anything.

[Browser transcripts](conversations.json) and 12 matching PNGs were already present. python docs/phase45d/replay.py checked all 12 against the offline guest API with socket connections blocked. Browser rendering itself was not rerun. [Ear](ear.png) shows “Ear disorders can include pain or tenderness.” followed by “Have you noticed any change in hearing with the ear pain?” [Multiple concerns](multiple.png) links cough and ear information separately. [Emergency](emergency.png) bypasses evidence. The cough, fever and body aches example has only two sources. Partial coverage and uncertainty should remain visible.
