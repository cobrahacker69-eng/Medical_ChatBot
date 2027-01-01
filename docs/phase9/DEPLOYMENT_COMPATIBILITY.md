# Deployment controls

Run python docs/phase9/preflight.py from the project environment. The local migration chain ends at 003_preference after 001_private and 002_accounts. This is an offline chain check. The remote optional preference column was absent. Do not infer hosted migration state or apply changes. Run python docs/phase8/verify_care.py against the separately provisioned private copies before startup.

[runtime.env.example](runtime.env.example) is an incomplete planning template. Keep secrets and CA outside Git. Launch locally with .\start-local.ps1 -Accounts -Google. Validate /livez and /readyz and independently run read-only diagnostics. Reject debug, migration credentials, incompatible account configuration, Vercel runtime and multiple workers. Production HTTPS requires an approved origin, secure cookies, trusted proxy and exact callback allowlist. The Windows secret launcher is nonportable.

vercel.json retains feature/medicare-upgrade exclusion. No remote deployment inventory refreshed. A future release requires explicit authorization, separate migration review, synthetic canary checks and tested graceful shutdown on its actual server. On failure stop admission, drain, restore the previously reviewed compatible artifact and recheck readiness, account isolation and emergency routing. Never restore expired medical state or silently reverse a migration.
