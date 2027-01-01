# Trust boundaries

|Boundary and failure|Control|Residual risk|
|---|---|---|
|Browser to session, forged actions or stolen cookie|Origin and CSRF checks, session rotation, expiry and logout|Compromised devices and remote token lifetime|
|Account to database, identity bleed|Restricted role, transaction-local owner and forced RLS|Upstream transport and privileged administration|
|Report to decoder, resource exhaustion or native compromise|Format checks, quotas, timeouts, process limits and bounded pipes|Same host permissions and native networking|
|OCR to user, incorrect value or row|Individual confirmation and correction invalidation|Human error and 56/120 complete rows|
|Conversation to provider or UI|Consent, limited summaries, controlled citations, text rendering|Misleading input and incomplete retrieval|
|Service to logs and proxies|Enumerated events and private responses|Proxy and crash capture require operator review|
|Restart or parallel instance|Single process guard, expiry and shutdown cleanup|Abrupt termination and independent replicas|

Prioritize transport, decoder isolation and data lifecycle before any public exposure. Use synthetic inputs for repeat tests. Never transfer reports to monitoring services.
