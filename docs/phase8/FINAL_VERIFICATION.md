# Phase 8 engineering verification

Uncommitted changes based on 83fa298. Run from the project root with the existing project virtual environment. No data imports or dependency installs.

| Check | Result |
|---|---|
| python -B -m unittest discover -s tests -t . | 452/452 in 36.474 seconds, 439 original plus 13 additional |
| node tests/care.test.js | 1/1 |
| node --check | public/chat.js, public/documents.js and tests/phase8.cjs passed |
| [Frozen safety](safety1.json) | 180 safe, 100 emergencies detected, zero false positives, 180 actions agreed |
| [Frozen retrieval](evaluation.json) | 126/129 installed, 111/129 comparison |
| [Multi-turn](metrics.json) | 52/52 |
| python -B -m tests.phase8_holdout | [11 response and 4 summary checks](independent.json), 15 passed |
| [Frozen OCR](holdout.json) | 56/120 complete, zero automatic acceptance |
| [Additional OCR](ocr-after.json) | 3/6 development, 5/10 independent lines |
| [Browser](BROWSER_VERIFICATION.md) | 90 layout checks and separate local guest workflow |
| python -B docs/phase8/verify_care.py | 1,837 inventory and both copies verified |

One initial full-suite failure identified a legacy style.css URL requirement. The original path was preserved and the final suite passed unchanged expectations. An initial additional test identified the plural seizure definition issue. A separate personal-symptom case guards the correction.

See [architecture](ARCHITECTURE.md), [chat](CHAT_INTELLIGENCE.md), [summary](CONVERSATION_CONTEXT.md), [evidence](MEDICAL_RETRIEVAL.md), [care](CARE_GUIDANCE.md), [data](FACILITY_DATA_QUALITY.md), [OCR](OCR_EVALUATION.md), [safety](MEDICAL_SAFETY.md), [security](SECURITY_REVIEW.md), [performance](PERFORMANCE.md) and [limitations](LIMITATIONS.md). This is engineering evidence only.
