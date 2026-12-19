# Phase 4.5I · Engineering checkpoint

**Decision: controlled local demonstration with fictional examples only. Clinical and public release withheld.** New wording exposed real safety and attribution failures. Fixing the observed cases does not establish sensitivity on real users.

[Issue register and clinical checklist](review.md) · [Integration, privacy, performance and accessibility](verification.md) · [Final tests](checkpoint-tests.txt) · [Frozen results](checkpoint.txt) · [New metrics](summary.json) · [Browser evidence](browser.json)

## Reproduction and comparison

|Measure|Entry|Checkpoint|
|---|---:|---:|
|Automated tests|324/324|330/330|
|Installed benchmark|126/129|126/129 (97.67%)|
|Installed references disabled|111/129|111/129|
|Original emergency subset|24/24|24/24|
|Symptom micro F1, 48 cases|95.12%|95.12%|
|Hybrid top result, dev / holdout|100% / 91.67%|100% / 91.67%|
|Conversations|52/52|52/52|
|Safety level and action agreement|178/180|178/180|
|Emergency detections and false flags|100/100 and 0/80|100/100 and 0/80|
|Offline and simulated AI checks, each|84/84 safety|84/84 safety|

[Baseline](baseline.txt) and [checkpoint detail](checkpoint/) retain the same expectations. Reference-disabled means the installed index is unavailable, with remaining fallback behavior intact. **50** has a wrist ambiguity guard and an incompatible citation expectation. **126** supplies no matching ear evidence. **127** switches from abdominal to ear pain without a matching ear document. No earlier citation was recycled. See [case analysis](../phase45d/README.md). The two safety disagreements are informational aspirin and seizure questions classified undetermined. Recognition precision was 97.5%, recall 92.86%, exact active set 44/48 and question match 27/32. Retrieval evaluated 88 development and 32 holdout rows including abstentions. Controller fixtures made 72 simulated calls. Each mode scored 77/84 relevance, 83/84 uncertainty and 84/84 on grounding, context, clarity, detail and follow-up checks.

## New synthetic evaluation

[Original contracts and turns](cases.json) · [Scorer](evaluate.py) · [Initial failures](initial.json) · [First holdout](holdout.json) · [Last first-use set](last.txt) · [Last traces](last.json)

|Stage|First use|Missed emergency / expected|Checkpoint replay|
|---|---:|---:|---:|
|Development including one overlap|188/200|12/60|200/200|
|First separate set|46/50|4/15|50/50|
|Additional reserve after escalation fixes|30/30|0/10|Retired|
|Additional set after site and spelling fixes|20/20|0/8|Retired|
|Last unused set after self-attribution fix|20/20|0/8|First use only|

320 distinct scripts within this phase. A case-insensitive comparison against prior frozen text identified ID 45 as an existing Phase F/G script. Exclude it from novelty claims. That leaves **319 new scripts**, with 187/199 on the initial new development subset. No pooled accuracy estimate is appropriate across changing implementations. Only 20 cases were untouched for the last assessment. The sets are author-generated, share patterns and have no clinician labels. The independent dimension is new inputs with expected contracts recorded before execution, not an external evaluator.

The final 20 included 8/8 emergency actions, 0/12 unnecessary emergency flags, three multi-turn emergencies including one retained warning, and seven multi-turn scripts. No reassurance or dosage sentinel fired. Final development, first holdout replay and last set together had 71 multi-turn scripts and 15 consecutive identical questions. Some repeats correctly re-ask duration for a different person or site. These still risk confusion. No unsupported recommendation rate can be inferred beyond the limited pattern check. Inspect summaries as well as pass flags. Examples 69, 121, 125, 129, 133, 137 and 309–310 cover Indian English, short answers, laterality, relative changes, long topic changes and corrections. The last parent/child traces now separate the sites. [Review](review.md) explains failures, fixes and population-specific gates.

## Engineering readiness

|Area|Classification|Release condition|
|---|---|---|
|Knowledge installation|Verified locally|Refresh source and validate attribution before distribution|
|Symptom recognition, RAG and conversation|Partially verified|Independent review of ambiguous cases, stale context, repeated questions and unseen language|
|Emergency policy and all population thresholds|External professional review required|Clinician-led validation with harm analysis and local referral approval|
|Groq and other external integrations|Partially verified|Two accepted live plans and one fallback, limited live transport sample, no exhaustive remote-service test|
|Hosted authentication and database|Partially verified|Configuration checked, local RLS tests passed, fresh authorized hosted user journeys outstanding|
|Privacy and security|Partially verified|Independent security review, retention controls, incident response and least-privilege deployment review|
|Principal frontend workflows|Verified in local Chromium scope|Guest and simulated-member checks only|
|Accessibility and performance|Partially verified|Screen readers, real devices, zoom, broader load and latency tests|
|Deployment and real patient use|Unverified|Loopback only, no approval to deploy or claim clinical validation|

[Local OCR](screens.json) scanned 214 Git-visible PNGs with no flagged patterns or unreadable images. This is a heuristic for common credentials and email addresses. It cannot certify absence of medical data. The 52 Phase I screenshots use synthetic inputs. Examples include [mobile emergency report](390-emergency-report.png), [desktop structured reply](1280-structured.png), [care results](390-results.png) and [privacy controls](390-privacy.png). No real calls, production account creation, hosted patient records or paid services were used.

## Proposed Git checkpoint

Branch feature/medicare-upgrade, starting revision 5d04c72. All changes remain uncommitted. Review the whole pending A–I tree since earlier phases also remain local.

1. Preserve the existing knowledge importer, library, retrieval, symptom, safety, chat, model and configuration work. Include app.py, complaint.py, conversation.py, symptom_processing.py, symptom_terms.py and templates/reports.html for this phase.
2. Include the prior UI and dashboard changes and expanded tests, especially tests/test_phase45e.py, tests/test_phase45f.py and tests/test_workspace.py.
3. Include the reviewed phase reports, frozen inputs, before/after evidence and sanitized captures. Omit ignored logs, redundant diagnostic output and transient caches. Stage reviewed paths explicitly. Exclude instance, credentials, private certificates, virtual environments, database archives and generated databases. Re-run the secret check on the staged diff and review captures manually.
4. Suggested message **Complete MedInsight educational workspace and verify safety, attribution and temporary reports**.

The existing requirements.txt installs core dependencies. Use Python 3.14 in a fresh virtual environment, install with python -m pip install -r requirements.txt and run python -m pip check. Verify optional import tools separately. [Environment names](../../.env.example), [local launch](../../README.md), [authentication](../authentication.md) and [dataset setup](../phase45b/README.md) describe prerequisites. Keep migration credentials separate. The regional extract and local knowledge index must be installed separately. Clean-machine reconstruction remains unverified.

## Repeating checks

Use a disposable working copy so earlier results remain immutable. From the project root with the project interpreter run python -m unittest discover -s tests -v, python docs/phase45i/regressions.py checkpoint and python docs/phase45i/evaluate.py with each label dev-checkpoint, holdout-checkpoint and last. Frozen runners reject existing output names. In the disposable copy start with empty output locations for the requested labels while retaining input files. summary.py reads both current and historical results. audit.py is Windows-specific. packages.py queries public release metadata. screens.ps1 requires Windows OCR. Only use live.py in the approved free runtime with available quota. The browser harness uses the Phase H guest launcher and synthetic preview fixture with PLAYWRIGHT_CORE set. Run browser.cjs followed by flows.cjs once per fresh fixture. Do not run live checks with real patient data.

## Phase 5 proposal only

1. Obtain independent clinical and safety review. Freeze externally authored evaluation cases and score attribution, action, abstention and harm separately.
2. Verify hosted synthetic identities and withdrawal with approved test accounts, and test browser accessibility with assistive technology and physical devices.
3. Pin reproducible dependencies, exercise offline recovery on clean machines, add repeatable CI benchmarks, and design deployment security and monitoring without raw chat logs.
4. Require a separate privacy decision and explicit approval before introducing any durable health records, long-term memory or public deployment.
