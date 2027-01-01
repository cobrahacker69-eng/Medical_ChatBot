# Data lifetime and concurrency

Session ID, account identity and binding constrain document ownership. UUIDs alone confer no access. Three reports and 10 MiB per session, 32 reports and 32 MiB per process. One processing slot, no waiting queue, 30 second deadline, two attempts. Periodic pruning operates at five second intervals. Expiry, deletion and logout invalidate access. Corrections require new review.

Session capacity 256 with 20 minutes idle and eight hours absolute lifetime. Temporary chats have 64 slots, 20 minute TTL and bounded context (16 turns, 3800 characters). Revocation removes busy entries under lock. A late save cannot republish the revoked conversation. Session rotation, in-flight revoke and shutdown have dedicated tests. Four concurrent synthetic guest requests finished in 45.98 ms. This sample establishes no sustained capacity.

Normal shutdown discards sessions and reports, clears chats and disposes the database pool. Forced exit can strand scratch directories. Inspect ownership and active jobs before removing only confirmed abandoned artifacts. Memory deletion cannot guarantee physical erasure.

Multi-instance deployment is blocked. A future approved design needs encrypted ephemeral objects with TTL, atomic owner and revision checks, shared admission counters, expiring job leases, revocation tombstones checked before publication, retry-safe deletion and a reconciler. Verify restart, partition, stale lease and cross-replica logout before adoption. No persistent history or shared store enabled.
