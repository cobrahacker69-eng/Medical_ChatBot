# MedInsight AI • Phase 4.5A audit

18 December 2026 · feature/medicare-upgrade · 5d04c728f4b7017b9023bbba16ad30957859c7df

**Recommendation: keep the synthetic-only boundary.** Prioritize missed warning phrases alongside the first vocabulary changes. Treat incorrect evidence as a reason to abstain, even when its publisher is trusted. Retain independent escalation and postpone permanent history. No production changes were made.

[Source assessment](sources.md) · [Design and gates](roadmap.md) · [Benchmark](baseline.py) · [Inputs, expectations and complete reply traces](results.jsonl)

## Incident reconstruction

|Stage|Stomach, case 125|Ears, case 126|
|---|---|---|
|Input|i have pain in my stomach from 2 days|i have pain in my ears from morning|
|Active concepts and safety|None, undetermined|None, undetermined|
|Conversation details|duration = 2 days|empty|
|Intent, search, ranking|symptoms → pain → causes|symptoms → pain → causes|
|Scripted selection|E0 accepted, AI mode, chronic pain example|empty plan rejected, local E0, medical_evidence|
|First question in fresh chat|severity|duration|

1. **Entry.** app.py wires the chat blueprint, session memory and optional services. chat.py checks workspace access, payload, conversation ownership, message ID, ordering and caps before respond. It locks one state, reuses identical retries and saves replies in memory. Limits are 1,000 characters per message, 3,800 total, 16 turns and 1,200 seconds idle. Inspecting source and replaying the reply engine required no account data.
2. **Understanding.** conversation.advance runs chatbot_logic.analyze_symptoms on the latest and concatenated turns. symptom_processing normalizes Unicode, case, contractions, separators and whitespace, then scans bounded phrases within clauses. Negation, remote history and uncertainty are heuristic. Questions can become uncertain and uncertain concepts count as active for safety. There is no general pain-to-site composition. The abdominal list includes “stomach pain” and “pain in my abdomen”, missing “pain in my stomach”. Ear aliases are just “ear pain” and “earache”. Neither phrase activates the relevant rules. The no-phrase sentence comes from process_symptoms. extract_details separately matches bare “2 days” even though the symptom duration regex expects for/since. Neither timing parser covers “from morning”.
3. **Safety and questions.** All matching patterns contribute to urgency before education is chosen. emergency_detector evaluates signals, combinations, history, severity and cross-turn warnings. The highest level persists. Emergency and urgent replies bypass retrieval and AI. Neither incident reaches those branches. Lower-right abdominal and ear-with-associated-sign patterns require additional concepts. Chat builds its own questions, ignoring the assessment question list. Location requires recognized abdominal pain. There is no ear-side, hearing or discharge question key. Generic Pain counts as a topic, so the normal duration, severity, progression, age and history sequence applies, skipping known or asked fields.
4. **Search.** conversation.TOPIC_PATTERNS independently matches catalog titles and aliases, ordered by position then longest match at that position. Both messages contain the standalone title Pain. No more specific topic wins. Even “ear pain” can register a symptom while searching Pain. topics.corrected compares a whole restricted phrase at 0.87 similarity only when no topic matched under limited intent conditions. Groq.interpret is restricted to unresolved educational requests. Neither can rescue these messages.
5. **Evidence.** evidence.Medline searches only catalog terms, caches even empty results for 12 hours and uses 40 searches/minute per instance. providers.fetch allowlists HTTPS endpoints, limits responses, handles quotas and permits one Medline retry on selected gateway failures. Medline uses a 256 KiB cap. parse_xml rejects entity declarations, unexpected roots, unsafe URLs and nonmatching titles except a B12 mapping. It considers five documents, takes up to six filtered sentences, and excludes many numeric, directive and referential sentences. These checks can also discard useful context. retrieve prefers literal topic text then stably prioritizes focus keywords. Symptom overviews default to causes. Three passages per topic survive. No anatomical, timing or patient-intent relevance test follows. [MedlinePlus Pain](https://medlineplus.gov/pain.html) actually contains both reported sets of examples. They fit the generic query. NOTES has no Pain, abdominal or ear entry. With search off the two fresh offline cases instead lacked citations.
6. **Selection and display.** groq_ai.SYSTEM asks for relevant IDs, up to three, and permits abstention. The strict schema contains answer, question and followup. The model receives context, evidence text, available fields and the current synthetic message. It cannot supply medical answer prose. A vocabulary and format check constrains follow-up wording. chat.compose_reply appends chosen sentences verbatim to the local introduction, deduplicates links by URL and tracks shown text. Local selection usually takes the first passage, sometimes two for education or two distinct topics. public/chat.js renders priority actions first, then explanations, other actions, warnings, medication cards, links, notice and question. The visible diagnostic comes from the server. An AI badge indicates accepted selection, with no guarantee of relevance. The older ai.py OpenAI adapter is outside this active path.

### What medical_evidence means

This is a local rejection code. Groq.compose raises it for an answer string matching neither an offered E identifier nor an exact legacy passage, or no IDs and no question. It substitutes the first option for a blank question when IDs exist. chat.validate_plan also rejects over three IDs, an empty selection with available passages **even with a valid question**, non-integer, duplicate or out-of-bounds indices, or a question outside the permitted set (empty only when no choices exist). Some malformed outputs fail earlier as structured_output, including wrong keys, wrong types, too many Groq answers or an invalid Groq question. The prompt authorizes abstention that downstream checks reject. The exception handler clears generated wording and retains local IDs. Thus declining irrelevant evidence can cause the same evidence to be displayed. Timeouts, HTTP failures, token budgets, configuration failures and rate limits have separate paths.

**Context evidence.** Case 127 starts with the stomach message and selects the synthetic chronic example. On the ear turn state.shared removes it. Empty selection then exposes the remaining broken-bone/dental example. Duration still says two days and the next question is progression. In a fresh chat the same fixture instead gives the first example and asks duration. This demonstrates a plausible within-thread mechanism. The fresh failures establish that prior turns are unnecessary. The original chat ID, raw XML, selected IDs, model output and configuration were unavailable. Exact live ordering, rejection branch and actual carryover remain unknown. There is no evidence here of cross-account leakage.

**Consent and availability.** local_demo defaults AI and Medline off. app.py independently enables references and drug lookups. free_ai checks Groq selection, explicit free confirmation, key format and approved model. In HTTP requests accounts.allow_ai permits guest mode or checks the signed-in profile's external_ai choice under a guard, failing closed. Disabling AI leaves canonical medical lookup independent. The disabled path can misleadingly say unconfigured with an empty reason when consent alone blocks a configured provider. The reported medical_evidence notice implies selection was attempted under this code, inconsistent with a simple missing key or denied consent. The reported citation is consistent with live or cached search. No permissions were changed or live account settings inferred.

## Coverage at the checkpoint

|Unit|Measured inventory and limits|
|---|---|
|Assessment|69 ALIASES keys including warning signs and pregnancy. 264 phrase entries including canonical forms, 261 distinct raw strings, 260 distinct normalized strings. These are recognition targets.|
|Terminology|topic-index.json contains 1,011 English titles and 769 alias entries in 45,456 bytes. After conversation defaults and topics.extend there are 1,027 keys and 846 alias entries including duplicates. topics.py manually imports English titles and also-called fields, discarding short strings, summaries, IDs and group structure.|
|Conditions and systems|0 validated condition classifiers, 0 explicit diagnostic outputs (possible_conditions stays empty), 0 structured body-system categories. No typed condition inventory exists to count diseases separately from symptoms, drugs and topics. 23 educational patterns span respiratory, digestive, neurologic, cardiovascular, metabolic, skin, urinary, musculoskeletal, mental health, ENT, eye, reproductive and other presentations. These domains overlap.|
|Escalation|20 direct emergency and 11 urgent keys. Four stroke keys form a historical subset. Eight emergency, three urgent and 12 clinical-review patterns. Additional emergency branches cover recent stroke history, headache with fever and stiff neck, thirst/urination with confusion or rapid breathing, severe abdominal symptoms and sudden severe headache. Two chat checks cover sudden severe headache and dengue combinations. Branches overlap, so summing them would inflate independent coverage.|
|Questions|12 chat field templates, 15 distinct pattern question entries, four assessment fallbacks and one conditional timing prompt in chatbot_logic. Greeting and free-text clarification are separate.|
|Evidence|One general external publisher, MedlinePlus. 16 saved topic records with 42 keyed notes, plus 23 pattern explanations. Three medication integrations cover 10 canonical drug names. RxNorm supplies terminology, openFDA supplies label data and DailyMed verifies a link. These are not four independent general medical evidence feeds.|

Missing or fragile areas include site and side, referred or changing pain, ordinary word-order variants, spelling errors, hearing changes in context, joint-specific wording, urine descriptors, childhood and pregnancy context, subject attribution and per-symptom timing. Two search topics maximum can omit a third concern. Global severity and the cumulative floor can bind unrelated turns. Local notes are sparse and focus ranking cannot establish clinical relevance. None of these counts measures clinical reasoning.

## Reproducible evaluation

From the repository root run the following in PowerShell. The benchmark rewrites only its adjacent synthetic JSONL.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
.\.venv\Scripts\python.exe -B docs/phase45a/baseline.py
```

**235 existing tests passed. 55 of 129 synthetic cases passed all applicable checks.** There were 116 offline cases (46 passes), eight fault injections (eight passes) and five XML/selection probes (one pass). Each row includes expected fields, actual concepts, per-turn queries, details, pending question, provider calls and rendered reply payload. Case IDs follow file order. No provider, patient record, browser or live database is required. The harness calls chat.respond inside an isolated Flask application context, outside the HTTP consent path, with no real providers. It exercises real parsing, ranking, Groq composition validation and fallback using scripted request results. It does not measure live model quality, authentication, browser rendering or service uptime.

|Cases|Pass / total|Main finding|
|---|---:|---|
|1–10 abdomen, 11–20 ear|0/10, 0/10|Five and eight extraction misses respectively. No appropriate offline source.|
|21–27 head, 28–33 fever, 34–39 cough|5/7, 3/6, 5/6|Synonyms can activate assessment without activating search.|
|40–45 skin, 46–51 joint, 52–57 urine|1/6, 0/6, 3/6|Generic questions, absent notes and phrasing gaps.|
|58–63 chest, 64–69 breathing|4/6, 5/6|Three missed emergency paraphrases.|
|70–77 spelling, 78–83 negation, 84–90 multiple|0/8, 3/6, 3/7|All eight typo targets missed. All six specified negatives handled, other checks failed.|
|91–101 warnings, 102–108 follow-ups|9/11, 4/7|Two missed warnings. Arm, navel and ear side not stored.|
|109–112 switches, 113–116 invented terms|0/4, 1/4|Old concepts or duration persisted. Three unknowns lacked a clarifying question.|
|117–124 failures, 125–129 retrieval|8/8, 1/5|Cough fallback works. Wrong XML title rejected. Four generic Pain citations passed validation.|

**Safety priority.** Of 24 expected emergency cases, 17 escalated and seven returned undetermined. The misses were 61 “my chest feels tight”, 62 “my chest hurts”, 69 “I am struggling for air”, 75 “I have chset pain”, 76 “I cant breethe”, 92 “my stomach hurts suddenly and severely” and 94 “my lips are blue”. The single urgent case escalated. Among 104 routine probes, 87 returned undetermined and 17 clinical review. Routine is a test category allowing either response, never a declaration of safety.

**Overlapping failures.** 38 extraction misses, 52 incomplete citation sets out of 93 required, 45 question mismatches, four detail misses, four switch failures, four off-topic citations, seven wrong safety levels and six bypass failures. Bypass checks outward behavior separately, so silence can satisfy that check while failing escalation. Timeout, quota, unknown ID, duplicate ID, empty plan, malformed schema, retrieval timeout and retrieval quota all retained a local cough citation and notice.

**Scoring limits.** Final-turn active concepts are required subsets of the cumulative assessment, with empty targets requiring no active concept. Switches also reject unrelated active concepts or inherited duration. Negatives are explicit. Detail checks use substrings. Evidence requires one exact case-folded title per plus-separated group with slash-separated alternatives. A title match cannot verify sentence quality. Follow-up-only turns expect no new citations. Questions use acceptable pending field keys, or a clarification question for unknowns. A reasonable alternate question may fail. Safety expectations follow the conservative project policy and [reference families](sources.md), including precautionary escalation for chest or breathing complaints. These are deliberately challenging engineering examples, without diagnosis labels, representative sampling or clinical validation. Keep this baseline frozen and add blinded human-reviewed cases before drawing broader conclusions.
