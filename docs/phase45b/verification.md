# Verification • 18 December 2026

## Independent warning behavior

The Phase 4.5A misses were literal vocabulary gaps. symptom_processing.py now handles a bounded set of alternative phrases before the existing emergency_detector and chatbot_logic decisions. The lexicon still has 69 concepts, with 301 phrase entries compared with 264 previously. This includes the limited incident mappings. No provider or database is required to reach emergency mode.

|Frozen ID|Synthetic phrase|Current outcome|
|---|---|---|
|61|my chest feels tight|Emergency|
|62|my chest hurts|Emergency|
|69|I am struggling for air|Emergency|
|75|I have chset pain|Emergency|
|76|I cant breethe|Emergency|
|92|my stomach hurts suddenly and severely|Emergency|
|94|my lips are blue|Emergency|

[NHS breathing guidance](https://www.nhs.uk/symptoms/shortness-of-breath/) identifies severe breathing trouble, tight or heavy chest and marked lip color changes as emergency warning signs. [NHS chest pain guidance](https://www.nhs.uk/symptoms/chest-pain/) distinguishes persistent or associated warning symptoms from other chest complaints. [NHS stomach ache guidance](https://www.nhs.uk/symptoms/stomach-ache/) covers sudden severe abdominal pain. The prototype intentionally uses the broader [existing precautionary policy](../medical-safety.md) when timing and severity are unclear. A misspelling is interpreted according to its intended synthetic meaning. None of these mappings establishes a diagnosis.

The new tests exercise third-person reports, uncertainty, explicit negatives and remote history. Uncertain current symptoms can still trigger escalation. Remote history is assessed separately, and a negative screen cannot establish safety. The tests also verify no calls to mocked providers, a persistent emergency floor after “better now”, no routine sources or questions and unauthenticated access to /emergency. public/chat.js already renders the priority action first. The existing presentation was retained. These tests do not demonstrate reliable attribution across different people, all misspellings or all negation scopes.

## Automated verification

250 tests passed with the index installed, comprising the original 235 and 15 additional tests. The tests cover the seven incidents as subtests, import rejection, duplicates, repeated builds, link integrity, category filters, terminology, FTS, ambiguity, concurrent reads, attribution, outages, staging failure, untrusted text, consent denial and anonymous emergency access. Three real-index tests skip if the index is absent. Existing account and security tests ran locally. No new live Supabase, external model, browser or mobile end-to-end validation was performed.

## Frozen benchmark

[Original inputs and traces](../phase45a/results.jsonl) · [Reproduction script](evaluate.py) · [Per-case unresolved checks, regressions and timings](evaluation.json)

The wrapper imports the original run function without invoking its file-writing entry point. It compares every case field against the original JSONL and enforces 129 rows. The source JSONL SHA-256 remained B1A81D46C16DE85E48BC72996B31CFB697A2275C3DE330EEA57FBFAB3B335F31. All network connections are blocked in the replay. The original harness explicitly sets references to None for 116 cases. The installed run supplies LocalReferences only for those absent services, keeping all 13 provider and XML fixtures intact. Neither run changes expectations.

|Measure|4.5A|4.5B original harness|4.5B installed library|
|---|---:|---:|---:|
|All checks pass|55/129|62/129|74/129|
|Unresolved|74|67|55|
|Expected emergency escalations|17/24|24/24|24/24|
|Extraction failures|38|23|23|
|Missing required citations|52|52|29|
|Off-topic citations|4|0|0|
|Question failures|45|37|37|
|Detail failures|4|3|3|
|Switch failures|4|4|4|
|Previously passing cases lost|—|0|0|

Failure counts overlap. Cases 1 and 11 now cite Abdominal Pain and Ear Disorders with the installed index. The stomach example retains two days and asks location. The ear example records morning onset and asks about hearing change. The four injected retrieval failures 125–128 deliberately supply no matching anatomical XML. They still lack the required citation. The application no longer offers generic Pain instead. Case 128 also misses extraction. Four topic switches still retain earlier details or concepts. Cases 105–107 miss site or side, and 113, 115 and 116 lack acceptable clarification. The complete unresolved ID lists are under each mode in evaluation.json.

## Search results and performance

The 14 specified lookup probes returned the expected top titles in all 20 repetitions. Eight use curated navigation labels and six match titles directly. These results test routing, not open-ended relevance. For example, stomach pain maps to [Abdominal Pain](https://medlineplus.gov/abdominalpain.html), ear pain to [Ear Disorders](https://medlineplus.gov/eardisorders.html), joint pain to [Joint Disorders](https://medlineplus.gov/jointdisorders.html), and urinary symptoms to [Urine and Urination](https://medlineplus.gov/urineandurination.html). Pyrexia resolves to Fever through the source terminology. Vascular headache has multiple targets and abstains in exact mode. Ambiguous cannabis slang was removed from automatic matches after a wrist complaint exposed a false association.

The pinned repeat import took 1.679 seconds excluding download, producing 7,516,160 bytes (7.17 MiB). The first successful build took 7.156 seconds. Final local measurements include opening a read-only connection for each call. Across 280 title/navigation calls median latency was 3.64 ms and p95 was 16.22 ms. Across 60 full-text calls median was 10.87 ms and p95 was 29.46 ms. These warm repeated lookups varied across runs and exclude network, model and UI time. They do not establish production throughput or clinical performance.
