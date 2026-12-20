# MedInsight Phase 5 local verification

Use synthetic examples only. [Progress and resume point](PROGRESS.md). Run from the locked repository root.

| Stage | Implemented and checked locally |
| --- | --- |
| A | Architecture, privacy boundaries and 330-test baseline |
| B | PostgreSQL History extension, revision checks, atomic pairs, bounded restoration, duplicate rejection, neutral titles, literal title search, ten results per page and last-message order |
| C | Two new independent timestamped decisions under synthetic-5. Existing external AI choice stays separate. Session-only default. Withdrawal and deletion tested |
| D | Saved and temporary modes, grouped history, active selection, retry and recovery through the existing structured medical renderer |
| E | Member dashboard, real recents and status, care, emergency and reports navigation |
| F | Explicit profile, age band, preferences, allergies, conditions and medication fields, uncertainty, correction and purge |
| G | Historical summary, recorded urgency and follow-up, date and conversation filters. Reuses assistant records |
| H | Account links, appearance, permissions, confirmation dialogs, private NDJSON export and live-row deletion |
| I | Disposable PostgreSQL 19, migration through 003, separate synthetic grants, two identities, route rejection and restricted runtime |
| J | Current complaint versus archived context and opt-in local exact name comparisons. No profile data added to provider requests or reply snapshots |
| K | Responsive shell, dark mode, display preferences, compact navigation and bounded queries |
| L | Unit, database, medical replay and Chromium evidence below |

## Boundaries and limitations

Normal Flask operation cannot activate saved mode. The test app must have TESTING set, an explicit synthetic engine binding identical to its account engine, loopback PostgreSQL and a verified identity. No browser flag or environment switch activates this. The test harness uses a synthetic identity provider, a restricted application role and a disposable TLS cluster. The administrator creates test users and migrates only. Never point these tests at a real service. Review SQL and role access independently before any future activation. The new policy is owner-scoped. Purpose checks are in the application and direct runtime SQL remains a trusted boundary.

A new saved conversation is always explicit. Temporary and guest records never import. Profile locking serializes consent and writes. Inference runs outside transactions. An interrupted response can be retried with the same ID and revision. Concurrent requests may perform redundant inference before the revision check. A full page reload recovers committed messages, not unsent drafts. The 16-turn and 3,800-character chat bounds remain. Listing and timeline use bounded offset pagination, with a maximum offset of 10,000. Search covers titles. Individual profile groups hold up to 25 entries. Export caps output at 16 MB and excludes credentials, ephemeral chats and internal state.

Withdrawal purges relevant live rows while decision history remains. Clear without withdrawal keeps permissions. Account deletion is an operator request requiring verification and deletion of the corresponding Auth identity. The linked profile cascades to owned records. No automated deletion request delivery or backup erasure guarantee. Backup retention, external provider retention, incident handling, data residency and operator workflow need review. No automatic memory extraction, emergency contact store, report upload, diagnosis, medication adjustment or validated personalization. Matching shows dates and uncertainty, never infers which conflicting report is correct. Browser tabs can display stale content until refreshed. Do not use for patient care.

## Reproduction and evidence

Use the project virtual environment and the existing isolated PostgreSQL prerequisites. Browser checks used playwright-core 1.66.1 installed under .venv/browser and the local Chromium 1259 executable. The harness starts and stops a separate ephemeral synthetic server.

- Run python -m unittest discover -s tests. 334 passed including all 330 original tests and four fast Phase 5 checks.
- Run python -m tests.isolated_postgres. Original restricted-role checks passed including pool isolation, rollback, concurrency, restart, cascade, simulated AI consent and no durable records in normal mode.
- Run python -m tests.workspace_pg --browser. Exercises repository and API paths including consent version and purge, ownership, export isolation, XSS escaping, literal wildcard search, pagination, stale revisions, interrupted response after commit, retry, expiry, simulated outage and UI. Stale-tab semantics were tested through requests. No simultaneous physical browsers or live Groq checks.
- Run docs/phase5/regressions.py with the repository root on PYTHONPATH. Frozen Phase 4.5 runners write here. [Medical replay](evaluation.json) retained 126/129 installed, 111/129 reference-disabled and 24/24 emergency in each. [Safety](safety0.json) retained 100/100 emergencies, 0/80 false positives and 178/180 urgency agreement. The aspirin and seizure educational prompts remain unresolved. [Multi-turn](metrics.json) passed 52/52 with median 6.54 ms and p95 12.62 ms. Hybrid [development](hybrid-dev.json) and [holdout](hybrid-holdout.json) top-one results were 1.000 and 0.9167. Engineering fixtures do not establish clinical safety.
- Warm synthetic empty dashboard Jinja render over 500 calls averaged 0.295 ms before changes. Final three runs averaged 0.291, 0.325 and 0.258 ms per call. A run during concurrent checks took 0.711 ms. These exclude authentication, PostgreSQL, network and browser paint. No end-to-end speedup claimed.
- [Width measurements](widths.json) cover dashboard, chat, library, health, timeline and settings at 320, 390, 768, 1280 and 1600 CSS pixels. Chromium checked keyboard send, dialog dismissal, navigation, theme, profile entry, consent, download and recovery. Screen readers, physical devices, non-Chromium engines, exhaustive contrast and full accessibility certification remain outstanding.

## Synthetic screenshots

[Dashboard](screens/dashboard.png), [history](screens/history.png), [active](screens/active.png), [temporary](screens/temporary.png), [restored](screens/restored.png), [profile](screens/profile.png), [memory](screens/memory.png), [timeline](screens/timeline.png), [privacy](screens/privacy.png), [consent](screens/consent.png), [delete](screens/delete.png), [export](screens/export.png), [emergency](screens/emergency.png), [mobile drawer](screens/mobile-navigation.png), [small chat](screens/small-chat.png), [dark dashboard](screens/dark.png), [dark emergency](screens/dark-emergency.png), [database outage](screens/database-unavailable.png).

## Change inventory and next steps

Modified app.py, chat.py, local_demo.py, database/models.py, public/chat.js, public/shell.js and templates/access.html, base.html, chat.html, dashboard.html, reports.html and settings.html. Added workspace.py, database/workspace.py, database/synthetic_health.py, migrations/versions/003_preference.py, public/workspace.css and workspace.js, templates/controls.html, health.html, library.html and timeline.html, tests/test_phase5.py, workspace_pg.py, phase5_routes.py and phase5_browser.py, plus this evidence directory. Existing AGENTS.md preserved.

Hosted verification has not been performed. Require clinical review, privacy and retention approval, backup recovery and deletion tests, independent security review, staging provider and RLS validation, hosted migration approval and explicit separate history and memory approvals. Proposed Phase 6 starts with a threat model and consent design for report intake, followed by isolated synthetic file validation and clinician-reviewed extraction tests. No Phase 6 implementation has begun.
