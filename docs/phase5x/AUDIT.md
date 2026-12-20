# Phase 5X verification report

The local build is ready for manual acceptance at [MedInsight on port 5000](http://127.0.0.1:5000/sign-in). Use the same host throughout Google sign-in. The development server is bound to loopback with debugging disabled. Work remains local on feature/medicare-upgrade, based on 272430d. No hosted migration, release, paid activation or Phase 6 work occurred.

## Authentication evidence

| Workflow | Fresh evidence | Result |
|---|---|---|
| Google | After the final restart, operator reported successful Google login, dashboard refresh and logout. Redacted Flask trace showed the authorization start, Google exchange and identity check with HTTP 200, two dashboard GETs with 200, Supabase logout 204 and local logout redirect 302. | Passed with a real operator session |
| Email signup and OTP | Operator confirmed receipt and verification. Redacted provider trace showed signup 200, confirmation timestamp present, verification 200 and identity 200. | Passed |
| Email account lifecycle | Operator confirmed dashboard access, persistence, password change, recovery and sign-out. | Passed by operator report |
| Account editing | Live profile POST redirected to settings. Disposable browser changed a synthetic name, reloaded and asserted the saved value. | Live redirect plus isolated persistence check |
| Resend | Server tests rejected early resend and exercised signup and recovery paths after cooldown. Browser clocks measured 59.968 and 60.467 seconds. Failed resends retain the original expiry. | Timer and request handling passed. Separate inbox receipt for resend was not established. |
| Provider failures | Rejected recovery requests no longer advance. Recipient restrictions, disabled provider, timeout and quota failures have distinct handling. Duplicate protection retained. | Transport and route tests passed |

The earlier missing message has no confirmed historical cause. Provider-side logs, SMTP configuration and hosted template bodies were unavailable. No mail configuration was changed. See [email diagnostics and optional SMTP setup](EMAIL.md). Later successful delivery is evidence for the tested account only. No personal identifiers, credentials or one-time codes were captured in this report. Code field screenshots use an unsent visual sample.

## Backend

The original explicit GuestOnly launch and opt-in profile loading explained the guest-only behavior. Normal launch now reuses the encrypted account profile. The final restart used Accounts and Google explicitly. The app registered 31 routes. The independent Auth settings request confirmed Google, email, signup and required confirmation. Two restricted PostgreSQL transactions passed grants and row-level security checks with client TLS. The upstream database session did not report SSL through pg_stat_ssl. Its transport remains an operator review item. The optional preference column was absent on the hosted database. No migration was attempted.

The local knowledge source and response engine were available. External AI was disabled. The Bengaluru directory loaded 1,837 entries. Permanent conversation storage and health memory remained disabled in the running application. Only disposable local fixtures exercised those functions.

## Functionality matrix

[Grouped control inventory](CONTROLS.md) lists observed controls. The matrix records actions and evidence separately. Repeated controls share entries. External destinations were inspected without placing calls or sending information to outside services.

| Page | Control and expected behavior | Observed result |
|---|---|---|
| Welcome and tour | Header anchors, example reply, FAQ, guest access, account links | All in-page destinations resolved. Nine disclosures opened and closed. Guest entry and return passed. |
| Access | Password reveal and hide, mismatched confirmation, terms checkbox, Google cancellation, recovery and verification | Buttons toggled input type, confirmation mismatch blocked, cancellation removed callback parameters. Both code fields passed width checks in both themes. |
| Sidebar | Open, close, Escape, active page, chat, assessment, care, emergency, preferences, privacy, profile and sign-in | Navigation worked, including returning to chat without losing an unsent draft. Privacy dialog closed by button and Escape. |
| Standard dashboard | Open chat, resume, four destination cards, reports, AI choices, account settings | Storage-disabled fixture verified all destinations, saved opt-outs and restored emergency chat. No new saved chat control. Live dashboard access confirmed independently. |
| Chat | All four suggestions, typed Send, Enter, newline, reply choice, references, copy feedback, retry, new chat, reopen, rename and delete | Actual Flask replies rendered. Follow-up stayed on topic. Dropped chat request retried without duplicate user bubble. Clipboard contents were not read. Blocked storage still allowed temporary replies. |
| Educational retrieval | Ask about kidney stone causes, then symptoms | Original passage covered passage of stones. Focused selection now uses an existing reviewed note when local text misses the requested focus. Browser verified distinct cause and symptom content plus a reference. External AI stayed off. |
| Assessment and results | Every chip, preset and expanded sample, submit, analyze another case | All selections populated the expected input. Real assessment rendered and navigation back worked. |
| Emergency | Emergency card, header, chat escalation, restore, emergency report, sign-out access | Priority guidance restored after navigation. Emergency page remained reachable with cleared cookies. Dial destination checked without calling. |
| Find Care | Bengaluru, 560001, category, manual search, name sort, restore directory order, device permission, 5 km radius, distance, directions | Ten hospital listings for each manual query. Device simulation returned clinics and straight-line distances. Denial offered manual search. HTTPS directions checked. No live availability claimed. |
| Reports | Empty state, populated emergency report, resume, emergency link | Empty state led to chat, full report restored its conversation and emergency link resolved. |
| Settings | Theme, larger text, contrast, motion, data-use dialog and account links | Toggles updated immediately. Theme survived navigation. When local storage was blocked, changing one display setting preserved the others within the document. |
| Synthetic dashboard | History, health, timeline, settings, six shortcuts, saved and temporary chat, resume | Passed under disposable authentication and PostgreSQL. Screens marked standard-dashboard represent the running feature set. |
| Synthetic library | Create, restore, retry, rename, search, deletion cancel and confirmation | Lost-response retry preserved two exchanges. Rename search matched. Deletion removed the saved row. |
| Synthetic health | Save preferences, expand record groups, enter and delete data, cancel and confirm dialogs | Preference persisted through refresh. Each available group accepted synthetic entries. Isolation, editing, withdrawal and purge tested at database level. |
| Synthetic timeline | Filter by date, show all, expand historical guidance, open conversation | Empty date result and return to saved conversation passed. Pagination was conditional on record count. |
| Synthetic consent and export | Withdraw and regrant history, cancel destructive actions, download export | Confirmations and download passed. Test export deleted. Full purging and ownership denial verified in disposable database. |

## Regression results

- Python discovery passed 337 tests. The separately repeated 124 safety, assessment, chat, unified and regression tests are a subset. Medical benchmark expectations were unchanged.
- Node care permission test passed. Both isolated PostgreSQL suites passed. They exercised restricted access, account isolation, rollback, refresh, restart, concurrent updates, duplicate handling, consent combinations and no durable health records in standard mode.
- Browser evidence includes [guest](guest.json), [access](auth.json), [standard account](standard.json), [synthetic member](member.json), [navigation](navigation.json), [chat](focus.json), [failures](controls.json), [cooldown](cooldown.json), [code fields](digits.json), [workflow matrix](flows.json) and [persistence layouts](persistence-widths.json).
- Inspected light and dark pages at 320, 390, 768, 1280 and 1600 px through browser checks. Side-by-side visual review covered the main pages and mobile samples. Contrast sampling and visual review do not constitute accessibility certification.
- Negative cases intentionally produced a 422 for unmapped postal code 000000, an aborted chat request, a simulated 503 from care, and 403 after cookie loss, with associated Chromium console errors. The empty directory response was injected. A separate database failure test showed the unavailable state. No unexpected script exceptions were recorded in the passing runs.

## Visual evidence

The [before folder](screens/before-refinement/) contains available captures from the beginning of this refinement pass. It is not a reconstruction of the original failed release.

| Before | After |
|---|---|
| [Care directory](screens/before-refinement/nearby-1280-light.png) | [Responsive grid](screens/nearby-1280-light.png) |
| [Dark chat](screens/before-refinement/focused-390-dark.png) | [Revised controls](screens/focused-390-dark.png) |
| [Assessment result](screens/before-refinement/result-1280-dark.png) | [Revised heading](screens/result-1280-dark.png) |

Additional paired views include [standard dashboard and settings](screens/review-standard-dashboard.png), [chat](screens/review-nearby.png), [health and reports](screens/review-health.png), [email code fields](screens/review-verify-sample.png), [tour](screens/review-about.png) and [account forms](screens/review-library.png).

## Reproduction

Run the project virtual environment's Python with -B -m unittest discover -s tests -t . and run node --test tests/care.test.js. The disposable suites use -B -m tests.isolated_postgres and -B -m tests.workspace_pg --browser --phase5x. For live local checks run node docs/phase5x/browser.cjs http://127.0.0.1:5000 guest. Other non-member modes include auth, focus, controls, navigation, cooldown, digits and flows. Allow the rolling POST limit to reset between batches. Use standard and member only through the isolated fixture runner.

## Local checkpoint scope

Technical verification is accepted for a local checkpoint only. Final product acceptance requires manual website review. The application is a local educational prototype without clinical validation. Local references are limited and directory listings do not confirm availability. External AI and permanent medical storage remain disabled. Browser interactions with simulated outages, synthetic locations and disposable database records do not establish live external availability. The original missing email, provider-side SMTP settings, upstream database transport and missing optional preference column remain documented above. No deployment or remote synchronization is authorized by this checkpoint.
