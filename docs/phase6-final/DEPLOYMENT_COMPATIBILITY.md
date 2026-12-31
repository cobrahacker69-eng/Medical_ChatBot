# Hosting decision

**The complete application is unsuitable for unmodified Vercel Hobby hosting.** No cloud build, environment provisioning, upload or deployment was attempted.

- [Vercel Git configuration](https://vercel.com/docs/project-configuration/git-configuration) documents git.deploymentEnabled. The repository disables feature/medicare-upgrade. The authenticated cached Vercel CLI identified three Flask projects with the repository root as build context. Git deployments are enabled at project level. See [the three-project preflight](GITHUB_SYNC_PLAN.md). No deployment was used to test enforcement.
- [Functions limits](https://vercel.com/docs/functions/limitations) list 500 MB uncompressed for ordinary Python functions, 4.5 MB default inbound bodies and a 4.5 MB nonstreamed response cap. Larger request support is beta. The existing 5 MiB upload plus multipart overhead exceeds the default. Preview sizes, binary packaging and cold starts were not tested. [Fluid compute duration](https://vercel.com/docs/functions/configuring-functions/duration) caps Hobby at 300 seconds. That does not guarantee worker completion after a response.
- Flask/Jinja routing is only part of the runtime. The local Windows launcher, DPAPI profile, Tesseract executable and English data cannot be assumed available in a Linux function. Pillow and PDFium need compatible native wheels. Subprocess execution, worker limits and operating-system isolation require independent validation.
- Chats, temporary uploads, review state, cancellations and expiry depend on process-local memory. Concurrent instances or recycle can lose state, interrupt a job or prevent deletion from reaching the owning process. Do not work around this by enabling medical storage.
- Verify a restricted connection budget, trusted CA provisioning, upstream TLS, RLS and route timeouts. OAuth needs an explicitly authorized HTTPS origin, matching callback allowlists, secure cookies and CSRF checks. Loopback sign-in does not validate that configuration.

Keep the full prototype local. A future deployment decision needs a separate architecture and privacy review, free-plan eligibility and measured resource use.
