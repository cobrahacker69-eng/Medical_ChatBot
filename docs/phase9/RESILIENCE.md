# Failure handling

Reject excess uploads and busy workers before additional processing. Bound POST and account attempts (40 per minute and 12 per five minutes respectively). Process-local limits cannot coordinate replicas. Validate proxy identity handling before public traffic. Preserve independent emergency routing even during normal application admission failures.

Database pool defaults to two connections, maximum configured four, no overflow. Connection, checkout and statement budgets are five seconds by default with a 2.5 second lock budget. Fail closed on missing identity or invalid TLS. Avoid blind retries of account mutations. Retrieval failures can use local fallback or abstain. Optional Medline lookup has bounded cache and retry behavior. No global circuit breaker or distributed rate limiter.

During overload check slow and failure counters, stop new work, allow bounded tasks to finish and verify revocation before restart. Test prolonged dependency failures, proxy limits and abrupt worker death on the eventual host. Current results cover local controlled cases only.
