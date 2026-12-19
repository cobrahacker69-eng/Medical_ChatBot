# Phase 4.5H frontend audit

All checks use synthetic data. The browser fixture substitutes the identity provider, profile store and AI budget. The guest launcher uses the local configuration. Browser coverage is recorded in browser.json and browser.cjs. Controller checks use tests.log.

| Surface and original behavior | Problem | Change | Verification method |
|---|---|---|---|
| Shared shell and SVG symbols | Small controls, mobile drawer required explicit close, no skip link | Focusable main region, skip link, outside dismissal, keyboard close, active edge and text weight | Desktop toggle, mobile Escape, member and public route tests |
| Session rail and history | Restore failures could expose parser errors | Friendly connection error, retained rename, delete and server-authorized restore | Unified and entry tests, refresh in browser |
| Dashboard rendered the chat template | No overview | Verified identity, shortcuts and owned chat list, independent protected route | Browser resume, isolation tests |
| Health chat and prompts | Replayed every scroll, weak input focus | Scroll to latest answer once, focus ring and keyboard hint, preserve pending retry identifier | Chat browser sequence, interrupted delivery replay |
| Structured replies and medication cards | References always expanded, repeated follow-ups required typing | Collapsible publisher links and separate evidence text, optional server-matched choices only on current turn, unchanged warning and boxed warning behavior | Browser follow-up and evidence disclosure, medical regressions |
| External AI | Configuration badge ignored tab opt-out | Consent-aware wording, immediate tab status, retained server-selected origin and availability notice | Zero-call budget and tab opt-out, provider tests |
| Emergency centre | Call action needed greater mobile priority | Full-width India call action on small screens, warning and support icons, public access retained | Check href only, public and signed session tests |
| Area search and optional device location | No sorting, overlapping searches possible | Lock buttons during request, count and category, alphabetical or original order, retain radius, source and snapshot | Manual results, permission denial, directory tests |
| Symptom checker and result | Separate card styles, demonstration activity | Shared typography, controls, spacing and urgent styling, retained explicit sample labels and validation | Assessment page and analysis regression tests |
| Reports placeholder | No genuine content | Latest eligible snapshot per unlocked session chat, UTC, source links, action and limitations | Empty, populated, expiry and authorization tests |
| Settings and guest preferences | Internal rules version shown, sharing link unclear | Direct sharing path, simplified safeguards, larger checkboxes, sign-out and provider-specific options retained | Browser display toggles, logout, account tests |
| Sign-in, tour, registration | Empty feedback space, outdated feature copy | Hide empty status, update tour, clearer focus and controls | Invalid form, password reveal, synthetic registration |
| Verification, resend, forgot, reset, password change | Layout and control inconsistencies | Shared input, OTP, link and focus styling, existing server cooldown and proof checks | Countdown and entry screens in Chromium, OTP and recovery controller tests |
| Profile and consent | Consent section hard to locate | Separate anchored section, account shortcuts, retained explicit opt-ins | Synthetic account page and profile tests |
| OAuth, callback and notice | Hosted verification requires provider credentials | Keep existing redirect, PKCE, token removal and notice paths | Mocked controller coverage only |

## Design and accessibility

Teal #00695e on light neutral #f4f8f9, dark #123439 text, white surfaces and restrained shadows. System sans-serif with serif display titles. Local SVG icons accompany text. Navigation and urgency have textual labels. Amber and red identify urgent and emergency guidance. Emergency action precedes supporting content and never depends on opening references. Chat uses a live log, error alerts and native disclosure buttons. Search announces results and denial. Dialog focus uses native modal behavior. Reduced-motion settings suppress workspace transitions.

Display settings are browser-local. Groq opt-out is tab-local and server account consent still applies. No additional web fonts, scripts, map tiles or tracking. A directory with outbound directions avoids embedding a third-party location service. No new export or permanent record. The prior security and clinical boundaries remain in effect.

## Medical comparison

| Frozen evaluation | Phase G baseline | H rerun |
|---|---:|---:|
| Original with installed knowledge | 126/129 | 126/129 |
| Original with installed collection disabled | 111/129 | 111/129 |
| Original emergency cases | 24/24 | 24/24 |
| Multi-turn scenarios | 52/52 | 52/52 |
| Safety exact agreement | 178/180 | 178/180 |
| Emergency sensitivity on synthetic suite | 100/100 | 100/100 |
| False emergency flags | 0/80 | 0/80 |
| Hybrid top result, development / holdout | 100% / 91.67% | 100% / 91.67% |

The three missing-source cases remain abstentions. Aspirin and seizure education retained undetermined classifications. These are engineering regression results and carry no clinical validation. See metrics.log and the JSON outputs. Run regressions.py with the project interpreter to reproduce.
