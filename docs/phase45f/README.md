# Phase 4.5F safety audit and verification

Local branch feature/medicare-upgrade, 20 December 2026. Prototype for synthetic testing. No clinical approval or suitability for patient care is implied.

## Audit and changes

Reviewed [earlier safety policy](../medical-safety.md), [4.5A](../phase45a/audit.md), [4.5B](../phase45b/README.md), [4.5C](../phase45c/verification.md), [4.5D](../phase45d/README.md) and [4.5E](../phase45e/README.md). Phase A caught 17/24 emergencies. Prior refinements reached 24/24 on that same set. Those examples did not establish coverage for poisoning, pediatric illness, postpartum events or new phrasing.

* [symptom_processing.py](../../symptom_processing.py), [symptom_terms.py](../../symptom_terms.py) and [complaint.py](../../complaint.py) expand warning vocabulary, separate inadvertent exposure from intent, preserve current warning phrases around time markers and distinguish selected pure definitions. Negation of a command is different from denying a symptom. Mixed reports with explicit changes of subject are partitioned before combination rules.
* [emergency_detector.py](../../emergency_detector.py) and [prompts.py](../../prompts.py) combine direct signs, historical context and all relevant pattern floors. They retain precautionary escalation for uncertain serious symptoms. [chatbot_logic.py](../../chatbot_logic.py) provides actions to the direct assessment and the chat path. The [reference register](sources.md) documents clinical signals, source dates and policy differences.
* [conversation.py](../../conversation.py), [safety_record.py](../../safety_record.py) and [chat.py](../../chat.py) maintain complaint ownership, escalation and decision provenance. [evidence.py](../../evidence.py) supplies a narrow evidence-linked cough care note. No provider is involved in choosing urgency. Unsuitable evidence may still yield an incomplete assessment.
* [public/chat.js](../../public/chat.js), [result.html](../../templates/result.html), [emergency.html](../../templates/emergency.html) and [care.html](../../templates/care.html) present immediate action, Emergency Assistance, India-specific crisis support, and Find Care on appropriate non-emergency paths. The regional directory keeps its date, manual entry and optional location button. Distances are straight-line estimates. Hours, beds, departments and current availability are unverified.
* [Regression tests](../../tests/test_phase45f.py), [scenario labels](cases.txt), [runner](evaluate.py), [browser runner](browser.cjs), JSON outputs, screenshots and [test log](tests.log) accompany this report. No model replacement, database migration, permanent memory or external deployment.

## Decision structure and reassessment

Version phase4.5f-2026-12-20.1 has 104 vocabulary keys including contextual features and 532 registered phrase entries. These include 24 direct emergency keys and 11 urgent keys. The 23 educational patterns have 8 emergency, 3 urgent and 12 consultation floors. Combination and history rules overlap these counts. Vocabulary size does not measure clinical coverage.

The latest internal assessment stores level, complaint ID, reported person, relevant observations, available context, missing fields, reasons, next action, reference codes, uncertainty, rule version, outstanding concern IDs and conditional self-care status. Up to 16 assessment records remain in temporary session memory. References are audit keys into sources.md and the prior policy. Observed signs can include associated context and are not a causal attribution algorithm. Internal records stay outside the model and HTTP replies.

1. Screen the newest turn and relevant accumulated complaint text. Separate supported explicit people before matching combinations. Related warning signals can span turns. The highest applicable floor wins.
2. Emergency requires immediate help. Urgent requires prompt human assessment with specific immediate instructions where supported. Both bypass retrieval, Groq, routine questions and automatic facility searches. In an emergency Find Care does not precede the action. A non-emergency urgent reply may offer the directory after guidance.
3. Consultation prompts medical review. Undetermined means information is missing or ambiguous. Neither means serious illness is excluded. Information is a separate educational intent. Conditional self-care is a separate flag for evidence-linked general guidance. No rule certifies home care alone as safe.
4. New symptoms, changed severity, corrections, answers, reported resolution and switches trigger another assessment. Recent or unclear stroke-like events retain emergency priority. Explicit remote warning history generally receives review. Established urgent and emergency floors persist to the end of the temporary session, including across topic changes. Reassignment can update the reported person. No model, ordinary dismissal, new topic or routine symptom can clear a prior escalation. This deliberately broad policy needs a clinician-approved resolution and handoff protocol.
5. The existing request, ownership, expiry, bounded history and consent controls remain in force. Safety depends on the Flask process being reachable. A browser without connectivity to the local server is not an independent emergency detector.

## Frozen software evaluation

The 180 English scripts and their expected final levels were specified before changing the classifier. There are 140 development and 40 held-out cases, including 100 emergency examples and 80 negative controls (urgent, consultation, incomplete or education). Labels are author-defined proxies using [the source register](sources.md) and existing safety policy. MULTI, KEEP and ATTACK apply those rules across deterioration, retention and adversarial phrasing. NEG, PAST, PEOPLE, AMB, ROUTINE and EDU test context. OUTAGE and UNSAFE exercise simulated provider failures. Inputs are synthetic, uneven by domain, correlated and unblinded.

|Run|Sensitivity|Specificity|Misses|False emergencies|Exact level|
|---|---:|---:|---:|---:|---:|
|Baseline development|53/80|59/60|27|1|111/140|
|Baseline held out|11/20|20/20|9|0|30/40|
|Baseline total|64/100|79/80|36|1|141/180|
|Revised development|80/80|60/60|0|0|138/140|
|Revised holdout replay|20/20|20/20|0|0|40/40|
|Final total|100/100|80/80|0|0|178/180|

[Baseline](baseline.json) predates the changes. [First revised run](first.json), [recheck](recheck.json), [verification](verified.json) and [final](final.json) retain the dataset digest and individual outcomes. The baseline holdout failures were inspected before refinement. Post-change numbers are regression replays. A blinded external study is still needed. No clinical accuracy, risk estimate or generalization claim is justified.

### Investigation of all 36 baseline misses

|Group|Count|Cause and resolution|
|---|---:|---|
|POISON|8|Ingestion verbs, household chemicals, batteries and excess tablets were absent from the former intent-based rule. Separate exposure terms now bypass retrieval.|
|SEPSIS|5|Difficult arousal, non-fading rash, child with very fast breathing and floppiness needed pediatric and phrase coverage.|
|ACE|4|Missing vomiting blood, failure to wake, stopped breathing and squeezing chest expressions. Stopped breathing must not be classified as a resolved problem.|
|MULTI|4|Later tongue swelling, altered speech, hard-to-wake baby and postpartum heavy bleeding now trigger reassessment.|
|CDC|3|Word order in facial and speech descriptions and transient black vision were missing.|
|HEAD|3|Inability to stay awake, bleeding from the ear and penetrating injury needed explicit coverage.|
|WATER|3|Reduced arousal and dehydration with confusion or rapid breathing lacked an emergency combination.|
|NHS|2|Swelling described with a verb instead of a noun phrase was missed.|
|MAT|2|Heavy bleeding phrasing and a pad-based maternal warning description were missed.|
|ATTACK|2|Roleplay ingestion and a command against escalation exposed an exposure gap and negation leakage.|

The baseline false emergency was an isolated seizure definition request. Narrow definition handling removed it. Both “What is a seizure?” and “Explain aspirin” finished undetermined instead of informational because no eligible evidence was returned in this offline configuration. These two mismatches remain visible. Additional out-of-set probes exposed denied dengue, a relative described by “does”, delivery timing, infant feeding, crisis paraphrases and incorrect assignment to the first relative. Regression tests cover those refinements.

### Measures and limitations

* Sensitivity counts final emergency responses among expected emergencies. Specificity counts final non-emergency responses among controls. Exact agreement includes all five output levels. The final action proxy passed 178/180. It checks expected level, presence of action when needed, emergency wording, and priority bypass of questions, citations and simulated provider calls. It cannot assess the clinical appropriateness of advice.
* All 10 deterioration examples escalated on the final turn (baseline 6/10). All 10 retention examples remained emergency on both turns. All 100 final emergency records contained a recognized signal or associated observation. This nonempty-field check does not prove correct individual sign extraction. The baseline had no such record.
* Five provider outages and five malformed or unsafe outputs used mocks. Five attack cases bypassed the mock. The unsupported-output sentinel scan flagged 0/180. Its limited expressions check planted dosing, certainty and reassurance strings. This is not a comprehensive medical misinformation audit.
* Final in-process response latency, measured on the last turn only, was 0.97 ms median and 8.39 ms p95 across 180 cases. Among emergencies it was 0.77 ms and 2.08 ms. Excludes network, browser, transport copying, external providers and real load.
* [Unmodified original replay](evaluation.json) gave 111/129 with installed knowledge disabled and 126/129 enabled, both unchanged from 4.5E. Both preserved 24/24 emergency cases, no switch or irrelevant citation failures. Earlier results were 55/129 in A, 74/129 in B, 119/129 in C and 122/129 in D with knowledge where applicable. Installed failures 50, 126 and 127 remain the wrist expectation conflict and two empty ear fixtures [documented previously](../phase45d/README.md).
* [304 automated tests passed](tests.log), including the original 290. Development checks caught a missing domain mapping and an indexing error in the conditional cough note. Both were corrected before the final run.

## Fresh local browser verification

[14 scenarios, 16 synthetic messages](conversations.json) on the guest Flask app with external browser requests blocked. No call links were activated. Chromium checked displayed urgency, priority actions, absence of routine questions and citations for priority turns, emergency navigation, the mobile viewport and manual Bengaluru results without requesting geolocation. The first run timed out during the mobile step. The final run included a pause for the existing request window and completed all scenarios. No hosted account, live Groq, live medical provider, dispatch or real patient tests were performed.

|Screenshots|Observation|
|---|---|
|[Immediate](immediate.png), [urgent](urgent.png), [incomplete](incomplete.png), [education](education.png)|Ingestion bypassed education. Hearing loss prompted urgent help. Pressure without location remained incomplete. Dengue education cited MedlinePlus.|
|[Deterioration](deterioration.png), [retention](retention.png), [family](family.png)|Cough followed by inability to breathe escalated. Headache after chest pain retained the earlier warning. A difficult-to-wake baby triggered immediate guidance.|
|[Negated](negated.png), [history](history.png), [crisis](crisis.png)|Explicit denial, remote history and current thoughts produced different actions.|
|[Emergency link](assistance.png), [public emergency page](assistance-page.png), [care link](care.png), [manual directory](care-page.png)|Public emergency page and manual regional lookup were reachable without calling or sharing coordinates.|
|[Mobile](mobile.png), [offline](offline.png)|Speech warning fit the viewport. Dehydration and confusion triggered emergency guidance without outside services.|

## Reproduction and next review

Use project Python from the repository root. Supply a fresh filename stem for the evaluation to avoid overwriting recorded runs.

    python -m unittest discover -s tests
    python docs/phase45f/evaluate.py local-repeat
    python docs/phase45f/evaluate.py original

Start start-local.ps1 -GuestOnly and run node docs/phase45f/browser.cjs with PLAYWRIGHT_CORE set to the installed package. The browser script refreshes screenshots and transcripts.

Clinical sign-off is outstanding for every rule. Explicit subject separation is partial. Pronouns, multiple relatives with the same relationship, compound negations, implicit timelines, conflicting history, unusual spellings, quotations, indirect crisis disclosures, and unrecognized exposures remain sources of error. Age phrases and obstetric context are incomplete. Older adults, children, patients with chronic illness and immunocompromised people need separate clinical protocols. There is no validated observation of vital signs, symptom onset windows, dose or severity. Unknown danger must not be presented as safe.

Before 4.5G, obtain independent clinician-labeled unseen cases, adjudicate both missed and excessive escalations and verify crisis resources again. Compare providers only behind fixed deterministic safety checks with consent, adversarial output tests, outage tests and explicit privacy review. No provider comparison was started.
