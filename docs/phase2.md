# Phase 2.1 architecture

[Free service configuration and tests](free-development.md)

Use synthetic descriptions only. Run the [local setup](../README.md) from the repository root. No credentials are necessary for the default experience. Leave the Flask development server on 127.0.0.1. Use a modern browser with Web Crypto and Fetch.

## How a message becomes a reply

1. Flask serves `templates/chat.html` with a random CSRF token. JavaScript uses a random thread ID and message ID. Enter sends, Shift+Enter adds a line. New chat posts to `/api/reset`. Retry resends the same ID.
2. `local_demo.py` rejects non-loopback requests, selected forwarding headers and hosted Vercel execution. Flask restricts host names. POSTs require a CSRF token and same-origin checks when Origin is present. The response policy restricts scripts and styles to this origin and sets no-store. The secondary form includes a hidden CSRF field.
3. `POST /api/chat` expects JSON with exactly `conversation`, `id`, `turn` (zero-based) and `message`. The thread key combines the session nonce with the conversation ID. The signed, HTTP-only, SameSite Strict cookie contains just the nonce. No health text, transcripts or provider keys belong in cookies or local storage. User messages do appear in the browser DOM.
4. `chat.py` checks length, type and order. It locks one thread during processing. A duplicate of the last successful request reuses its reply. Out-of-order, busy, expired and full threads fail explicitly. Refresh opens a new thread. Old ones expire after 20 idle minutes and are removed on subsequent chat requests or server exit. This is lazy cleanup, not guaranteed erasure at a deadline.
5. `conversation.advance` interprets short numeric answers in context. Phase 1 processes this turn alone and the whole conversation. The highest level reached is retained. Emergency and urgent paths finish before search or model calls. New chat resets all context including prior warnings. A failed, over-limit or rejected submission has no reliable safety assessment.
6. The state includes previous messages, current topic, intent, recognized, absent and historical concepts from the assessment, selected descriptors, questions asked, shared notes and the urgency floor. English rules recognize some age groups, pregnancy wording, onset, duration, severity, changes, medicines and history. “I was diagnosed with…” is treated as a reported diagnosis. No verification occurs. A focused answer like “symptoms?” can reuse the previous topic.
7. The local NLM vocabulary in topic-index.json supplies approved search terms. Groq may propose a vocabulary term for an unresolved educational question. Only a catalog match may reach MedlinePlus. User messages never reach the medical search endpoint.
8. Free services return attributed excerpts. Groq sees eligible synthetic text, structured details and evidence. It composes an extractive response and can write a constrained follow-up. Only exact source passages and permitted question keys pass validation. Clinical urgency stays local. No arbitrary generated medical prose is displayed.
9. The care API matches city and postcode tags or coordinates against a local GeoJSON file. Only clicking directions opens an external site.

## Provisional categories

| Display | Meaning in this demo |
| --- | --- |
| Emergency | Contact local emergency services now. Further chat cannot lower this level. |
| Urgent | Prompt professional assessment, with separate crisis and maternity wording where matched. |
| Medical consultation | A Phase 1 pattern or historical concern calls for professional review. |
| General health information | Recognized educational topic without a higher established assessment. This conveys no safety assurance. |
| Undetermined | Insufficient context. Clarify and seek professional help if concerned. |

See [medical safety and references](medical-safety.md). The system can combine separate episodes, hypothetical examples and symptoms from different people. It misses unsupported phrasings and may escalate ordinary educational questions. An answer to a follow-up may be misattributed. Ages and medications are incomplete context, not clinical risk adjustments. An exact title match does not establish clinical relevance. Sentence extraction can omit essential neighboring context. All safety rules, source associations, excerpts, follow-ups and UI guidance require professional review. The software tests establish behavior only.

## Configuration

See [free development](free-development.md). The legacy paid adapters are disconnected.

### Boundaries and verification

- Maximum 64 KiB request, 1,000 characters per message, 16 user turns and about 3,800 characters per thread including expanded shorthand. Up to 64 active threads, 40 POSTs per minute across the process. Chat and form limits differ.
- Fixed HTTPS hosts, bounded reads and socket timeouts. MedlinePlus may retry once on 502 to 504. No AI retry. See the free development guide for budgets.
- No persistent chat database or application body logging. Local software, browser history, server access logs, provider systems, URLs and diagnostics can still disclose information. Never put medical text in a URL. The app does not detect all identifying information.
- Run the [Python and Node tests](../README.md). Provider tests replace remote services with synthetic fixtures. The care test uses a browser permission stub. No real patients, paid requests or actual location are required.
- Manually try “I have a cough and fever”, “two days”, “4”, “worse” and “now chest pain”. Confirm immediate action with no evidence or question. Try “I’m fine” and confirm escalation remains. Start a new chat, try “Explain migraine” followed by “causes”. Inspect attribution, copy, mobile navigation, Enter, Shift+Enter and the disabled care panel. Visit /assessment, /emergency, /reports and /settings.
- Check the source labels and the Groq status using the free verification steps.

Before production, add identity and authorization, reliable distributed limits and expiring storage, protected secrets, TLS, abuse controls, audited privacy and retention, applicable regulatory review, licensed evidence management, clinical governance, monitored evaluation, accessibility and human escalation procedures. Standard HTTPS adapters can run in Flask on serverless infrastructure, but process memory, random keys and local-only access make this version unsuitable for Vercel or any public deployment.
