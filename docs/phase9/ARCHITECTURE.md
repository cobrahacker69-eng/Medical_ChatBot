# Phase 9 engineering record

Base 115956f9c9e6223bb40af7faae9939a52978a160 on feature/medicare-upgrade. See [release gates](PRODUCTION_READINESS.md) and [results](REGRESSION_RESULTS.md).

Browser → one Flask process → temporary session, conversation and report stores. Only account operations require Supabase Auth and the restricted PostgreSQL connection. The database receives transaction-local owner context. Runtime and migration credentials must remain separate. Sessions and medical content must never enter shared caches.

Emergency routing precedes optional provider calls. Local retrieval can abstain. External AI requires explicit consent and stayed off. The local care index is provisioned separately. Uploads pass through bounded subprocesses and individual source review. No automatic interpretation or persistent medical history.

The process owns pruning, admission, counters and shutdown. Multiple independent instances cannot share revocations or quotas. See [storage](TEMPORARY_STORAGE.md) before changing topology.
