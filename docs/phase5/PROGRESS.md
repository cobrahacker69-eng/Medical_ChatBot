# Phase 5 local recovery log

Branch feature/medicare-upgrade at 049580a. Keep AGENTS.md. No production activation, migration, commit or sync.

## 5A baseline complete
330 unittest cases passed in 5.176 s. Warm empty dashboard Jinja render in a synthetic test request averaged 0.295 ms over 500 calls (6538 characters, excludes network, database and authentication).

Flask uses opaque server sessions, provider verification for member pages, CSRF and request limits. PostgreSQL uses transaction-local UUIDs with restricted runtime grants and forced RLS. Profiles and versioned consents support accounts. Conversation rows own both messages and a context snapshot. Assessment and health tables exist but are inaccessible by default. Legacy History stores a single complaint and cannot safely restore multi-person state. Session chats expire after 20 minutes idle and keep a short transcript in process. Chat processes complaints and deterministic safety before optional evidence and provider composition. External AI uses a separate decision. Earlier prospective retention choices must never activate collection.

The shared Jinja shell, drawer, chat renderer and composer support temporary recovery only. Risks include stale consent during inference, cross-tab duplication, accidental guest import, sensitive titles, provider leakage and browser cache. Reuse this shell with explicit separate saved mode, neutral titles and new consent. Preserve emergency routes and historical benchmarks.

Next checkpoint 5B. Only isolated PostgreSQL with synthetic identities is eligible.

## 5B and 5C repository checkpoint
Disposable PostgreSQL 19 passed synthetic restore across complaint changes, ownership, literal wildcard search, stale revision, refusal of demo-1 consent and withdrawal purge. First attempt wrote a protected consent timestamp. Fixed by using the server default. New grants are independent and withdrawal deletes the affected live rows. Recheck the grant generation after inference. Keep dated decisions for audit. Retain until deletion, withdrawal or disposable cluster teardown. Backup and provider retention are unverified. Next wire the gated routes and chat UI.

## 5D interface checkpoint
Separate saved chat endpoint, explicit opening, retries, UTC history groups and search via POST. Node syntax checks and all 330 original tests passed (4.360 s). Browser and synthetic route checks queued. Next 5E.

## 5E
Dashboard has real activity, independent privacy status, temporary start and profile entry. Existing 26 account tests passed. Next add profile storage and timeline.

## 5F
Added self-reported profile controls. Optional SQL in database/synthetic_health.py extends the disposable schema only. Passed isolated PostgreSQL edit, removal, isolation and consent checks. Next 5G.

## 5G
Historical timeline reuses the validated assistant message and timestamp without copying assessment data. Jinja compilation passed. Date and conversation filters, deletion, isolation and export queued for the database run. Next 5H.

## 5H
Independent consent dialogs, export, confirmed deletion, appearance and account controls. Workspace JS syntax and 26 account tests passed. Next 5I security and browser integration.

## 5I
Disposable TLS database and synthetic Flask routes passed guest rejection, test-only gate, forged owner, CSRF, stale request, replay, failure injection, expiry, private caching, second-user denial and export filtering. Fixed test configuration restoration. Next 5J.

## 5J
Added explicit local name matching for an author's current complaint with status and date, without provider transfer, transcript embedding, ranking or clinical interpretation. Live deletion and withdrawal tests passed. Mixed archived subjects and urgent replies are ineligible. Next 5K browser verification and 5L.

## 5K and 5L local verification checkpoint

Stopped after local QA on feature/medicare-upgrade, base 049580aae3f5ac02a4ccd595dfd3cfc11e344ec7. Work remains in the working tree. AGENTS.md requires explicit authorization for a commit or push. No live activation or Phase 6 work. Resume by reviewing README.md and the pending changes, then obtaining the applicable approvals.

Final migration layout supersedes the earlier 5F note. Alembic 003_preference adds one nullable field with no runtime privilege changes. Only the synthetic runner applies the additional policy and grants in database/synthetic_health.py. Both disposable cluster suites passed with 003. No hosted operation.

334 tests passed in 12.783 s. Both database suites and the browser exercise passed. All 30 sampled layouts had zero horizontal overflow. Reviewed the dark brand and urgency colors and reran after corrections. Home, emergency and workspace CSS/JS returned 200 on the loopback guest server. See README.md for scope and outstanding checks.
Phase 5 remains a recovery checkpoint. See [Phase 5X progress](../phase5x/PROGRESS.md) for ongoing repairs, browser evidence and outstanding acceptance checks.
