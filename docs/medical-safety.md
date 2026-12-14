# Medical safety policy

Current version `phase2-2026-12-14.1` builds on `phase1-2026-12-13.1`.
The Phase 1 source review below is retained. Phase 2 additions were reviewed
against the linked guidance on 14 December 2026.

Chat checks each turn and the combined thread, preserving the highest concern.
Immediate intent and breathing aliases extend the existing NHS mappings. See
[NHS crisis guidance](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/behaviours/help-for-suicidal-thoughts/)
and [breathing difficulty](https://www.nhs.uk/symptoms/shortness-of-breath/).
Severe descriptors combined with abdominal pain or sudden headache may trigger
emergency guidance across messages. See [NHS stomach pain](https://www.nhs.uk/symptoms/stomach-ache/)
and [headache guidance](https://www.nhs.uk/symptoms/headaches/).
Chat also escalates dengue mentions with abdominal pain, bleeding or vomiting.
This is deliberately broader than [CDC dengue warning signs](https://www.cdc.gov/dengue/signs-symptoms/index.html),
including any recognized vomiting. The prototype cannot reliably separate
different people, questions, severity, frequency or timing. These combinations
may over-escalate. No provider may weaken a decision. Every threshold, fallback,
new alias, topic association and follow-up still needs qualified clinical review.

**All rules and educational content require professional clinical review. Nothing
in this repository is clinically validated. Passing software tests is not evidence
of diagnostic accuracy, sensitivity, specificity or suitability for patient care.**

Use synthetic descriptions only. This is an English-language educational prototype,
not a medical device, diagnostic service, continuous monitor or emergency service.

## Processing and urgency

`symptom_processing.py` normalizes Unicode compatibility forms, case, supported
contractions, whitespace, hyphens and non-sentence punctuation. Sentence boundaries
and contrast/event words constrain context. Phrase expressions use word boundaries.
Supported aliases map to canonical concepts; the system does not fuzzy-match arbitrary
misspellings. `diarrhea` and `diarrhoea`, for example, represent the same concept.

Each mention records a normalized matched phrase, clause context and one of
`present`, `negated`, `historical`, or `uncertain`. Simple negation lists are supported,
but complex language can still be misread. Negating severity ("not severe chest pain")
does not reliably negate the underlying symptom; it produces uncertainty. Questions
and hypothetical wording receive precautionary handling. Contradictory reports retain
the active warning and request clarification rather than silently denying it.

Explicit durations (such as "for 2 days" or "since yesterday") and severity words or
scores are recorded. They are not verified measurements. They are not reliably linked
to individual symptoms, and duration thresholds do not determine a diagnosis.

`emergency_detector.assess_urgency()` considers independent warning concepts,
selected combinations, historical warning context and the minimum urgency of **every**
matching pattern. It takes the highest level:

1. `emergency`: immediate emergency assessment.
2. `urgent`: assessment today, with immediate human contact for specified concerns.
3. `clinical_review`: a clinician needs to clarify the symptoms; not approval for home care.
4. `undetermined`: insufficient information, not low risk or reassurance.

`chatbot_logic.py` selects education only after urgency is established. Educational
patterns are sorted by their urgency floor, specificity and stable identifier, not
the original arbitrary priority numbers or list order. Emergency results omit all
routine educational explanations and follow-up questions. They retain action,
reasons, recognized context, limitations and warnings. Neither a setting nor
`analyze_symptoms(..., emergency=False)` can disable safety checks.

## Source-informed rules and deliberate policy differences

Sources below support the clinical warning concepts. They do **not** validate the
phrase recognizer, context parser, thresholds, combinations or overall application.
The application says "local emergency services" instead of assuming that UK phone
numbers apply to every user. No location-specific crisis helpline is bundled.

| Topic and authoritative reference | Implemented policy and review required |
|---|---|
| [NHS: shortness of breath](https://www.nhs.uk/symptoms/shortness-of-breath/) | Emergency guidance for supported current/uncertain breathing difficulty and blue/grey lips. NHS distinguishes severe emergency symptoms from other urgent breathing symptoms. Escalating all matched breathing difficulty is a deliberate broader prototype policy because severity is unreliable. |
| [NHS: chest pain](https://www.nhs.uk/symptoms/chest-pain/) | Current/uncertain chest pain, pressure or tightness escalates immediately. The source has more specific emergency criteria; this deliberately broader rule needs clinical review to reduce inappropriate escalation without missing emergencies. |
| [NHS: stroke symptoms](https://www.nhs.uk/conditions/stroke/symptoms/) | Facial droop, one-sided weakness and speech changes escalate independently; both signs are not required. Recently resolved signs still escalate. The source specifies recent symptoms within 24 hours; unclear timing is conservatively escalated because this parser cannot reliably calculate that window. |
| [NHS: headaches](https://www.nhs.uk/symptoms/headaches/) | Supported sudden/worst-ever headache phrases and headache with fever plus neck stiffness escalate. A severe headache otherwise receives at least urgent review. The vocabulary and combinations are incomplete and require specialist review. |
| [NHS: anaphylaxis](https://www.nhs.uk/conditions/anaphylaxis/) | Tongue/throat swelling or tightness and supported facial/lip swelling trigger immediate assessment. The source describes sudden symptoms and context; escalating facial swelling without proving onset is deliberately conservative. Food exposure is never inferred. |
| [NHS: help for suicidal thoughts](https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/behaviours/help-for-suicidal-thoughts/) | Self-harm thoughts prompt human support now and assessment today, with explicit emergency advice if the person might act or cannot stay safe. Supported immediate intent, inability to stay safe or overdose wording escalates immediately. The rules cannot assess actual intent, access to means or safety. |
| [NHS: appendicitis](https://www.nhs.uk/conditions/appendicitis/) | Lower-right abdominal pain receives urgent same-day assessment; supported severe abdominal pain escalates immediately. This identifies a concern, not appendicitis. It cannot exclude atypical presentations. |
| [NHS: seizure first aid](https://www.nhs.uk/symptoms/what-to-do-if-someone-has-a-seizure-fit/) | Current/uncertain seizure or loss of consciousness escalates. NHS distinguishes first/prolonged/repeated seizures and care plans; escalating every current seizure is broader and needs clinical review. |
| [St John Ambulance: first-aid advice](https://www.sja.org.uk/first-aid-advice/) | Supported unconsciousness/unresponsiveness and severe/uncontrolled bleeding prompt emergency assessment. General instructions defer to emergency responders; the app does not teach resuscitation or replace first-aid training. |
| [NHS: heat exhaustion and heatstroke](https://www.nhs.uk/conditions/heat-exhaustion-heatstroke/) | Heat exposure with confusion or fainting escalates. This precautionary combination does not distinguish all forms of heat illness or measure temperature. |
| [NHS: dehydration](https://www.nhs.uk/conditions/dehydration/) | Reduced urination and inability to retain fluids receive urgent review. Dizziness/dry-mouth education never establishes that hydration alone is sufficient. Children and vulnerable adults need separate clinical evaluation. |
| [NHS: blood in urine](https://www.nhs.uk/symptoms/blood-in-urine/) | Supported blood-in-urine wording receives urgent review, even without the kidney-stone pattern. No cause is diagnosed. |
| [NHS: rectal bleeding](https://www.nhs.uk/symptoms/bleeding-from-the-bottom-rectal-bleeding/) | Blood in stool receives urgent review; supported severe/uncontrolled bleeding escalates. Sending all reported stool blood for same-day review is broader than source criteria. |
| [NHS: eye pain](https://www.nhs.uk/symptoms/eye-pain/) | Vision loss escalates immediately; eye pain receives urgent review. Some other source emergency situations are not modeled. This is not comprehensive ophthalmic triage. |
| [NHS: hearing loss](https://www.nhs.uk/conditions/hearing-loss/) | Supported sudden hearing-loss phrases, or hearing loss with ear pain/discharge, receive urgent assessment independently of the educational pattern. The rule cannot establish suddenness reliably or cover all hearing-loss presentations. |
| [NHS: septic arthritis](https://www.nhs.uk/conditions/septic-arthritis/) | Joint pain/stiffness with fever receives urgent review instead of routine education taking precedence. The rule cannot exclude serious joint infection without fever. |
| [NHS: diabetic ketoacidosis](https://www.nhs.uk/conditions/diabetic-ketoacidosis/) | Thirst/urination changes with confusion or rapid breathing escalate. The source also describes deeper breathing and other warning signs; this narrow rule is not a DKA screen or glucose/ketone interpretation service. |
| [NHS: bleeding in pregnancy](https://www.nhs.uk/pregnancy/common-symptoms/vaginal-bleeding/) and [pre-eclampsia](https://www.nhs.uk/conditions/pre-eclampsia/) | Pregnancy plus bleeding or supported severe headache/abdominal pain escalates. Sources distinguish maternity urgency and emergency severity; this prototype escalates more broadly and cannot reliably establish pregnancy, gestational age, bleeding site, or postpartum context. |
| [NHS: baby's movements](https://www.nhs.uk/pregnancy/keeping-well/your-babys-movements/) | Supported reduced-movement descriptions explicitly instruct immediate maternity/midwife contact, not waiting until the next day. |

Additional policy choices requiring clinical review: a reported severe/unbearable
symptom or score of 9/10–10/10 raises urgency to at least urgent, even if the symptom
itself is unrecognized;
generic confusion and fainting receive urgent review with conditional emergency
instructions; reported low oxygen escalates without interpreting any numerical value.
These are precautionary engineering policies, not source-endorsed scoring systems.

## Review of the 23 retained educational topics

All rows below remain **pending professional clinical review**. Urgency floors only
apply to present/uncertain concepts. Independent safety signals may raise any floor.
Source-informed escalation does not validate the explanatory matching criteria.

| ID / original topic | Floor | Phase 1 review outcome |
|---|---|---|
| respiratory | clinical_review | Removed home-care-only conclusion; cannot shadow pneumonia. |
| gastrointestinal | clinical_review | Added spelling/synonym support; fluid-loss and bleeding signals evaluated separately. |
| headache | clinical_review | Removed low-risk conclusion; sudden severe and other supported warnings override. |
| chest | emergency | Coherent emergency response with no routine differential list. |
| diabetes | clinical_review | Thirst/urination education only; confusion/breathing combination raises urgency. |
| allergy | clinical_review | Rash/itching education; airway warning signals evaluated independently. |
| urinary | urgent | Back pain with painful urination or fever; no urinary diagnosis. Broad fever alternative needs review. |
| breathing / asthma | emergency | Wheezing with breathing difficulty no longer receives routine inhaler/home-care advice. |
| dehydration | clinical_review | No assumption that drinking fluids alone resolves symptoms. |
| appendicitis | urgent | Urgency takes precedence over respiratory education; severe abdominal pain escalates. |
| stroke | emergency | Individual neurological warnings also escalate without a complete pattern. |
| fatigue / anemia | clinical_review | No diagnosis from fatigue/pallor; urgent warnings remain independent. |
| joint / arthritis | clinical_review | Fever combination raises urgency; no stretching treatment recommendation. |
| mental_health | clinical_review | Separate support and emergency paths for self-harm wording. |
| ear | clinical_review | Fever now satisfies the associated-symptom group; sudden hearing loss or hearing loss with ear pain/discharge raises urgency independently. |
| pneumonia | emergency | More specific than general respiratory pattern; all emergency education suppressed in UI. |
| food_allergy | emergency | Broader airway swelling terms; no unsupported inference of food exposure. |
| kidney_stone | urgent | Side pain and blood in urine are a concern, not a stone diagnosis. |
| sinus | clinical_review | Removed steam-inhalation advice; eye warning signals remain independent. |
| conjunctivitis | clinical_review | Removed low-risk claim; eye pain/vision loss raise urgency. |
| heat | emergency | Confusion/fainting with heat exposure takes precedence over routine patterns. |
| seizure | emergency | Immediate response; specific seizure care plans cannot be evaluated. |
| pregnancy | emergency | Precautionary escalation; needs obstetric review and better postpartum/gestation coverage. |

## Known limitations and clinical review gates

- No clinical validation, calibration, diagnosis, probability estimate or medication dosing.
- Phrase coverage is finite. Unsupported symptoms, languages, spelling, idioms and
  complex punctuation can be missed. A list of synonyms is not language understanding.
- Negation uses bounded clause context. Coordinated lists, double negatives, implicit
  symptoms and long sentences can be misunderstood. A denial can be mis-scoped.
- History is heuristic: explicit remote markers (weeks/months/years ago, childhood,
  last week/month/year and selected older years) differ from recent/unclear history.
  It is not a date parser. Repeated/current symptoms can be over-escalated or misattributed.
- Recent/unclearly timed past warning symptoms usually receive urgent review; recent
  stroke-like signs escalate immediately. Explicit remote warning history prompts
  clinical review and clarification, not a declaration that the person is safe.
- Subject attribution, family history, quotations, sarcasm and pronouns are not reliably
  resolved. Symptoms from different people or time periods can be combined incorrectly.
- Any question-marked sentence is treated cautiously, including negated mentions.
  Hypothetical questions can therefore trigger unnecessary emergency guidance.
- Severity is not reliably linked to each symptom. Age-specific criteria, full pregnancy
  and postpartum rules, injury context, vital signs and chronic care plans are absent.
- Pattern warnings are educational reminders, not an exhaustive list of executable rules.
  Unsupported red flags and descriptions can still be missed even when an educational
  pattern matches. Coverage and clinical thresholds require independent review.
- Emergency output gives general action and defers to responders. It is not a complete
  emergency treatment protocol and does not establish a person's country or location.
- Chat has short-lived in-memory context. External integrations are opt-in.
  Read [the data flow](phase2.md) before enabling any provider.

Before any patient use: a qualified clinical team must review every alias, context
rule, urgency floor, special combination, warning and instruction; evaluate false
negatives and false positives on an appropriate independently reviewed dataset;
define supported populations and exclusions; and approve a versioned safety policy.
This phase does not satisfy those gates.
