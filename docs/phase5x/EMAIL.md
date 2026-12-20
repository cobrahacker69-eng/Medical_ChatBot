# Email verification and recovery

## What the local app can verify
Use only an authorized synthetic inbox. Keep passwords, full addresses, messages, codes, callback URLs and keys private. The MedInsight server sends requests to Supabase Auth over HTTPS. Supabase or a configured mail hook contacts the outbound mail service. A TCP check from this computer would not verify Supabase-to-SMTP delivery.

After the restart, public Auth settings confirmed email, signup and Google enabled and email confirmation required. Those settings do not disclose mail templates, SMTP credentials, actual recipient eligibility or delivery events. A registration redirect alone is inconclusive. An existing account can intentionally get a privacy-preserving response. A confirmation timestamp indicates provider processing and does not guarantee inbox delivery.

## Find the failed stage
1. In the MedInsight Supabase project open Logs Explorer and select Auth logs. Use the time of one failed attempt. Check /signup, /resend, /recover and /verify separately. Read only the status and error category. Do not share raw logs. A /verify page load on Flask does not mean a Supabase verification occurred.
2. Under Authentication, check Email provider, Confirm email, SMTP Settings and any Send Email hook. If a hook is enabled, inspect its delivery status. For custom SMTP, correlate the attempt with the mail provider log. Check rejected credentials, sender verification, TLS or connection errors, recipient suppression, bounce and delivery. An accepted SMTP message can still be filtered downstream.
3. If default mail is active, Supabase limits recipients to project team addresses and currently limits the project to two messages per hour across Auth endpoints. Do not grant project access to a test recipient to bypass this. The 60-second UI timer does not lift project quotas. See [SMTP restrictions](https://supabase.com/docs/guides/auth/auth-smtp) and [rate limits](https://supabase.com/docs/guides/auth/rate-limits).
4. Under Authentication, Email Templates, inspect **Confirm signup** and **Reset password** independently. A link-only email does not meet this app's code-entry flow, but would not explain a completely missing message. Verify a six-digit email OTP length. Keep confirmation enabled. For an approved test project, the proposed template bodies below use the [Supabase token variable](https://supabase.com/docs/guides/auth/auth-email-templates). Never substitute a real code.

Confirm signup

    <h2>Verify your MedInsight account</h2>
    <p>Enter this code on the verification page.</p>
    <p><strong>{{ .Token }}</strong></p>
    <p>Do not share this code. If you did not register, ignore this message.</p>

Reset password

    <h2>MedInsight password request</h2>
    <p>Enter this code only in the password change or recovery page you opened.</p>
    <p><strong>{{ .Token }}</strong></p>
    <p>If you did not request this, ignore this message.</p>

## Optional free SMTP for an authorized test project
No settings were changed. Do not change production or activate paid services. If custom mail is needed, [Resend Free](https://resend.com/pricing) requires an authorized domain for general recipient delivery. Use an existing domain you control. If none is available, stop before purchasing anything.

1. In Resend choose Free, add a dedicated sending subdomain under Domains, publish only its provided DNS verification records with the domain owner, and wait for verification. Keep tracking disabled for Auth. Create a sending-only API key restricted to that domain.
2. In Supabase Authentication open SMTP Settings, enable custom SMTP, use MedInsight as sender name and an address on that verified domain. Enter host smtp.resend.com, port 465 with TLS, username resend and the sending key as the SMTP password. Enter it only in Supabase. See [Resend's Supabase guide](https://resend.com/docs/send-with-supabase-smtp).
3. Keep the project and provider limits conservative. Confirm both templates and test a single synthetic signup. Check the provider event before requesting a resend. Do not turn off verification.

## Fresh test sequence
- Open http://127.0.0.1:5000/register with a new synthetic email distinct from Google. Submit once. Check Auth and provider events, spam and inbox. Enter only the newest code privately in MedInsight. Refresh the dashboard, sign out and sign in with the email password.
- For a pending registration open /verify and enter the same address. Continue only restores the code form. When the countdown ends, request one resend. Check the provider status. A new registration is unnecessary.
- For an already verified email account, use /forgot, request one recovery message and finish /reset in the same browser. Verify the new password by signing in. Independently check Settings, Change password, Email me a code. The change flow also uses the recovery template.
- Trace locally with MEDINSIGHT_TRACE_AUTH set to 1 for the server process only. Classify operation, provider HTTP status, allowlisted error and confirmation timestamp presence. Never log payloads or secrets. Do not repeat requests after an ambiguous timeout.
