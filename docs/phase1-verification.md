# Phase 1 implementation and verification

Date: 13 December 2026. Branch: `feature/medicare-upgrade`.
Baseline commit: `acf70acb6682d2ea10c1447204712baeb309c893`.
Rules version: `phase1-2026-12-13.1`.

Changes are local and uncommitted. No push, merge, deployment or next-phase work was
performed. No dependencies were added or installed. All test data is synthetic.

## Files

Created:

- `symptom_processing.py`
- `tests/__init__.py`
- `tests/test_assessment.py`
- `tests/test_app.py`
- `tests/test_regressions.py`
- `docs/medical-safety.md`
- `docs/phase1-verification.md`

Modified:

- `app.py`, `chatbot_logic.py`, `emergency_detector.py`, `prompts.py`
- `public/script.js`, `public/style.css`
- `templates/base.html`, `templates/index.html`, `templates/result.html`
- `templates/emergency.html`, `templates/reports.html`, `templates/settings.html`
- `README.md`

## Actual verification results

| Check | Result |
|---|---|
| `python -B -m unittest discover -q` | **102 tests passed**, no failures or errors. Includes 23 individually named pattern cases and parameterized synthetic subcases. |
| Audit regressions against original Git code and original templates | **17/17 failed assertions as expected**, zero test execution errors. Original modules were loaded in an isolated Python process and original templates through Jinja's in-memory `DictLoader`; no checkout, branch switch or source overwrite was needed. |
| Same audit regression tests against new implementation | **17/17 passed** as part of the full suite. |
| Python syntax | All **9** project/test Python files compiled from source in memory. |
| `node --check public/script.js` | Passed. |
| JavaScript behavior with mock DOM | Sample filling, symptom chips, character-limit guard, focus/blur and pages without a form passed. This is not a browser rendering test. |
| `python -B -m pip check` | No broken requirements found. No advisory/vulnerability scan is implied. |
| Actual loopback HTTP GET checks | `/`, `/emergency`, `/reports`, `/settings`, `/style.css`, `/script.js`: HTTP 200 and correct MIME types. |
| Actual loopback HTTP POST checks | Valid respiratory-emergency, spelling-variant and negated-emergency submissions: 200; blank/4,001-character input: 400; 70,000-character body: 413. |
| Test server cleanup | Temporary loopback server shut down and joined successfully. |
| `git diff --check` | Passed. Git may print Windows LF/CRLF conversion notices; these are not whitespace errors. |
| Diff review | All modified source/templates/assets and documentation reviewed, together with newly added files. |

Environment: existing Python 3.14.0, Flask 3.1.3 and Node installation. The browser UI
has not been visually validated with an automated browser or a screen reader. No
clinical evaluation, penetration test, external API call, patient-data processing,
production hosting verification or database work is represented by these checks.

## Reproduced audit behavior: before and after

These are software outputs for synthetic text, not medical diagnoses or clinical
performance measurements. "Emergency" below means the prototype displays immediate
emergency assessment guidance. "Undetermined" does not mean safe.

| Synthetic input / failure | Original behavior | Phase 1 behavior |
|---|---|---|
| `fever and cough` | Medium / home monitoring | Clinical review; no home-care-only conclusion. |
| `chest pain and shortness of breath` | Critical with disease list | Emergency; routine explanations and questions suppressed. |
| `vomiting and diarrhea` | Fixed gastrointestinal guidance | Recognized, clinical review; no unsupported diagnosis list. |
| `fever and cough and breathing difficulty` | Medium / home care; pneumonia lost priority tie | Emergency; pneumonia is the more specific internal educational match; emergency output takes precedence. |
| `I have difficulty breathing` | Critical | Emergency retained; shared symptom context now applied. |
| `I have breathing difficulty` | Undetermined | Emergency. |
| `I cannot breathe` | Undetermined | Emergency; supported contractions also recognized. |
| `sudden facial droop and one-sided weakness` | Undetermined | Emergency; individual supported neurological signs are enough. |
| `sudden worst-ever headache` | Low to Medium / routine observation | Emergency. |
| `loss of consciousness` | Undetermined | Emergency. |
| `swollen tongue and throat tightness` | Undetermined | Emergency. |
| `I intend to harm myself now` | Undetermined | Emergency support now. |
| `No chest pain and no shortness of breath` | False Critical emergency | Both reliably negated; urgency undetermined, with limitations and clarification. |
| `I have no fever and no cough` | False respiratory pattern | Negated symptoms; no respiratory match and no reassurance. |
| `vomiting and diarrhoea` | Undetermined | Same supported concepts and pattern as US spelling. |
| `I feel sick and keep throwing up` | No recognized cluster | Vomiting recognized; no complete pattern, so clarification remains necessary. |
| `ear pain and fever` | Undetermined despite the original description mentioning fever | Ear educational pattern recognized; clinical review. Hearing loss with ear pain/discharge raises urgency independently. |
| `fever cough abdominal pain lower right abdomen` | Respiratory home-care guidance won a tie | Urgent abdominal concern takes precedence; urgent assessment today. |
| `headache with chest pain` | Emergency title retained migraine/tension-headache list and routine questions | Coherent emergency response; no routine condition list or questions. |
| `slurred speech and weakness` | Critical pattern but emergency boolean false | Emergency pattern and boolean agree. |
| `pregnant and bleeding` | Critical pattern but emergency boolean false | Emergency pattern and boolean agree; deliberately conservative obstetric policy documented. |
| `anxiety sadness thoughts of self-harm` | Medium / generic support | Human support now, assessment today; explicit emergency action if intent or inability to stay safe. |
| `chest  pain` / `chest` followed by newline then `pain` | Undetermined | Whitespace normalized; emergency. |
| `headachelessness` | False headache match | Word boundary respected; no supported symptom match, uncertainty shown. |
| `rash and itchy skin` | Fixed allergy response | Both concepts recognized; educational context and clinical review, independent safety checks retained. |
| Remote history: `I had chest pain two years ago` | False current emergency | Historical mention, clinical review/clarification; not assumed to be current. |
| Recent resolved neurological symptoms | Could be missed without literal `stroke` | Emergency even if resolved when timing is recent or unclear. |
| `not sure if I have chest pain` | No uncertainty handling | Precautionary emergency with explicit uncertain context. |
| Empty form POST | HTTP 200 and missing samples/activity | HTTP 400, clear error, six sample buttons and three sample activity items retained. |
| 600,000-character input | Accepted and echoed | HTTP 413; request rejected. |
| Settings switches | Cosmetic toggles implied safeguards could be disabled | Read-only capabilities; safety cannot be disabled. |
| Reports/activity | Static values presented partly as live data; percentages summed to 144% | Explicit demonstration labels; counts on a stated illustrative scale, no fake percentage distribution. |

## Manual checks

1. Run `.\.venv\Scripts\python.exe -B app.py` from the project root and open
   `http://127.0.0.1:5000`.
2. Verify CSS and JavaScript load, sample buttons fill the textarea, and symptom chips
   append text without exceeding the 4,000-character limit.
3. Confirm limitations and emergency guidance appear before the form. Try keyboard
   navigation and a narrow/mobile viewport; inspect for clipping and readability.
4. Submit `vomiting and diarrhoea for 2 days`. Expect the recognized concepts,
   reported duration, clinical-review action and educational context.
5. Submit `fever and cough and breathing difficulty`. Expect immediate emergency
   action above the input quote, reasons, no routine explanations and no follow-up questions.
6. Submit `No chest pain and no shortness of breath`. Expect reported-absent symptoms,
   undetermined urgency and no statement that the person is safe.
7. Submit `I had chest pain two years ago`, then `not sure if I have chest pain`.
   Expect historical review for the first and precautionary emergency handling for the second.
8. Submit an unrecognized synthetic description. Expect neutral undetermined styling,
   limitations and clarification. Submit punctuation-only text to exercise a visible error.
9. Use the test suite to exercise empty, malformed and oversized requests, since browser
   required/maxlength validation intentionally blocks some of them before submission.
10. Open Emergency, Reports and Settings. Check emergency limitations, demonstration labels,
    read-only settings and rules version. Refresh settings: no pretend preferences are saved.
11. Stop the local server with Ctrl+C when finished.

## Remaining issues and phase boundary

No failing automated test remains. This does **not** mean the application is free of
defects or clinically reliable. Known functional limitations include heuristic negation
and history scope, finite phrase recognition, incomplete subject attribution, missing
conversation state and incomplete population-specific triage. For example, a sentence
mixing a history of stroke with a current headache can be over-escalated because time
context is not reliably attached to each individual symptom.

All medical rules, urgency thresholds, aliases and wording require professional clinical
review. Unsupported emergency descriptions can still be missed. The conservative rules
also create false alarms. See [medical safety policy](medical-safety.md).

Reports and activity deliberately remain hardcoded examples. Authentication, persistence,
CSRF/rate-limit/security-header hardening, dependency locking, AI/APIs, user history,
report generation and full UI/accessibility validation remain later phases. Only request
validation/size controls explicitly approved for Phase 1 were added from that wider work.

Recommended next steps: review these local changes and the clinical policy; complete
manual browser checks and obtain qualified clinical review; then explicitly approve the
next scope. Do not treat a successful demo as authorization to collect patient data or deploy.
