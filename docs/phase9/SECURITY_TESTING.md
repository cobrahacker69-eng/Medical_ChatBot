# Security verification record

Synthetic local fixtures only. Run python -B -m unittest tests.test_phase9 in the existing environment. The twelve cases cover invalid configuration, TLS rejection, probes, event bounds, shutdown, revocation during a turn, rotation, constant exception logging, retrieval fallback telemetry, worker policy, task directories and bounded output.

The initial restricted Windows run of 44 document tests had 26 failures and four errors associated with access denied while walking private temp directories. Under the Windows account the same group passed 44/44 in 31.076 s. No ACL or application checks relaxed. Empty scratch directories were removed, including one confirmed empty directory after interruption. The final complete suite also passed in the account context.

Existing regression coverage includes cross-owner access, session expiry, correction invalidation, mandatory review and deletion. Hosted role checks are recorded in [DATABASE_TLS](DATABASE_TLS.md). Local checks do not certify remote revocation, kernel isolation, crash recovery, production proxy logging or concurrent multi-host behavior. No real medical content used.
