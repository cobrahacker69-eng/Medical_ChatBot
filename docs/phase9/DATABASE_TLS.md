# Database transport and authorization

Read-only Windows account diagnostics via .\start-local.ps1 -Diagnostics. The Supabase shared session pooler uses port 5432. A PostgreSQL SSLRequest with the configured CA and hostname negotiated TLS 1.3. Leaf expiry observed 11 March 2030 15:56:33 GMT. The actual psycopg client reported SSL in use with verify-full. The runtime rejects URL parameter overrides and requires a CA. [libpq verification](https://www.postgresql.org/docs/current/libpq-ssl.html)

**Release blocker.** All six backend observations of pg_stat_ssl for pg_backend_pid() returned ssl=false. PostgreSQL reported no native SSL for those backend connections. Other internal transport protection is unknown. [PostgreSQL view](https://www.postgresql.org/docs/current/monitoring-stats.html) and [Supabase enforcement](https://supabase.com/docs/guides/platform/ssl-enforcement) describe different parts of this path. Obtain project-specific confirmation from Supabase. With separate approval evaluate enforced TLS or a [direct endpoint](https://supabase.com/docs/guides/database/connecting-to-postgres), repeat both checks and require evidence covering both legs.

Read-only database.verify checks passed for restricted grants, no role memberships, forced RLS on 14 tables and identity-free denial. Runtime also rejects replication privilege. Owner context uses transaction-local set_config. Optional preference column absent. No schema edits.

For rotation, compare the trusted project CA with the official console download, replace only in private configuration after approval, recycle pooled connections and repeat diagnostics before expiry. Never downgrade verification or log the DSN.
