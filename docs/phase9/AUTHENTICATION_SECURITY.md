# Account review

The application verifies Supabase identity, checks account consistency across refresh, uses Google PKCE and state, rejects empty or duplicate callbacks and limits authentication attempts. Session rotation and logout revoke local state. Strict HttpOnly cookies require Secure on HTTPS. Preserve origin and CSRF checks and private cache policy. A local revocation result does not establish global provider token revocation.

Read-only provider configuration indicated email, registration, confirmation and Google enabled. Browser evidence reached the Google authorization redirect and stopped before external navigation. No fresh hosted login or message delivery claimed.

For a separately authorized hosted replay use two disposable synthetic accounts. Complete Google return and refresh, email confirmation and recovery, check wrong state and expired code rejection, change password and test old-session behavior in another browser. Verify logout removes summaries and reports, account switching cannot retrieve prior objects and expiry requires reauthentication. Record only outcomes. Review provider redirect lists, token lifetime, recovery throttles and MFA policy with the operator before public use.
