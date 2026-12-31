# Security review

## Scope and results

Reviewed the incoming Atelier working tree, the unpushed range from origin/feature/medicare-upgrade and the proposed index. Git object scanning covered intermediate text versions, commit metadata, tracked filenames, image signatures and common secret formats. No live credentials, private certificate, actual private URI, uploaded medical file, installed environment or model binary identified. Hits included the parameterized URI constructed by start-local.ps1, provider endpoint labels, synthetic fixtures and ordinary author metadata. The existing author identity remains in Git history. Existing screenshots and the bundled stock photo remain. Binary inspection and selected screenshot review cannot exclude every personal detail inside historical pixels. Recheck intended repository visibility before any publication.

The ignored runtime profile, trusted CA, .env and .venv remain outside the index. Git integrity and branch whitespace checks passed. Existing historical evidence was preserved. No credentials were included in the report.

## Database and authentication

The read-only account check returned restricted grants and RLS. Diagnostics found 42 Flask rules, available Supabase Auth with Google and email enabled, registration enabled and confirmation required. The regional directory contained 1,837 entries. Local response and knowledge checks succeeded. External AI was disabled. The optional preference column was absent. No schema change was attempted.

The ignored project CA and sslmode=verify-full remain required. Client TLS was active. Restricted transaction samples were 478.8, 135.7, 138.3, 145.8, 133.1 and 130.6 ms. The warm median was 135.7 ms. The managed pool endpoint and PostgreSQL backend are different observations. The database session reported SSL off through pg_stat_ssl. Client TLS cannot establish upstream encryption. Ask Supabase for project-specific pool-to-database transport evidence or independently verify an approved alternative endpoint before release. Do not relax hostname or trust-chain verification.

Disposable PostgreSQL covered consent, two owners, deletion, stale state, CSRF and database unavailability. No production user or hosted schema was modified. See [workflow scope](FUNCTIONAL_VERIFICATION.md).

## Dependency and medical risk

[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) lists Pillow through 13.0.0 and no patched version in the reviewed advisory. The [PyPI metadata](https://pypi.org/pypi/pillow/json) check returned 13.0.0 with a compatible CPython 3.14 Windows wheel. No newer patched build was identified. No direct ImageMath use was found in tracked Python. This reduces apparent exposure to the described integer arithmetic path but does not clear native image parsing. No dependency change was made. Recheck the advisory and seek approval before any upgrade.

Document workers lack a complete OS sandbox. Temporary state and deletion depend on a single server process. Concurrent comparison snapshots may remain visible until close or timeout. Use synthetic data only. No permanent medical storage, external document processing, automatic diagnosis or OCR acceptance was enabled. See [OCR and retrieval release gates](PHASE7_READINESS.md).
