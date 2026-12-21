# Phase 6A source and runtime inventory

On 2026-12-21 the clean local feature/medicare-upgrade branch was three commits ahead of its origin tracking ref at local HEAD 7fcc31847fd2f7fddccdaf937e28d0fa6c1a474f. Both configured remote URLs matched the authorized Medical_ChatBot repository. No fetch or synchronization. The running service answered on 127.0.0.1 port 5000. Account-only observations below use the same Flask application in Chromium on a disposable loopback port with synthetic identity services. No fresh provider login.

## Reports and related surfaces

|Feature and source|Route or API|Observed behavior or source finding|Reuse|Later change|Risk|
|---|---|---|---|---|---|
|Menu in app.py, templates/base.html and public/shell.js|/reports|Members see Reports. Guest menu omits it. member_only redirects missing identity to sign-in and revalidates an existing one.|Keep sidebar, header and mobile drawer|Add workspace inside the page only|A hidden link alone offers no protection|
|templates/dashboard.html|/dashboard, /reports, /account#choices|Ordinary account shows Session reports, recent temporary chats, shortcuts and disabled history notice. Synthetic dashboard also has saved features.|Existing links and privacy notice|Keep status explicit for each data class|Confusing session data with retained data|
|app.py reports, templates/reports.html|GET /reports|For each session CSRF-owned chat, acquire its lock, walk backwards and stop at the newest reply with an action plus a summary or urgent/emergency level. Busy or absent records can be skipped. The demonstration symptom checker is excluded.|Session-only label, empty state and warning|Keep these summaries in their own section|Old advice can be incomplete|
|Report cards and public/shell.js|/, /api/restore, /emergency|Open health chat when empty. Dated cards show level, action, summary or fallback, optional warnings and expandable educational links. Emergency Assistance appears for urgent/emergency. Open full chat restores the temporary thread. Expiry follows chat deletion or 20 minutes idle.|Buttons, details, safety styling|Use distinct document IDs and controls|Accidental deletion or resumption of the wrong object|
|workspace.py enabled, identify and timeline, templates/timeline.html, database/workspace.py|/timeline, /library, /manage, /api/saved/restore|Saved timeline is a separate page linked from Reports only with app.testing, same account and synthetic engine at 127.0.0.1 and a member. The route rechecks identity. Chat retention controls access to rows. UTC day and chat filters, ten-row paging, historical details, resume and whole-chat deletion. Consent off leads to Settings.|Preserve the link and all guards|No document entries or new grant|History disclosure or purge by mistake|
|templates/settings.html, controls.html, public/workspace.js|/settings, /account, /manage, /logout|Profile and provider controls, privacy choices, display options, synthetic confirmation dialogs|CSRF fields, confirmation and feedback|Separate temporary processing notice and delete action|Reusing generic AI or retention consent|
|chat.py, public/chat.js and shell.js|/api/conversations, /api/new, /api/chat, /api/restore, /api/rename, /api/reset|Owner-bound temporary chat, retry by message ID and turn, 409 on conflict. Structured reply cards, sources, copy and history actions.|Text rendering, retry feedback|Isolated future report conversation|Message history and provider leakage|
|app.py, public/theme.js, theme.css|/care, /api/care, /assessment, /analyze, /emergency, /preferences|Local search returns places or 422 outside coverage. Emergency entry remains reachable. Display choices persist locally.|Common navigation and theme|Keep emergency accessible during every operation|Blocking safety controls with a modal|

No document controls or upload placeholders were found in Reports. No medical file endpoint, parser, document write path or document listing is connected. Summaries use memory. Saved timeline reads conversation messages in the test workspace. Neither path writes medical_reports. This finding concerns application behavior, not a census of hosted rows.

## Backend boundaries

- app.py constructs Flask at module import with public/ served at the root, 64 KiB content and form-memory limits and ten form parts. local_demo.protect and accounts.install run before chat.api and workspace.bp registration. References, optional Groq and medicines, regional places and Chats live in app.extensions. Local flags include MEDINSIGHT_AI (off), MEDINSIGHT_MEDLINE and MEDINSIGHT_DRUGS (opt in) and MEDINSIGHT_OSM (on by default). start-local.ps1 supplies local account settings. Account setup failure logs a generic warning.
- local_demo.py applies loopback and trusted-host checks, rejects proxy headers, checks POST origin when present, CSRF and a shared rolling request limit. Dynamic responses use no-store, CSP and nosniff. Optional signup tracing uses operation/status events. Future logs must also exclude query data, exception bodies and debug traces. accounts.py installs demo_sessions.MemorySessions with random opaque HttpOnly Strict cookies, optional Secure flag, 256 entries, 20-minute idle and eight-hour absolute limits. Rotation clears state. checked refreshes near expiry, verifies identity and rejects UID drift under the session guard.
- shell.js sends JSON with X-CSRF-Token and restoration guards. sessionStorage holds chat handles. chat.payload validates exact input fields. New chat returns id, listing returns items, restore returns id/messages/turn. Replies carry level, action, sources and response content. local_demo.failure returns JSON with error and HTTP status. app.py handles bad input, oversized, unsupported media, forbidden and rate limits. workspace maps unavailable storage to 503 and stale/inaccessible operations to 409 with page or API feedback.
- database/connection.py checks MEDINSIGHT_DATABASE_ENABLED, role, URL shape, verify-full and a CA file, with pre-ping, hidden parameters, bounded pool and no overflow. transaction uses SQLAlchemy Session.begin, verifies current/session role and disallows privileged attributes. Owner UUID, 5 s statement and 2.5 s lock timeout are transaction-local. Exceptions roll back and unexpected DB failures surface as DatabaseUnavailable. No migration credentials belong in a request.
- The [Phase 5Y diagnostic](../phase5y/PROGRESS.md) found verified client TLS and false backend pg_stat_ssl.ssl on six pooler samples. The upstream gap remains open. No assertion of end-to-end protection, routing change or fresh hosted probe. The hosted preference column was also previously absent.

## Migration inventory

Fields transcribed from migrations/versions/001_private.py frozen DDL, with 002_accounts.py and 003_preference.py applied conceptually. database/models.py defines matching report models. This describes repository migrations, not deployed schema inspection.

|medinsight table|Columns|
|---|---|
|profiles|id, display_name, created_at, updated_at|
|medical_reports|id, user_id, title, report_type, object_id, status, report_date, uploaded_at|
|report_findings|id, user_id, report_id, measurement, reported_value, unit, reference_range, uncertainty, verified|
|conversations|id, user_id, title, revision, created_at, updated_at|
|conversation_context|conversation_id, user_id, memory, urgency_floor, reasons, state_version, updated_at|
|messages|id, user_id, conversation_id, role, content, structured_response, source_references, provider_mode, sequence_number, request_id, created_at|
|assessments|id, user_id, conversation_id, urgency, reasons, next_action, source_references, rules_version, model_version, created_at|
|assessment_symptoms|id, user_id, assessment_id, symptom_name, presence, severity, duration, context, uncertainty|
|health_profiles|user_id, age_group, allergies, conditions, medications, updated_at, preference (003)|
|preferences|user_id, theme, language, text_size, contrast, explanation_detail, updated_at|
|consents|id, user_id, purpose, policy_version, granted, recorded_at|
|audit_events|id, user_id, category, action, outcome, created_at|
|emergency_contacts|id, user_id, contact_name, relationship, phone, preferred, created_at|
|feedback|id, user_id, conversation_id, category, rating, comments, created_at|

001 revokes table access, enables and forces RLS throughout, creates medinsight_runtime NOLOGIN NOINHERIT and grants schema usage. Owner policies and SELECT/INSERT apply to conversations, messages and conversation_context. Conversation DELETE and selected title/revision/time updates, plus context memory/floor/reasons/time updates are allowed. A trigger protects the emergency floor. 002 adds owner reads and limited profile writes and append-only consent writes. Purposes are privacy_notice, external_ai, health_memory and chat_retention. 003 adds a column without grants. database/synthetic_health.py adds disposable fixture permissions separately.

Neither report table receives a policy or runtime grant. Both are reserved and inaccessible through these grants. object_id is unique and nullable. Status only permits pending, processing, complete or failed. Findings reference the same owner's report by composite foreign key with cascade and require reported_value. verified defaults false. These constraints cannot represent the proposed lifecycle, review provenance or unknown values directly. No mapping, grant, SQL change or hosted migration in 6A.

## Medical path

conversation.advance classifies the turn, carries topics, symptoms, negation and prior context. emergency_detector.py provides assess_urgency and chat_warning. chat.compose_reply can return safety guidance before provider selection. knowledge.Library opens instance/medline.sqlite read-only. Topic terms, FTS5 MATCH and BM25 support search and passage selection. retrieval.concerns and rank narrow candidates. evidence.LocalReferences and retrieve supply local material with optional separate remote adapters. chat.validate_plan bounds unique passage indices and the permitted follow-up question. Local composition and response_status preserve provenance and abstention.

groq_ai.free_ai gates configured assistance. accounts.allow_ai checks member external_ai consent and can allow guests when configured. X-Disable-AI can further suppress it. These are unsuitable as document authorization. Reuse local evidence selection behind a separate offline boundary as specified in [architecture](ARCHITECTURE.md).
