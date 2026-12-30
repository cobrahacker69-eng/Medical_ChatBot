# MedInsight AI · Phase 6X.1

The four supplied references informed the emerald workspace, dark conversational layout, warm photography and analytical report view. The dashboard now groups a welcome illustration, current conversations and direct care and document actions. The sign-in page pairs an editorial introduction with a clinician portrait and expandable examples. Chat has an animated pulse, a latest-message shortcut and a direct path to Reports. Reports separates session counts from reviewed measurements. Only selected, dated entries with matching names and units populate the plot. Dashes show gaps between points. They do not represent intermediate measurements.

| Screen | Original at fa8f219 | Desktop | Phone |
|---|---|---|---|
| dashboard | [before](before/dashboard1280-light.png) | [light](final/dashboard1280-light.png) · [dark](final/dashboard1280-dark.png) | [light](final/dashboard390-light.png) · [dark](final/dashboard390-dark.png) |
| sign-in | [before](before/sign-in1280-light.png) | [light](final/sign-in1280-light.png) · [dark](final/sign-in1280-dark.png) | [light](final/sign-in390-light.png) · [dark](final/sign-in390-dark.png) |
| chat | [before](before/chat1280-light.png) | [light](final/chat1280-light.png) · [dark](final/chat1280-dark.png) | [light](final/chat390-light.png) · [dark](final/chat390-dark.png) |
| reports | [before](before/reports1280-light.png) | [light](final/reports1280-light.png) · [dark](final/reports1280-dark.png) | [light](final/reports390-light.png) · [dark](final/reports390-dark.png) |
| settings | [before](before/settings1280-light.png) | [light](final/settings1280-light.png) · [dark](final/settings1280-dark.png) | [light](final/settings390-light.png) · [dark](final/settings390-dark.png) |
| care | [before](before/care1280-light.png) | [light](final/care1280-light.png) · [dark](final/care1280-dark.png) | [light](final/care390-light.png) · [dark](final/care390-dark.png) |
| emergency | [before](before/emergency1280-light.png) | [light](final/emergency1280-light.png) · [dark](final/emergency1280-dark.png) | [light](final/emergency390-light.png) · [dark](final/emergency390-dark.png) |

See also the [live login card](final/form-390-dark.png) and [synthetic comparison](checks/screens/compare-1280.png).

## Design and implementation

Original CSS, SVG and browser JavaScript on Flask/Jinja. No new runtime library. Fine pointers drive local highlights and small transforms through requestAnimationFrame. IntersectionObserver limits active targets. Reduced motion, page visibility and page lifecycle changes turn effects off. No input telemetry. The page finder uses authorized navigation links. Segmented appearance controls enhance the existing select. Theme changes apply at the root without navigation.

Research only included stagger timing in [Anime.js](https://github.com/juliangarnier/anime), gestures in [Motion](https://github.com/motiondivision/motion), assistant controls in [Kokonut UI](https://github.com/kokonut-labs/kokonutui) and charts in [Bklit](https://bklit.com/) (MIT open offerings). [Manus](https://manus.im/terms) informed hierarchy only. No proprietary components or reference artwork copied. The original guide SVG is bundled locally. The [clinician photograph](https://images.pexels.com/photos/5215024/pexels-photo-5215024.jpeg?auto=compress&cs=tinysrgb&w=900) is illustrative stock under the [Pexels license](https://www.pexels.com/license/), with no endorsement implied.

## Measurements and verification

[Before](before/review.json) and [after](final/review.json) use the same 14 routes across seven widths and two themes in local Chromium. Median page load across routes fell from 422.5 to 230 ms, still 46 ms above the earlier 184 ms reference. Machine load varied. Theme change median was 2.50 then 2.45 ms, p95 6.5 then 7.5 ms. All 56 repeated switches held the expected background across two frames. No horizontal overflow or recorded script errors across 196 final configurations. This does not measure every pixel or physical display.

Final phone scroll sample had 135,186 encoded resource bytes, 16 ms median frame spacing and 20 ms maximum. Highest observed load layout shift was 0.00551. Two automated hovers consumed 63 ms of browser task time combined. The filter interaction took 38 ms including automation. These samples are local observations only.

- Python regression suite passed 433/433 in 126.701 s. Entry, account and app subset passed 63/63 again. Care denial test and changed JS syntax checks passed.
- Keyboard search, motion preferences, appearance persistence, profile edit, navigation and filters ran against synthetic fixtures. [Public checks](checks/standard.json) covered 20 layouts and [member checks](checks/member.json) covered 80. Earlier replay timeouts involved old dashboard selectors and waiting for an emergency reply. The successful run targeted the conversation list and preserved the emergency assertion.
- [Live sign-in](final/live.json) tested theme persistence, Google duplicate suppression, two intercepted 503s with retry, registration notice and the fictional report example. No real OAuth or email exchange. Disposable PostgreSQL exercised consent, isolation and withdrawal. Hosted access rules, TLS and authentication code are unchanged.
- [Reader evidence](checks/reader.json) covers synthetic uploads, mandatory source checks and keyboard comparison. See [expiry](checks/expire-reader.json). OCR reliability limits, temporary single-process storage and incomplete OS worker isolation remain. No automatic interpretation, permanent medical storage or external document processing.

Visual acceptance remains with the user. Physical devices, other browser engines, assistive technology and hosted provider availability remain outside this local run.
