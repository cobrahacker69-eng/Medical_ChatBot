# Phase 4.5C • local symptom recognition

18 December 2026 · feature/medicare-upgrade · synthetic engineering evaluation only

## Architecture

[symptom_terms.py](../../symptom_terms.py) separates approved English terminology, local paraphrases, known typing errors, anatomical composition, ambiguity flags and navigation targets. [symptom_processing.py](../../symptom_processing.py) retains the Phase 4.5B warning vocabulary. It normalizes case, Unicode, contractions and punctuation, limits input to 4,000 characters, indexes bounded phrase patterns by first token and applies the site grammar in either order. No NLP package, network lookup or model is required. New spelling corrections use an explicit list. The pre-existing educational topic matcher remains restricted to a single close candidate for short inputs. Generic Pain is suppressed.

The active inventory comprises **91 recognition concepts, 387 phrase entries, 383 distinct normalized strings, 43 site strings and 17 overlapping clinical domains represented by one primary label per concept**. Phase 4.5B had 69 concepts and 301 entries. Counts include safety signals, pregnancy and related observations. Three concepts (neck pain, limb pain and swelling) use grammar without standalone aliases. Generated combinations are excluded from entry counts. See SYSTEMS for the complete mapping, including cardiovascular, respiratory, digestive, neurologic, ENT, eye, skin, musculoskeletal, oral, urinary, reproductive, pregnancy, metabolic, mental health, allergy/airway, feeding and systemic presentations. Pediatric language uses person markers and poor feeding. Fever, chills and other systemic symptoms do not imply infection.

The vocabulary uses selected English [MedlinePlus XML](https://medlineplus.gov/xml.html) terms such as Pyrexia, Dysuria, Dyspnea and Stomach Ache from the December 17 release, plus local variants such as dyspnoea. Courtesy of MedlinePlus from the National Library of Medicine. [Reuse rules](https://medlineplus.gov/about/using/usingcontent/) and [installed source manifest](../phase45b/import.json) apply. The other language patterns are application rules. Medical topics, procedures and drug names are not bulk-converted into symptoms. Medication lookup stays in its existing path. The topic catalog has no complete procedure/disease taxonomy, so general mentions must not be interpreted as diagnoses. Reported diagnosis, question, denial and simple mention are stored separately for matched topics. Some legacy warning labels refer to diagnoses, such as stroke.

## Structured observations

[symptom_context.py](../../symptom_context.py) builds local records consumed by the existing assessment and conversation pipeline.

|Fields|Meaning|
|---|---|
|symptom, system|Stable existing canonical string and primary domain|
|phrase, original, span, context|Normalized phrase, original wording, zero-based half-open character interval and normalized clause|
|location, side|Stated site, including upper/lower qualifiers, and left/right/both when recognized|
|onset, duration, frequency|Separate reported expressions. No guessed clock time or date conversion.|
|severity, character, progression|Reported descriptors or score, sensation and change|
|aggravating, relieving|Bounded explicit activity and relief phrases|
|status, remote_history, resolved|Present, uncertain, negated or historical, with additional timing and resolution flags|
|person, associated|Subject marker and adjacent coordinated concepts when wording supports association|

Unknown descriptive values are null. Empty association lists mean no explicit link was detected. Boolean flags indicate detected language only. No temperature, age or other measurement is synthesized. Span alignment uses original tokens and normalized positions. The original safety mentions remain available if alignment fails. Overlapping concepts, unusual Unicode, long coordinated clauses, negation scope, pronouns and competing subjects can remain ambiguous. English only, with limited informal expressions including “from two days” and “since yesterday night”. No multilingual claim.

[conversation.py](../../conversation.py) classifies turns as new, additional, correction, answer, education or continuation. It scopes the displayed summary and pending details for a new complaint or full correction. The complete temporary thread still feeds independent safety screening. Short answers can update the latest observation. This is a heuristic, not full issue tracking. Multiple symptoms with a shared modifier can require clarification. No permanent storage, new logging or patient database writes were introduced. Structured records stay in memory. Only canonical titles reach the reference lookup, while the existing optional Groq path can still send a consent-gated synthetic question. No Groq model or consent configuration changed.

[chat.py](../../chat.py) retains a useful clarification when education lookup fails. [evidence.py](../../evidence.py) supports a source-anchored, labeled paraphrase for [Urine and Urination](https://medlineplus.gov/urineandurination.html). Upper-level categories may still be withheld when evidence is inadequate. Full ranking and conversational state redesign remain outside scope.

## Safety review

The latest message and complete thread are screened before routine questions, model calls or SQLite lookup. The highest urgency persists. The existing precautionary policy is broader than publisher descriptions, particularly for ambiguous current chest and breathing complaints. See [prior policy](../medical-safety.md), [NHS chest pain](https://www.nhs.uk/symptoms/chest-pain/), [breathing difficulty](https://www.nhs.uk/symptoms/shortness-of-breath/), [abdominal symptoms](https://www.nhs.uk/symptoms/stomach-ache/), [ear symptoms](https://www.nhs.uk/symptoms/earache/), [eye pain](https://www.nhs.uk/symptoms/eye-pain/) and [fetal movement](https://www.nhs.uk/pregnancy/keeping-well/your-babys-movements/). The third-person chest grammar reuses the existing chest signal. No model decides urgency.

[emergency_detector.py](../../emergency_detector.py) preserves the prior conservative dengue trigger when “feel like throwing up” is now recorded as nausea. [CDC dengue guidance](https://www.cdc.gov/dengue/signs-symptoms/index.html) distinguishes nausea from repeated vomiting. The prototype can over-escalate this wording and unrelated cross-turn signals. This compatibility safeguard requires professional review. All thresholds, mappings, negation handling and pediatric contexts require qualified clinical review before any patient-facing use.

## Verification

- [Benchmark, extraction review and held-out metrics](verification.md)
- [Synthetic browser conversations](conversations.json)
- [Stomach](stomach.png) · [Ear](ear.png) · [Independent timelines](timelines.png) · [Correction](correction.png) · [New complaint](switch.png)
- [Negation](absent.png) · [Emergency](emergency.png) · [Ambiguity](ambiguous.png) · [Greeting](greeting.png) · [Spelling](spelling.png)

Run from the repository root with the [4.5B index](../phase45b/README.md) installed.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
.\.venv\Scripts\python.exe -B docs/phase45c/evaluate.py
.\start-local.ps1 -GuestOnly
```

With the guest server running, use a separate shell with an existing Playwright Core and Chromium installation. Run `node docs/phase45c/browser.cjs`. PLAYWRIGHT_CORE may point to the installed module. The browser script uses isolated guest pages, blocks non-loopback requests and rewrites only synthetic screenshots and conversation output. It needs no account credentials. The server was stopped after the verification run.
