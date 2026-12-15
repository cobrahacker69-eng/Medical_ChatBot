# Phase 3 database guide

Use synthetic data only. The existing Flask routes still use the temporary guest store. No database URL is needed for chat, safety, navigation or care. Enabling the flag permits trusted Python code to open the repository. No route imports it, no guest conversion occurs, and no cloud persistence is promised.

## Phase 3 verification on 15 December 2026

The project operator ran Alembic against hosted Supabase and reported this output.

~~~text
001_private (head)
~~~

The operator configured a separate restricted runtime password and reported this result from the hosted runtime check.

~~~text
Runtime login, role restrictions and identity-free denial passed.
~~~

These hosted checks cover revision state and the limited read-only checks in database/verify.py. No hosted credentials or medical data belong in this record. The separate local PostgreSQL suite uses synthetic identities and tests ownership, two-user isolation, concurrent writes, rollback, emergency state, restart and deletion.

Phase 4 must test two verified synthetic Supabase Auth users through the hosted session pooler. Verify each can access only their own rows. Attempt cross-owner reads, inserts, updates, deletes and forged parent links. Check denial without identity, reuse connections after commit and rollback, and test expired sessions and missing or withdrawn consent. Clean up the fixtures. Keep persistent routes disabled until these tests and the authentication and consent gates pass.

## Map

- `database/connection.py` builds explicit SQLAlchemy engines over psycopg 3. A session groups ORM statements into one transaction, rolls back on exceptions and returns the connection to the pool. Handle DatabaseUnavailable as an unconfirmed save. Reconcile by restoring the conversation before retrying an ambiguous commit.
- `database/models.py` maps Python classes to PostgreSQL tables. `auth.users` is a reference stub only. `database/history.py` adapts the existing Conversation dataclass without serializing locks, clocks or executable objects.
- `alembic.ini`, `migrations/env.py` and `migrations/versions/001_private.py` configure versioned, transactional DDL. The revision contains frozen definitions. Review future changes as new revisions with `python -m alembic revision -m "description"`. Never call create_all against Supabase.
- `database/provision.py` enables a restricted login separately. `database/verify.py` makes read-only checks with that login.
- `tests/test_database.py` checks configuration and offline DDL. `tests/isolated_postgres.py` and `tests/postgres_cases.py` run disposable PostgreSQL tests using local stand-ins for managed Auth and API roles.

```mermaid
erDiagram
    AUTH_USERS ||--o| PROFILES : identifies
    PROFILES ||--o{ CONVERSATIONS : owns
    CONVERSATIONS ||--o{ MESSAGES : orders
    CONVERSATIONS ||--o| CONVERSATION_CONTEXT : remembers
    PROFILES ||--o{ ASSESSMENTS : owns
    CONVERSATIONS o|--o{ ASSESSMENTS : informs
    ASSESSMENTS ||--o{ ASSESSMENT_SYMPTOMS : records
    PROFILES ||--o| HEALTH_PROFILES : permits
    PROFILES ||--o{ MEDICAL_REPORTS : owns
    MEDICAL_REPORTS ||--o{ REPORT_FINDINGS : contains
    PROFILES ||--o{ EMERGENCY_CONTACTS : manages
    PROFILES ||--o| PREFERENCES : selects
    PROFILES ||--o{ CONSENTS : decides
    PROFILES o|--o{ AUDIT_EVENTS : relates
    PROFILES ||--o{ FEEDBACK : submits
    CONVERSATIONS o|--o{ FEEDBACK : concerns
```

## Schema and ownership

|Table|Key and contents|
|---|---|
|profiles|Auth UUID primary key, optional display name and timestamps|
|conversations|UUID, owner, title, revision, creation and update|
|messages|UUID, parent, owner, role, text, ordered number, request key, exact assistant payload, references, mode and time|
|conversation_context|Conversation UUID primary key, owner, version, memory, urgency floor, reasons and update|
|assessments|Owner, optional conversation, concern, reasons, next step, references, rules and model versions, educational only|
|assessment_symptoms|Assessment, owner, symptom, presence, severity, duration, context and uncertainty|
|health_profiles|Owner primary key, optional age group, allergies, conditions and medicines. No chat autofill|
|medical_reports|Owner, title, type, private object UUID, status and dates. No file uploads|
|report_findings|Report, owner, reported measurement, value, units, range, uncertainty and verification|
|emergency_contacts|Owner, name, relationship, phone and preference. No automatic calls|
|preferences|Owner primary key, theme, language, size, contrast and detail. No safety switch|
|consents|Owner, policy version, timestamp, grant or withdrawal for chat retention, health memory or external AI|
|audit_events|Nullable owner, allowlisted category, action, outcome and time. No free text|
|feedback|Owner, optional conversation, category, optional 1–5 rating and comments|

A UUID primary key identifies a row. A foreign key requires an existing parent. Shared primary keys allow at most one settings or context row per parent. Creation writes exactly one context with its conversation. Many messages can reference one conversation. Composite foreign keys require both parent ID and owner to match. This deliberately repeats user_id for simple row-level checks. Normalization keeps repeated measurements and symptoms in separate rows. JSONB holds evolving lists and structured content. Separate reference and mode columns support querying while keeping an exact reply snapshot. Turns and last-request state are reconstructed from ordered messages. The revision counts complete turns. An owner/time index supports recent history, and unique indexes enforce message order and one role per request. Timestamps use timestamptz, which stores instants and renders them in the session zone. Future writers must maintain updated_at.

Deleting a conversation cascades to its messages, context, linked assessments, symptoms and feedback. Deleting a report cascades to findings. Auth deletion cascades through the profile and its owned rows, leaving audit events without a user link. Object storage cleanup requires a separate future workflow. No automatic retention schedule exists. Define expiry, withdrawal, backup expiry and audit retention before enabling saves. Keep synthetic records only and delete after testing.

## Review and execution

Use the existing project root and configured PowerShell session. Each command is independent on one line. No dotenv loader. Keep Data API off. Use the session pooler on 5432 with a URL-encoded password, no URL query options, and the verified CA path. Never print URLs. Only run upgrade against the intended approved project.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade 001_private --sql | Set-Content -Encoding ascii .venv\review.sql
.\.venv\Scripts\python.exe -m alembic upgrade 001_private
.\.venv\Scripts\python.exe -m alembic current
```

Expect 001_private (head). The administrator should be postgres or postgres.PROJECT_REF. The transaction creates medinsight_meta for the ledger, medinsight for the tables, a fresh NOLOGIN NOINHERIT role medinsight_runtime, grants, policies and an emergency trigger. It references auth.users without writing to managed tables. Name collisions or insufficient privileges must stop the operation. Keep an encrypted backup before changes. Downgrade refuses destructive removal. Prefer a reviewed forward repair. Even online Alembic current runs the metadata schema bootstrap, so only use it after approval.

Optional separate one-time role activation after the revision succeeds, in the administrator shell. Generate a distinct random password with a password manager. Requires libpq supporting change_password. The hidden prompt uses client-side SCRAM password preparation.

```powershell
.\.venv\Scripts\python.exe -m database.provision
```

In a fresh runtime shell with the same verified PGSSLROOTCERT and PGSSLMODE=verify-full, use the same session pooler host and database with username medinsight_runtime.PROJECT_REF and the new password. Enter the complete restricted URI at the hidden prompt only. Do not include migration credentials in the Flask environment.

```powershell
Remove-Item Env:MIGRATION_DATABASE_URL -ErrorAction SilentlyContinue
$env:PGSSLMODE='verify-full'
$env:PGSSLROOTCERT=Read-Host 'Full path to trusted CA file'
$env:DATABASE_URL=[System.Net.NetworkCredential]::new('',(Read-Host 'Restricted runtime PostgreSQL URI' -AsSecureString)).Password
$env:MEDINSIGHT_DATABASE_ENABLED='1'
.\.venv\Scripts\python.exe -m database.verify
```

The check covers role attributes, grants, RLS flags and lack of identity-free visibility. Empty tables alone cannot prove cross-user isolation. Repeat two-user synthetic checks with verified Auth fixtures before enabling hosted history. Never run the local stand-in setup on Supabase. If the pooler refuses the role, stop and inspect support and grants. Never substitute postgres.

## Security boundary

RLS is forced on all 14 application tables. Eleven have no runtime policies or grants. The three chat tables require user_id equal to the transaction-local UUID for reads and writes. Missing identity denies access. Only conversations permit deletion. Messages are immutable through runtime SQL. Only selected title, revision, timestamp and context columns can change. A trigger rejects emergency downgrade. The application rejects stale revisions after locking the parent. A duplicate raises a conflict. Use a fresh restore to reconcile. Inference must run outside locks.

A custom PostgreSQL setting is a trusted backend assertion. Anyone holding runtime credentials or able to execute arbitrary SQL could impersonate another UUID. RLS here guards accidental cross-owner queries, and does not authenticate users. Never accept a browser owner, arbitrary SQL or generic query API. Never log SQL parameters, request bodies or raw driver exceptions. Review inherited PUBLIC grants outside the app schema, database logs, privileged users and backup handling separately. Pool defaults are two per process, zero overflow and five-second connection/checkout timeouts. Keep one engine per process and dispose at shutdown. Reassess aggregate limits, pooler mode, transaction identity and prepared statements before serverless deployment.

## Testing and backups

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover
node tests/care.test.js
.\.venv\Scripts\python.exe -B -m tests.isolated_postgres
```

The last command requires initdb, postgres and pg_ctl in TEST_PG_BIN and OpenSSL at TEST_OPENSSL. Windows defaults use Git for Windows and the ignored local fixture directory. For an equivalent Windows test binary install use `npm.cmd install --prefix .venv/pgtest --ignore-scripts --no-audit --no-fund @embedded-postgres/windows-x64@19.0.0-beta.20` if available, or point TEST_PG_BIN at an installed PostgreSQL bin directory. The launcher clears inherited database settings, creates fresh random credentials and a temporary TLS certificate, starts loopback only, applies Alembic, then stops and cleans up. No SQLite substitution.

For backups use compatible pg_dump custom format from a controlled operator machine, with a protected libpq service and password file, never URI command arguments. Include medinsight and medinsight_meta, encrypt exports outside Git, limit access and test pg_restore into an isolated target with equivalent Auth identities and roles first. Check version, grants, policies, row counts and restore tests before cutover. Role credentials, Auth and private objects need separate recovery procedures. Do not assume hosted backup availability or overwrite managed schemas.

## SQL practice

Use only disposable synthetic data with a seeded owner and transaction-local identity. The colon names below are bound parameters supplied via SQLAlchemy text(). The last two queries require a separate authorized fixture reader because runtime access is closed. The write example rolls back and omits context solely for this exercise.

```sql
BEGIN;
INSERT INTO medinsight.conversations (id,user_id,title) VALUES (:cid,:owner,'Practice');
UPDATE medinsight.conversations SET title='Practice two', updated_at=now() WHERE id=:cid;
SELECT id,title FROM medinsight.conversations WHERE user_id=:owner ORDER BY updated_at DESC;
DELETE FROM medinsight.conversations WHERE id=:cid;
ROLLBACK;

SELECT c.title,m.role,m.content FROM medinsight.conversations c
INNER JOIN medinsight.messages m ON m.conversation_id=c.id
WHERE c.id=:cid ORDER BY m.sequence_number;

SELECT c.title FROM medinsight.conversations c WHERE c.id IN
(SELECT conversation_id FROM medinsight.messages WHERE role='assistant');

WITH totals AS (
 SELECT conversation_id,count(*) AS n FROM medinsight.messages
 GROUP BY conversation_id HAVING count(*) >= 2
)
SELECT conversation_id,n FROM totals ORDER BY n DESC;

SELECT p.id,count(r.id) FROM medinsight.profiles p
LEFT JOIN medinsight.medical_reports r ON r.user_id=p.id GROUP BY p.id;

SELECT urgency,count(*) FROM medinsight.assessments GROUP BY urgency HAVING count(*) > 0;
```

WHERE filters rows, ORDER BY sorts them, INNER JOIN requires a match and LEFT JOIN keeps profiles with zero reports. COUNT ignores null IDs. GROUP BY collects matching values, HAVING filters groups, the nested SELECT finds matching IDs and WITH names an intermediate result.

In a future protected Flask service, after verification and consent, `History(db, verified_uuid).list_owned()` opens a transaction and executes SQLAlchemy select with an owner filter. `create`, `restore`, `rename` and `delete` cover CRUD. `append` saves a complete turn after the existing chat engine advances the restored state. The ORM binds values and translates added, changed and deleted objects into INSERT, UPDATE and DELETE at flush or commit.

## Phase 4 plan only

Configure Supabase Auth project URL and redirect allowlist. Add registration, email verification, sign-in, optional Google OAuth with state and PKCE, generic forgot-password responses, one-time reset and logout with revocation. Verify token signatures, issuer, audience, expiry and subject server-side. Use rotating server-side sessions with secure HttpOnly SameSite cookies, CSRF checks and rate limits. Provision profiles through a narrowly scoped reviewed path and add consent policies in a separate migration. Require verified identity and active purpose-specific consent before protected reads and writes. Keep guest storage separate and leave permanent UI history off until Phase 5.

References include [Supabase pooling](https://supabase.com/docs/guides/database/connecting-to-postgres), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [PostgreSQL policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [SQLAlchemy psycopg](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#module-sqlalchemy.dialects.postgresql.psycopg) and [Alembic offline SQL](https://alembic.sqlalchemy.org/en/latest/offline.html).
