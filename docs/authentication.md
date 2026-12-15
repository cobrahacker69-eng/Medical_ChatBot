# Phase 4 | Authentication, accounts and privacy

## Run without shared credentials

Use Python 3.14 (tested on Windows) and Node for the JavaScript tests. From the repository root, run these PowerShell commands separately. The guest demo needs no provider accounts or private files.

~~~powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\start-local.ps1 -GuestOnly
~~~

Open http://127.0.0.1:5000/ and select Continue as guest. The regional map requires the separate local dataset described in [care setup](phase22.md). For accounts use your own test project, [database instructions](database.md), approved migrations through 002_accounts and the runtime steps below. The sanitized [.env.example](../.env.example) lists variables. The launcher reads process variables or the current Windows user's saved profile. Never copy another developer's encrypted file. Use a separate administrator shell for migrations only.

## Phase 4E verification summary

| Check | Result and scope |
| --- | --- |
| Python unittest | 235 passed across 14 modules, including 26 account and 15 entry tests. External providers simulated. |
| JavaScript | 1 Node regression passed. Syntax checks passed for 6 browser scripts and 1 test file. |
| PostgreSQL 19 | Disposable loopback database, both revisions applied. Four integration groups passed covering profile permissions, consent, restricted runtime and conversation repository behavior. No hosted migrations performed. |
| Consent | All eight combinations plus final withdrawal. Fresh login and refresh, separate owner, emergency access and simulated AI enforcement passed. Chat activity created no persistent conversations, messages, context, assessments or health profiles. |
| Browser | Eight isolated Chrome scenarios, four states at each of 1366 x 850 and 390 x 844. Signed-out entry, guest navigation and simulated Email and Google workspaces passed. No emergency calls. |
| Startup and dependencies | Offline Flask smoke returned HTTP 200. pip check passed. PyPI release metadata initially flagged pip 25.2. Following the local installer upgrade to 26.3.1, all 23 installed versions had no listed non-withdrawn advisories or yanked releases at review time. This is a point-in-time check. |
| Source review | Git diff whitespace check passed. Credential pattern checks found only constructed runtime URLs and synthetic test values. Candidate screenshots were visually reviewed. |

### Security boundaries

- Account and consent SQL uses ORM expressions and bound values. Composite relationships, restricted grants and owner RLS add enforcement. The server sets the owner for each transaction from a verified subject. Anyone controlling the runtime credential or server remains inside this trust boundary.
- Public emergency guidance is independent of login, database lookups and AI consent. Guest Mode on that page grants no chat rights. Guest chat requires explicit entry. The local provider configuration may allow guest AI use. A signed-in AI request requires current consent. A missing session or failed permission lookup denies AI access.
- Protected pages require a verified account. Temporary conversation operations require a workspace and use a session-specific owner. Profile and consent are stored, but the database history repository remains disconnected from chat routes. Reports are placeholders.
- Jinja escapes account content. Browser scripts use text rendering, and same-origin CSRF checks protect form and API writes. Werkzeug suppresses callback and query string logs. Keep tracing off except for local diagnostics. Other servers, proxies, browser history and third-party logs require separate review.
- Token verification and one-time code use depend on Supabase. The displayed resend timer is local to a flow. A fresh browser or process can reset local limits. Sign-out cannot retract already issued access tokens everywhere immediately. A shared revocation strategy and per-account throttling are needed before deployment.
- The prototype uses loopback HTTP and process-local state. Require HTTPS with Secure cookies, independent review of secrets, backups, audit trails and retention, and a separate clinical and privacy review before using sensitive information. Use only synthetic examples.

## Verification record

The operator confirmed the optimized Google return, dashboard refresh, Settings account details, logout and protected redirect. The operator subsequently confirmed Gmail custom SMTP, branded signup and recovery templates, real registration code delivery, verification, password reset and a successful hosted two-user check. The previous Google-linked address did not receive a fresh signup code. Do not assume that an HTTP success means a message was delivered. Leave SMTP and confirmation enabled. Google-only identities cannot use the hosted password test.

### Six-digit codes

Registration requests the initial email once. Verification uses type email, resend uses signup and password reset uses recovery. The server retains a pending address, purpose and monotonic deadlines for ten minutes, apart from provider expiry. A mask is rendered. No passwords or codes are retained. A fresh browser can resume by entering the email on /verify or /reset without triggering another message. Change email cancels the current flow. The 60-second resend timer is enforced by Flask. The local process limit and Supabase limits also apply. Add distributed per-address and network limits before public use.

Set MEDINSIGHT_TRACE_AUTH=1 only for local diagnostics. Fixed stage labels, random correlation IDs, provider status and elapsed time exclude request bodies. Sending operations allow a 15-second socket timeout to accommodate mail handoff. Other operations retain six seconds. Neither automatically retries. Network failures can have uncertain outcomes.

Run .\start-local.ps1 -InspectCleanup with two approved password accounts to count earlier test titles. Expect two zero counts. A match requires manual review and never triggers deletion. This inspection signs test accounts in and out without creating or deleting chats.

**Live registration and email OTP delivery passed (operator-reported).** Registration redirected automatically to the verification page and the mailbox received a six-digit code.

**Live OTP verification and dashboard redirection passed (operator-reported).** MedInsight accepted the six-digit email code, verified the account and opened the dashboard automatically without another sign-in.

**Step 3A - Live session persistence after refresh passed (operator-reported).** The dashboard reloaded and the newly verified email account remained signed in.

**Hosted cleanup inspection passed (operator-reported).** Both synthetic accounts authenticated, distinct identities were verified and both profiles were accessible. Each owner had zero matching temporary threads. No conversations changed. This inspection did not rerun the cross-user write tests.

**Step 3B passed (operator-reported).** The verified email account showed the expected name, address, verification badge, sign-in method and all four account actions. No credentials or other account details were visible.

**Step 3C passed (operator-reported).** Saving the edited profile returned to Settings > Account instead of the dashboard. The profile saved notification appeared and the updated display name was immediately visible. The account remained signed in with the same verified email and authentication method.

**Step 3D passed (operator-reported).** The updated display name survived both a page refresh and a sign-out followed by a fresh sign-in. The original registration name did not overwrite the edit. The verified email address and authentication method remained correct.

**Step 4A.1 passed (operator-reported).** The dedicated Change Password page explained email identity verification and showed both Email me a code and Cancel and return to Settings. The registered email address could not be edited. Password fields stayed hidden before verification. The page retained the emerald healthcare styling.

**Steps 4A.2 through 4A.8 passed (user-confirmed live tests).** Together with Step 4A.1, all eight signed-in Change Password checks passed.

| Step | Confirmed outcome |
| --- | --- |
| 4A.2 | The registered mailbox received the password change code. |
| 4A.3 | The six-digit OTP verified the account holder. |
| 4A.4 | New password and confirmation validation worked. |
| 4A.5 | The password update succeeded. |
| 4A.6 | The tested session was invalidated and fresh sign-in was required. |
| 4A.7 | Sign-in with the previous password was rejected. |
| 4A.8 | Sign-in with the new password succeeded. |

This result covers the signed-in workflow. Signed-out Forgot Password and resend timing are separate checks.

**Step 4B Part 1 passed (user-confirmed live Forgot Password test).** The masked address matched the account and the first recovery email arrived. Resend stayed disabled during the 60-second cooldown, including after a page refresh. Resend became available when the countdown ended. The second recovery email arrived and the cooldown restarted.

**Step 4B Part 2 passed (user-confirmed live recovery test).** The form enforced the minimum password length and rejected mismatched confirmation. The latest recovery OTP was accepted and the password reset succeeded. The application required fresh sign-in, rejected the previous password and accepted the new one. Existing profile information was preserved.

**Step 4B complete.** Both live test groups passed, covering Forgot Password, OTP delivery and resend, cooldown enforcement and account recovery.

**Step 4C, signed-out emergency access passed (user-confirmed).** Emergency Assistance opened without signing in.

**Step 4C, explicit guest access passed (live local HTTP).** The running server returned emergency guidance on initial navigation and refresh, with the guest sidebar and Emergency selected. Settings retained the guest identity. The protected account route redirected to sign-in. No call link was activated.

**Step 4C complete (user-confirmed live Email and Google checks).** Emergency navigation, sidebar identity, refresh, logout, protected account restrictions and cross-tab checks passed for both sign-in methods before the guest navigation correction.

**Guest navigation correction (local verification).** The public emergency screen previously linked to the settings and reports shells. Anonymous conversation listing was allowed but scoped to the current temporary workspace. No private record access was demonstrated. The corrected screen identifies Guest Mode without automatically granting guest chat access. Protected pages require verified membership. Chat APIs require a member or explicit guest session and use temporary session ownership. Permanent chat history and medical record storage remain disconnected from these routes.

Flask regression tests cover direct requests, logout, expiry and isolated guest conversations. An isolated Chrome run passed signed-out, guest, Email and Google navigation at 1366 x 850 and 390 x 844 using synthetic sessions. No real provider sign-in was repeated for the correction. The updated server was started on port 5000 with Accounts and Google enabled. Live local HTTP checks passed for public emergency guidance, guest identification, sign-in redirects for five protected pages in signed-out and guest sessions, denial of six unauthorized chat endpoints and isolation of two guest sessions. Email and Google access to the updated protected routes and consent form passed with simulated identities. Fresh hosted sign-in after the change remains unverified.

**Step 4D complete (11 live checks confirmed by the operator).** Both groups passed. Optional permissions could be activated and withdrawn independently. The saved choices survived refresh and fresh authentication and remained isolated between users. The mandatory privacy acknowledgement stayed in place. Emergency Assistance remained available. This confirmation does not imply that any chat content was transmitted to an AI provider.

### Account edits and password changes

Profile edits commit under the verified owner before returning to Settings with a one-time notice. Cancel and Back return without posting. Check the new name after refresh and a fresh login.

For email sign-ins, Change password sends a recovery code only to the current verified email. The server checks the returned identity against the original account, signs out the temporary recovery session and allows the original session five minutes to submit a new password. Success requests global logout and requires fresh sign-in. Existing access tokens may remain valid until expiry. Google sign-ins use Google security settings.

### Remember the restricted runtime connection

In the configured runtime PowerShell, run `.\start-local.ps1 -Google -SaveProfile` and type SAVE only to authorize the encrypted write. Use `-Full -SaveProfile` instead to include a confirmed free Groq key. Next time run `.\start-local.ps1 -Google` or `.\start-local.ps1 -Full`. The launcher reads only approved runtime fields from Windows DPAPI. The project URL must match the username suffix on the restricted session pooler URI. If a URL is stale, run `.\start-local.ps1 -Google -RepairUri -SaveProfile`. Press Enter at the URI prompt to supply only the session pooler hostname and raw restricted password. The script percent-encodes the password. It never derives runtime credentials from migration credentials.

An existing CA path takes precedence. Otherwise the script checks instance, Downloads and the Windows PostgreSQL configuration folder for a single Supabase-style CA or root.crt. Confirm TRUST only for a recognized download. For multiple matches, specify the correct trusted path. TLS remains verify-full. If an old environment value overrides the encrypted profile, use a fresh PowerShell.

Once two separate approved synthetic email accounts are verified and have profiles, run `.\start-local.ps1 -HostedTests`. Confirm TEST locally. The check performs reversible profile updates and creates and deletes synthetic test threads. It never deletes accounts. A failed or interrupted check requires verifying cleanup.

The operator subsequently confirmed a live Google account selection, successful return to the dashboard and account details in Settings. The updated callback now returns a small JSON acknowledgment so the browser navigates once.

The operator confirmed 002_accounts (head). The subsequent hosted configuration check reported restricted grants and RLS present, email signup enabled, confirmation required, Google provider enabled and local Google switch enabled. The expected local redirect was http://127.0.0.1:5000/auth/callback. This checks provider settings only. It does not inspect the redirect allowlist or prove a successful login.

### Live acceptance sequence

The check exits after printing results. In that same restricted shell start Flask with `.\start-local.ps1 -Accounts -Google`. Keep it running. Use http://127.0.0.1:5000/ throughout, including the return from Google. Avoid switching tabs, hostnames or restarting Flask during the exchange.

1. Choose Google in a private window. Confirm health chat opens, then check Settings → Account for Google and Verified. Change the synthetic display name, refresh, sign out and revisit /account. Expect the sign-in page. Sign in again and confirm the edited name persists.
2. In a separate session use a distinct approved email identity for registration. Confirm receipt of the signup code, verify, sign out, test incorrect and correct passwords, then request recovery. Use the new code, reset the password and verify the new password works. Do not paste codes, cookies, callback addresses or passwords into reports.
3. Run the two-user checks below only with authorized test identities. The current script requires two password-capable accounts. Google-only login is insufficient for its password grant.

1. Supabase → Authentication → URL Configuration. Site URL = http://127.0.0.1:5000 and Redirect URLs must include http://127.0.0.1:5000/auth/callback exactly. Save changes only if missing. The Google Cloud client redirects to hosted Supabase, never directly to Flask.
2. Keep the configured Gmail custom SMTP sender and branded Confirm signup and Reset password templates. Both emails must include the numeric token described below.
3. From the project root in the restricted runtime shell run each relevant command separately.

```powershell
.\start-local.ps1 -Check -Google
.\start-local.ps1 -Full -SaveProfile
.\start-local.ps1 -Full
```

Expect restricted grants and RLS present and four True flags. Only use Full with a confirmed free Groq account. SaveProfile is optional. Type SAVE only if you approve storing the current runtime settings, including Groq for Full. Windows DPAPI encrypts the entire profile in ignored instance/runtime.dpapi for the current Windows user. Same-user processes can decrypt it. Never share the file. The credential whitelist excludes migration credentials. Environment values override saved values. Use a fresh shell for replacement, run the save command again and approve the new values. ForgetProfile removes the file only. Close old shells to clear values in memory.

```powershell
.\start-local.ps1 -ForgetProfile
.\start-local.ps1 -GuestOnly
.\start-local.ps1 -GuestOnly -Smoke
```

Smoke expects HTTP 200. GuestOnly starts the local workspace without external providers. If port 5000 is occupied stop the earlier server with Ctrl+C. If account checks fail, use GuestOnly for emergency and guest access. The startup check cannot inspect private dashboard template contents or confirm delivery.

Use separate private browser sessions for Google and email. Check verified provider in Settings, edit the synthetic display name, refresh and sign out. For email use a distinct eligible synthetic test identity, request recovery, reset and sign in with the new password. Report only pass/fail and sanitized messages. Never send credentials or codes.

Local educational demonstration only. Use synthetic examples. The screenshots in [access-demo](access-demo/) use simulated accounts. Live delivery, hosted login and two-user authorization require separate verification.

## Try the interface

Run from the repository root in PowerShell. Use a runtime terminal without MIGRATION_DATABASE_URL.

```powershell
.\.venv\Scripts\python.exe -B app.py
```

Open http://127.0.0.1:5000/ to sign in or explicitly continue as a guest. Guest entry rotates the session identifier. Guest chat stays at / and browser-only preferences at /preferences. Guests can sign in from preferences. /dashboard, /settings, /reports, /account and /change-password require sign-in. Use Settings > Account for profile, password, consent and logout actions. Guest chats never transfer. Emergency, symptom education and Find Care remain public. Use the same hostname throughout. The local server rejects forwarded and non-loopback traffic.

### Current verification

The operator reported hosted revision 001_private initially and confirmed **002_accounts (head)** after applying the approved migration. This resolves the missing profile and consent grants in the earlier schema. A revision check alone cannot verify provider configuration, delivery, identity or cross-user authorization. The disposable PostgreSQL suite verified the new grants, owner checks, idempotent profile creation and consent changes locally. Chrome screenshots use synthetic email and profile fixtures, with Google unconfigured. Separate controller tests simulate a successful Google callback. Live Google acceptance was reported by the operator.

## Migration and dashboard review

Review [002_accounts](../migrations/versions/002_accounts.py). It leaves 001_private untouched. It extends the purpose constraint with privacy_notice and adds owner-only policies and minimal grants. Runtime may select profiles, insert UUID and display name and update display name and update time. It may read and append consent events with default database timestamps. No profile deletion, consent modification or changes to managed schemas, preferences, reports or medical history. Keep the Data API disabled.

These migration commands are for reproduction on a separately approved target. The current hosted project has already been upgraded.

```powershell
.\.venv\Scripts\python.exe -B -m alembic upgrade 001_private:002_accounts --sql
.\.venv\Scripts\python.exe -B -m alembic upgrade 002_accounts
.\.venv\Scripts\python.exe -B -m alembic current
```

Expect 002_accounts (head). Do not rerun role provisioning. The database guide describes the previous revision. In the existing project, review these changes before applying them. Changing shared templates affects other clients using this project.

1. Under Authentication, enable email/password signup and require Confirm email. Set password minimum 12 and a short email OTP expiry such as 600 seconds. Keep the default six-digit code. Never bypass confirmation for testing.
2. Under URL Configuration set Site URL to `http://127.0.0.1:5000`. Allow exactly `http://127.0.0.1:5000/auth/callback` for Google. Email pages at /verify and /reset are manual code entry pages. No wildcard redirects or emailed token URLs are needed.
3. Under Email Templates, replace the confirmation link in **Confirm signup** with this content.
```html
<p>Enter this one-time code on the MedInsight verification page.</p>
<p><strong>{{ .Token }}</strong></p>
<p>If you didn't request this, ignore this email.</p>
```
4. In **Reset password**, use the same token placeholder with recovery-specific instructions.
```html
<p>Enter this code on the MedInsight password reset page.</p>
<p><strong>{{ .Token }}</strong></p>
<p>Never share this code. Ignore this email if you didn't request it.</p>
```
5. Copy the HTTPS project URL and the `sb_publishable_` key from the project Connect/API Keys panel. Never use a secret, service role or database password here.
6. Use approved synthetic mailboxes only. Respect Gmail and Supabase delivery limits. Wait for the countdown before requesting another code and check spam first.

## Runtime setup

In a separate runtime PowerShell terminal, reuse the existing restricted session-pooler configuration with PGSSLMODE=verify-full and PGSSLROOTCERT. The helper prompts only for missing fields. Credentials remain process environment values, never written to a startup file. Close the terminal after testing.

Run the read-only check first. It checks the restricted role, active RLS, account grants and the public Supabase Auth settings endpoint. It prints no user data. Run the second command in the same shell to start Flask.

```powershell
.\start-local.ps1 -Check
.\start-local.ps1 -Accounts
```

For the medical providers and Groq only on a confirmed free project use the following instead. The script switches opt in for this terminal. Guest queries can reach the configured providers. Never use real patient inputs.

```powershell
.\start-local.ps1 -Accounts -Medical -Groq
```

Alternatively set missing variables individually. Skip existing ones. MEDINSIGHT_SECRET is optional for local operation. Shared deployments require managed secrets, HTTPS with MEDINSIGHT_SECURE_COOKIE=1, and replacement of the local session store and loopback guards with reviewed infrastructure.

```powershell
$env:SUPABASE_URL=Read-Host 'HTTPS Supabase project URL'
$env:SUPABASE_PUBLISHABLE_KEY=[System.Net.NetworkCredential]::new('',(Read-Host 'Publishable key' -AsSecureString)).Password
$env:DATABASE_URL=[System.Net.NetworkCredential]::new('',(Read-Host 'Restricted runtime PostgreSQL URL' -AsSecureString)).Password
$env:PGSSLROOTCERT=Read-Host 'Full CA file path'
$env:PGSSLMODE='verify-full'
$env:MEDINSIGHT_DATABASE_ENABLED='1'
$env:MEDINSIGHT_AUTH_ENABLED='1'
.\.venv\Scripts\python.exe -B -m database.verify
.\.venv\Scripts\python.exe -B app.py
```

## How it works

- `accounts.py` handles registration, sign-in, /verify, /resend, /forgot, /reset, /account and POST /logout. Same-origin checks and a random CSRF form field protect state changes. The loopback process allows 12 account submissions per five minutes plus general request limits. Registration and recovery return generic instructions. Provider outages leave emergency help available.
- `auth_provider.py` calls Supabase Auth over HTTPS with no client shared between users. Signup submits the display name and notice version as metadata. Supabase handles passwords. A successful code exchange or password grant returns a short-lived access token and rotating refresh token. The server sends the exact bearer to the project's /auth/v1/user endpoint for remote token verification before reading claims. It requires the project issuer, authenticated role and audience, unexpired token, session ID and matching verified nonanonymous subject. Metadata never establishes identity. Protected account operations recheck the bearer and refresh near expiry.
- `demo_sessions.py` stores up to 256 sessions in one process. Only a random identifier reaches the HttpOnly SameSite Strict cookie. Login, recovery and logout rotate it and the chat ownership nonce. Idle expiry is 20 minutes and the absolute limit is eight hours. Expiration is lazy. Restarting Flask drops all sessions and temporary chats. Logout invalidates the local session and requests provider local logout. Recovery submits the code and new password in one POST and requests global revocation. A failed update can consume the code. Request another if needed. Existing JWTs may remain usable until expiry outside this process. Add centralized revocation checks before deployment.
- `database/accounts.py` uses the restricted role and verified UUID in a transaction. Profile creation is repeatable. Acknowledgment and optional choices use version demo-1. Confirmation records the signup notice when present. Review and save choices on the account page after sign-in if confirmation was interrupted. Clear a box and save to withdraw. Signed-in Groq calls check current consent and fail closed. Medical concept lookup is separately configured. Retention and health memory choices are prospective only. No guest transfers or persistent conversation endpoints.
- The forms live in `templates/access.html`. `public/access.js` handles password visibility, matching and pending states. `public/access.css` handles responsive design. Ordinary workspace pages retain the shared shell.

## Verification

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover
node tests/care.test.js
.\.venv\Scripts\python.exe -B -m tests.isolated_postgres
```

Controller tests simulate provider responses. The last command creates a disposable local PostgreSQL cluster under .venv, with real RLS and synthetic Auth stand-ins. See [database setup](database.md) for the test binaries.

For hosted checks register two approved synthetic accounts, verify actual delivered codes, open My Account for both, edit names and refresh. Test logout and expired codes, then recovery. In a configured restricted shell only, with permission to create and delete synthetic test chats, run the following. The script prompts invisibly for both credentials, uses the provider's verified subjects, checks profile isolation and pooled identity cleanup, and deletes just the test threads it creates. It signs out the test sessions. Inspect cleanup manually if interrupted. Keep the two authorized profiles for repeat tests or follow your approved account removal process.

```powershell
$env:MEDINSIGHT_TEST_ACCOUNTS='approved'
.\.venv\Scripts\python.exe -B -m tests.hosted_accounts
Remove-Item Env:MEDINSIGHT_TEST_ACCOUNTS
```

## Configure Google sign-in

1. In Google Cloud Console select an existing development project or create a free project for MedInsight. Leave billing disabled. No Places or paid API is needed.
2. In Google Auth Platform → Branding, enter MedInsight, a support address and developer contact. Under Audience choose External and Testing for ordinary Google test accounts. Add only approved test users. Under Data Access choose only basic identity scopes openid, email and profile.
3. In Clients → Create client select Web application. Name it MedInsight local. If setting an authorized JavaScript origin use `http://127.0.0.1:5000` without a path.
4. In Supabase Authentication → Providers → Google, copy the displayed callback. Put that exact URL in Google's Authorized redirect URIs, normally `https://PROJECT_REF.supabase.co/auth/v1/callback`. This is where Google returns the user to Supabase.
5. Save the client. Transfer its client ID and client secret directly into the Supabase Google provider settings. Enable and save. Keep nonce checks on. Never put the Google secret in Flask, Git, browser code or chat.
6. Supabase redirects back to the app. In Authentication → URL Configuration allow exactly `http://127.0.0.1:5000/auth/callback`. This separate URL must match MEDINSIGHT_BASE_URL plus /auth/callback. Do not use localhost interchangeably with 127.0.0.1.
7. Run the following in the runtime shell after configuration. Check both Google switches are true. Stop any older Flask process before starting.

```powershell
.\start-local.ps1 -Check -Google
.\start-local.ps1 -Accounts -Google
```

8. Open the root in a fresh private window. Select Continue with Google and an approved test identity. Expect a return to health chat, then verify the name and email in Settings. Refresh, sign out, try cancellation, then sign in again. A second login must reuse the existing profile. Verify the separate two-user procedure above. Do not send callback URLs, cookies or authorization codes in bug reports.

### Google integration details

POST /auth/google checks CSRF, the host, configuration and rate limit. It sends the browser to the project's /auth/v1/authorize endpoint with Google account selection and a SHA-256 PKCE challenge. Supabase manages its OAuth state with Google. MedInsight pairs a one-use per-tab nonce with the initiating server session and a private verifier for five minutes. Starting a second attempt supersedes the first. Only the nonce is held in sessionStorage. The callback page removes the code from browser history and uses a same-origin CSRF-protected POST, so the cross-site landing does not require weakening the Strict session cookie. The server exchanges the code, validates the provider identity and provisions the same profile as email sign-in. Local Werkzeug callback logs are filtered. Additional proxies would require independent query redaction.

### Common setup failures

- Starting app.py in a new shell without auth flags leaves both providers disabled. Use the helper in your configured terminal. Restart after changing variables.
- An authenticated provider session with missing profile grants cannot enter the workspace. Verify the project and restricted role match. Never substitute migration credentials.
- A confirmation link instead of a code means the email template needs the Token placeholder above. Request a new email after saving. This project uses Gmail custom SMTP. Keep sender credentials in Supabase only.
- If Google returns to the root instead of the callback, compare Supabase's exact redirect list and the local base URL. If Google shows redirect_uri_mismatch, compare the Google client URI with the callback copied from Supabase.

Before enabling permanent history, repeat owner isolation tests for the new endpoints, define retention and deletion behavior and require explicit opt-in. Add distributed sessions, rate controls and revocation monitoring before deployment.

### Official references

[PyPI release metadata and vulnerability fields](https://docs.pypi.org/api/json/)

[Password Auth](https://supabase.com/docs/guides/auth/passwords) · [Sessions](https://supabase.com/docs/guides/auth/sessions) · [User verification](https://supabase.com/docs/reference/python/auth-getuser) · [Email codes](https://supabase.com/docs/guides/auth/auth-email-templates) · [Rate limits](https://supabase.com/docs/guides/auth/rate-limits) · [SMTP](https://supabase.com/docs/guides/auth/auth-smtp) · [Redirects](https://supabase.com/docs/guides/auth/redirect-urls) · [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow) · [Google](https://supabase.com/docs/guides/auth/social-sign-in/auth-google)
