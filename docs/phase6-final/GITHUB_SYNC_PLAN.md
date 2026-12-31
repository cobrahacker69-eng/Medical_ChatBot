# GitHub backup preflight

Read-only git ls-remote matched both tracking refs. Origin fetch and push point to https://github.com/cobrahacker69-eng/Medical_ChatBot.git.

| Ref | Remote tip | Local state |
|---|---|---|
| feature/medicare-upgrade | 049580aae3f5ac02a4ccd595dfd3cfc11e344ec7 | 17 commits ahead at 3bbb275 before this checkpoint, 18 with it |
| main | b8a2b125648a6c501c0b1c9e74f912f098fc3be4 | Same local tip |

**Hold the push.** No branch protection, GitHub App permissions or remote Vercel account configuration can be inferred from these hashes. The branch-specific deployment exclusion is in vercel.json at the remote feature tip and remains unchanged. No tracked GitHub workflow was found.

## Vercel read-only checks

Cached Vercel CLI 69.5.1 used authenticated GET requests to /v9/projects/{name} and /v6/deployments filtered by the returned project ID. Each project reported the expected GitHub owner and repository, Flask framework, no custom root, production branch main, Git deployment creation enabled and no ignored-build command.

| Project | Production SHA | Latest READY preview SHA | Feature records / records returned |
|---|---|---|---|
| medical-chat-bot | b8a2b125648a6c501c0b1c9e74f912f098fc3be4 | 5d04c728f4b7017b9023bbba16ad30957859c7df | 5 / 8 |
| medical-chat-bot-2gu7 | b8a2b125648a6c501c0b1c9e74f912f098fc3be4 | 5d04c728f4b7017b9023bbba16ad30957859c7df | 5 / 8 |
| medical-chat-bot-ndgc | b8a2b125648a6c501c0b1c9e74f912f098fc3be4 | 5d04c728f4b7017b9023bbba16ad30957859c7df | 5 / 8 |

All three latest previews were from feature/medicare-upgrade. Their SHA is an ancestor of the exclusion commit 049580a. No preview of that exclusion commit or a subsequent local commit appeared. The exclusion controls automatic Git deployment for this branch only. Existing previews are still recorded as READY. The read-only inspection cannot prove future enforcement or exclude manual deployments or independent hooks.

## Backup procedure

1. Keep the explicit branch exclusion in the outgoing tree. Reconfirm the three project bindings, trigger policies and independent integrations at approval time. Do not push merely to test the filter.
2. Review [security findings](SECURITY_REVIEW.md), especially historical screenshots, author metadata and the intended visibility of the GitHub repository. Keep the medical limitations with the evidence.
3. Obtain explicit approval for the reviewed local SHA and remote destination. Recheck both remote tips, workspace, clean index, branch, origin, exclusion, whitespace and ancestry. Stop on divergence or an unexpected tip.
4. After approval only, dry-run and then use an ordinary fast-forward push with the sole refspec HEAD:refs/heads/feature/medicare-upgrade. No forced updates, tags, main changes or merges. Compare ls-remote to the approved SHA and check for unexpected deployments.

No synchronization performed.
