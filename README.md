# MedInsight | Phase 4.5B local medical knowledge

With the project virtual environment installed, use Python with SQLite FTS5.
Run the importer once to install or update the public English MedlinePlus index.
Skip the importer if the index is already installed.

```powershell
.\.venv\Scripts\python.exe -B import_knowledge.py
.\start-local.ps1 -GuestOnly
```

Open [MedInsight](http://127.0.0.1:5000/). Search runs locally. The app does
not download data on startup. Without the index, the existing saved notes
and independent emergency controls remain available. Use synthetic examples only.
See [Phase 4.5B setup, offline import, verification and recovery](docs/phase45b/README.md).

## Phase 4 authentication, accounts and privacy

Run `.\start-local.ps1 -Full` for the configured free development stack or
`.\start-local.ps1 -GuestOnly` for offline use. See the guide before opting into encrypted storage.

[Sign-in, email codes, consent and local setup](docs/authentication.md). Open
[MedInsight](http://127.0.0.1:5000/) after starting Flask. Choose Continue as guest
or sign in. Account actions are under Settings → Account. Account storage requires
revision 002_accounts. Run `.\start-local.ps1 -Check` from a restricted runtime shell
to check database grants and provider settings before testing sign-in.

[Database review, setup, SQL lessons and authentication plan](docs/database.md).
Guest chat stays in memory. Hosted changes require separate approval.

[Phase 2.2 setup and verification](docs/phase22.md) covers the shared interface,
temporary conversations and Bengaluru care directory. It supersedes earlier
instructions for those features. [View browser screenshots](docs/phase22-screenshots/).

[Free provider setup and verification](docs/free-development.md) covers Groq,
live MedlinePlus, US drug references and optional regional OpenStreetMap files.
All providers default off. OpenAI and Google Places are disconnected.

Local Flask/Jinja research prototype for **synthetic examples only**. MedInsight
cannot diagnose, rule out danger or monitor a patient. It is **not clinically
validated**. Contact local emergency services immediately in an emergency.

Start at **/** for a conversation. Try “What causes kidney stones?” followed by
“Symptoms?” or describe a cough and fever, then answer “two days”. The secondary
form is at **/assessment**. Emergency guidance, sample reports and read-only
settings remain available. New chat clears the current thread.

By default the demo uses local safety rules, questions and a small library of
linked notes. The free adapters are opt-in.
See [architecture](docs/phase2.md) and [provider review](docs/providers.md).

## Run locally

Use Python 3.11+ for the test suite and Flask 3.1+ for the request protections.
Local checks used Python 3.14 and Flask 3.1.3. No new runtime packages are needed.

On Windows PowerShell, with the existing environment:

```powershell
.\.venv\Scripts\python.exe -B app.py
```

For a fresh environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B app.py
```

Open `http://127.0.0.1:5000`. This starts the local development server with debug
disabled. It is not a production deployment procedure. Dependency locking and
production hosting remain future work. Do not expose this unauthenticated demo.

## Project structure

```text
Medical_ChatBot/
├── local_demo.py             # Configuration, local access, CSRF, headers and limits
├── chat.py                   # Temporary state, API, response composition and checks
├── conversation.py           # Context, topics, follow-up choices and urgency floor
├── providers.py              # Provider interfaces and bounded HTTPS transport
├── evidence.py               # MedlinePlus client, parser, cache and saved notes
├── ai.py                     # OpenAI Responses adapter and usage budget
├── care.py                   # Optional location provider
├── app.py                    # Flask routes, validation, shared dashboard context
├── symptom_processing.py     # Normalization, aliases, mention context and descriptors
├── emergency_detector.py     # Mandatory urgency assessment
├── chatbot_logic.py          # Structured result and legacy template fields
├── prompts.py                # 23 educational patterns and urgency floors
├── public/
│   ├── chat.css, chat.js, mark.svg, care.js
│   ├── script.js
│   └── style.css
├── templates/
│   ├── chat.html
│   ├── base.html
│   ├── index.html
│   ├── result.html
│   ├── emergency.html
│   ├── reports.html
│   └── settings.html
├── tests/
│   ├── test_chat.py, test_providers.py, care.test.js
│   ├── __init__.py
│   ├── test_assessment.py
│   ├── test_app.py
│   └── test_regressions.py
├── docs/
│   ├── phase2.md, providers.md
│   ├── medical-safety.md
│   └── phase1-verification.md
└── requirements.txt
```

The previous `static/`, `api/index.py` and `vercel.json` structure is obsolete.
This phase does not add or verify deployment configuration.

## How the secondary symptom checker works

1. Flask accepts a form POST to `/analyze`. A shared renderer preserves the dashboard
   context on errors. Exactly one symptom field and no files are allowed. JSON is not
   supported by this HTML form endpoint.
2. The recognizer normalizes case, whitespace/newlines, supported contractions and
   punctuation. Word-boundary matching maps supported aliases to canonical concepts.
   Negated, historical and uncertain mentions are retained separately from active ones.
3. All matching educational patterns are collected. The mandatory safety assessment
   evaluates independent warning signs, supported combinations and **all** pattern
   urgency floors. The highest applicable urgency wins.
4. Educational selection uses urgency floor and specificity, with a stable tie-break.
   It cannot lower the already determined urgency. Pneumonia therefore no longer loses
   to a general respiratory pattern, and urgent abdominal findings cannot be hidden
   by unrelated respiratory symptoms.
5. A dataclass-backed result is rendered through Jinja. Emergency results show the next
   action prominently and omit routine explanations and follow-up questions. Unknown
   descriptions remain undetermined, with clarification and warnings rather than reassurance.

`analyze_symptoms(text, emergency=False)` still returns a dictionary, including the
legacy `title`, `risk_level`, `urgency`, `summary`, `care_advice`, `red_flags`,
`follow_up_questions`, `matched_pattern`, `input_summary` and `disclaimer` fields.
`possible_conditions` is now an empty compatibility list rather than an unsupported
diagnosis list. An explicit `emergency=True` can only escalate; false cannot disable safety.

The structured fields include recognized/negated/historical/uncertain symptoms,
mention evidence, reported duration/severity, urgency level and reasons, uncertainty,
limitations, next action, educational explanations, warnings, matched pattern IDs and
`rules_version`. IDs are for traceability, not diagnoses. They remain available internally
even when emergency education is suppressed in the UI.

The levels `emergency`, `urgent`, `clinical_review` and `undetermined` describe proposed
next steps. They are not disease probabilities or a calibrated medical risk score.

## Input limits and errors

- Maximum raw symptom text: **4,000 characters**, checked before trimming.
- Maximum request body: **64 KiB**; multipart field memory also limited to 64 KiB,
  with at most 10 parts. These require the current Flask environment.
- Empty, duplicate, numeric/punctuation-only, oversized text or unsupported control
  characters: HTTP **400**, with a visible error and intact sample dashboard context.
- Oversized request body: HTTP **413**.
- Unsupported media type, such as JSON: HTTP **415**.
- Uploads are rejected. Errors do not echo large rejected bodies or exception details.
- Unicode text without a supported English phrase is not assumed to be medically safe.

Reports, counts and activity are explicitly labeled synthetic demonstration data.
Settings are read-only capability descriptions. Mandatory safety and limitations
cannot be switched off. The form has no history. Chat temporarily retains turns
in server memory. All POSTs require a session-bound CSRF token.

## Automated tests

`unittest` was chosen because it is part of Python, adds no dependencies, supports
table-driven cases and mocking, and works with Flask's built-in test client.
Fixtures are synthetic descriptions only. Assertions describe desired outcomes;
they do not simply reproduce the matching implementation.

Run the full suite from the repository root:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
```

Run just the audit regressions:

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_regressions -v
```

Additional checks:

```powershell
node --check public/script.js
node --check public/chat.js
node --check public/care.js
node tests/care.test.js
.\.venv\Scripts\python.exe -B -m pip check
git diff --check
```

Tests cover all 23 topic areas, priority independence, audited emergency failures,
negation, ambiguity, history, supported variants, multiple symptoms, descriptors,
unknown input, consistent emergency output, form validation, routes, template
escaping and static assets. See [verification and manual checks](docs/phase1-verification.md).

## Medical references and limitations

Read [medical safety policy and references](docs/medical-safety.md) for the source
mapping, deliberate conservative departures from guidance, all 23 pattern reviews,
known language limitations and required professional review.

This finite ruleset can both miss emergencies and over-escalate harmless/historical
descriptions. Negation, time, subject attribution, severity and medical context are
only partially understood. General questions may trigger precautionary responses.
No reliable pediatric, pregnancy/postpartum, comorbidity or vital-sign assessment exists.
The secondary form starts fresh each time. Chat retains limited context within a thread.

## Phase boundary

Authentication, distributed security, PostgreSQL/Supabase, saved history,
verified live integrations and clinical review remain later work.
The application is not ready for real patient information or public clinical use.
