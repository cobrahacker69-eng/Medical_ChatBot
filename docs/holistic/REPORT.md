# MedInsight AI · Whole-site review

The baseline is fcbaab99496be32ada912c9129007cfbb8121b5f. This is a local visual review candidate. Manual approval is pending.

## Page and workflow inventory

The links compare the same route on desktop before and after and include the final phone view. Both themes at both sizes are in [before](before/) and [final](final/). Chromium used disposable synthetic identities. The saved-data pages were exercised only in an isolated fixture.

| Page and route | Design and behavior | Baseline | Desktop | Phone |
|---|---|---|---|---|
| /sign-in | Landing, sign-in and guest entry · retained clinician composition, updated login, Google action and tour examples | [original](before/sign-in1280-light.png) | [light](final/sign-in1280-light.png) · [dark](final/sign-in1280-dark.png) | [dark](final/sign-in390-dark.png) |
| /register | Registration · security illustration, names and password fields, notice consent | [original](before/register1280-light.png) | [light](final/register1280-light.png) · [dark](final/register1280-dark.png) | [dark](final/register390-dark.png) |
| /verify | Email verification · inbox artwork, numeric code and paste support, existing countdown | [original](before/verify1280-light.png) | [light](final/verify1280-light.png) · [dark](final/verify1280-dark.png) | [dark](final/verify390-dark.png) |
| /forgot | Recovery request · focused email form and code path | [original](before/forgot1280-light.png) | [light](final/forgot1280-light.png) · [dark](final/forgot1280-dark.png) | [dark](final/forgot390-dark.png) |
| /reset | Password reset · shared security form and validation | [original](before/reset1280-light.png) | [light](final/reset1280-light.png) · [dark](final/reset1280-dark.png) | [dark](final/reset390-dark.png) |
| /dashboard | Dashboard · compact rail, bottom account link, welcome and conversation spacing | [original](before/dashboard1280-light.png) | [light](final/dashboard1280-light.png) · [dark](final/dashboard1280-dark.png) | [dark](final/dashboard390-dark.png) |
| / | Assistant · compact suggestions, composer focus, pending state, source and copy buttons | [original](before/chat1280-light.png) | [light](final/chat1280-light.png) · [dark](final/chat1280-dark.png) | [dark](final/chat390-dark.png) |
| /assessment | Symptom checker · shortcut search, editable duration and severity phrases and optional read-back | [original](before/assessment1280-light.png) | [light](final/assessment1280-light.png) · [dark](final/assessment1280-dark.png) | [dark](final/assessment390-dark.png) |
| /care | Find care · area, opt-in location, facility selector, sorting, result search and selection | [original](before/care1280-light.png) | [light](final/care1280-light.png) · [dark](final/care1280-dark.png) | [dark](final/care390-dark.png) |
| /emergency | Emergency Centre · immediate public call link, warning signs and operator guidance | [original](before/emergency1280-light.png) | [light](final/emergency1280-light.png) · [dark](final/emergency1280-dark.png) | [dark](final/emergency390-dark.png) |
| /reports | Reports · inventory, drop zone, filename, upload date and format filters | [original](before/reports1280-light.png) | [light](final/reports1280-light.png) · [dark](final/reports1280-dark.png) | [dark](final/reports390-dark.png) |
| /settings | Settings · section links, appearance previews, accessibility, consent, data management, sign-out | [original](before/settings1280-light.png) | [light](final/settings1280-light.png) · [dark](final/settings1280-dark.png) | [dark](final/settings390-dark.png) |
| /account | Profile and consent · identity card, privacy decisions, saving and feedback | [original](before/account1280-light.png) | [light](final/account1280-light.png) · [dark](final/account1280-dark.png) | [dark](final/account390-dark.png) |
| /change-password | Security · email code action and provider-specific route | [original](before/change-password1280-light.png) | [light](final/change-password1280-light.png) · [dark](final/change-password1280-dark.png) | [dark](final/change-password390-dark.png) |

- /notice, /resend → /verify, /recovered, /auth/callback without a code and a [missing page](final/missing-test-page.png) received additional 320 and 1280 px checks. Where there is no switch, the harness applied the theme class for layout review. /auth/google, /auth/return-token, /guest and /logout are handoffs or actions. Existing authentication and expiry checks remain authoritative.
- /preferences reuses the guest settings surface. The command finder, temporary history, data-use dialog and destructive-action confirmations retain native disclosure and dialog behavior. [Mobile navigation](final/drawer.png). No hosted permission changes.
- POST /analyze renders [results](final/results.png) or the validation state. Shortcuts only change the visible input. Review never gates emergency screening. HTML 400, 413 and 415 use assessment errors. Browser 403, 429 and 404 use a recovery view with original statuses. Only the missing-page case was visually exercised among the new standalone error states.
- [Facility details](final/locations.png) are in /care. The coordinate plot is a normalized north-up overview with independently scaled axes, overlapping points possible. Directions use external OpenStreetMap links. No street tiles, inferred specialties, travel times or availability. No real calls or provider navigation.
- Within /reports, [source review](checks/screens/lab-1280-false.png) and [mobile corrections](checks/screens/lab-390-true.png) retain candidate warnings, acknowledgement, correction and rejection. Magenta rectangles are test masks. Wide screens place source inspection beside extracted text. [Education](checks/screens/guide-mobile.png), [comparison](checks/screens/compare-1280.png) and [phone comparison](checks/screens/compare-390.png) use the existing eligibility rules. Arrows, Home and End move between points. Dates are local to the comparison. No diagnostic interpretation.
- [Health profile](checks/screens/health-1280-light.png) /health, [history](checks/screens/library-1280-dark.png) /library and [timeline](checks/screens/timeline-390-light.png) /timeline use grouped records, consent-aware actions, expanded forms and distinct empty states. /manage handles confirmations, retention, deletion and eligible exports. The account launcher keeps permanent medical storage disabled.

## Implementation

Flask, Jinja, native CSS, SVG and browser JavaScript. No library installed. The shared studio styles cover typography, fields, search, dates, switches, buttons, selected states, warnings, progress, cards, dialogs, tables and empty states. Existing live status regions keep feedback next to actions. No unrelated sliders or global toast layer. The existing local clinician photograph and guide SVG remain. No new external assets.

Design studies included [Anime.js timing](https://animejs.com/), [Motion gestures](https://motion.dev/), [Kokonut UI controls](https://kokonutui.com/), [Bklit charts](https://bklit.com/) and [Manus hierarchy](https://manus.im/). No code or proprietary artwork imported. Local pointer effects remain restricted to eligible fine pointers. The security illustration and pending chat feedback respect system and application reduced motion. No interaction telemetry.

## Verification

- Python unittest discovery passed 433/433 in 57.852 seconds after updating the exact versioned assessment script assertion. Node care denial test and JS syntax checks passed.
- [Browser log](final/review.json) covers 14 routes × eight widths (320, 375, 390, 768, 1024, 1280, 1440, 1920) × two themes. Zero reported horizontal overflow, script errors or contrast probe warnings. 56 background stability checks. Keyboard finder, focus restoration, optional symptom review, care filtering, settings navigation, appearance persistence, reduced motion, account edit, chat and logout passed.
- [Live public test](final/live.json) checked the account-enabled server with external calls blocked, including duplicate Google submissions and retry after two intercepted errors. No fresh OAuth, real email, OTP or recovery completion.
- [Guest](checks/standard.json) and [member](checks/member.json) replays covered 20 and 80 configurations. Disposable PostgreSQL exercised consent withdrawal, failure, deletion, isolation, export, stale revisions and session boundaries.
- [Intake](checks/standard-intake.json), [reader](checks/reader.json) and [expiry](checks/expire-reader.json) exercised invalid files, drag-and-drop, cancellation, source controls, filters and keyboard chart navigation. One intake replay timed out during concurrent work and passed on its own. A repeated member run timed out waiting for the emergency reply. The final replay waited for page load and an enabled Send control before Enter, then passed the original reply and report checks. The precise cause of the intermittent timeout remains unconfirmed.

## Performance and limits

| Local Chromium observation | Before | After |
|---|---:|---:|
| Median route load | 375 ms | 207.5 ms |
| Median theme change including layout | 2.65 ms | 2.95 ms |
| Maximum sampled load layout shift | 0.00083 | 0.00527 |
| Automated title filter | 38 ms | 18 ms |
| Browser task time for two hovers | 63 ms | 75 ms |
| Phone scroll frame gap median | 16 ms | 17 ms |
| Changed JS, uncompressed bytes | 46,694 | 51,682 |
| Studio CSS, uncompressed bytes | 24,065 | 44,095 |
| Reader preview median | 1,065 ms | 1,041 ms |

[Baseline sweep](before/review.json) and [prior interaction measurements](../phase6x1/final/review.json). Filter, hover, phone and [reader preview](../phase6x1/checks/reader.json) baselines come from the previous checkpoint. Load beat the previous 230 ms reference in this run. Timings varied with system contention. The final source split and archive CSS were checked separately after timing. Static bytes reflect the final files.

No claim of exhaustive control coverage, physical-device testing, screen-reader certification, universal flash prevention or clinical readiness. Chat retry is available. There is no reliable server-side cancellation for an already dispatched chat. Document cancellation follows the existing worker contract. Prior OCR, worker isolation, single-process storage, dependency and upstream TLS limitations remain. Client TLS, RLS, source review and consent protections were preserved. No deployment, remote synchronization or Phase 7.
