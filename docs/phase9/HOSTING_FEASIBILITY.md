# Hosting decision

|Option|Fit and cost|Decision|
|---|---|---|
|Windows loopback|Existing resources, installed OCR, one process and local credentials|Development only|
|[Vercel Functions](https://vercel.com/docs/functions/limitations)|Standard 4.5 MB payload boundary conflicts with 5 MiB plus multipart overhead. Python bundle budget and execution time also require validation. Instances can be replaced or duplicated.|Reject current architecture even with larger payload allowances|
|[Render free web service](https://render.com/docs/free)|750 monthly workspace hours, idle spin-down after 15 minutes and ephemeral disk. Restart loses sessions. OCR memory and cold start unproven.|Unsuitable for continuity or health data|
|Dedicated managed VM with separate confined worker|Potential control over network, native packages and process lifetime. Needs pricing, regional privacy review, operational staffing and separate authorization.|Evaluate only after security gates|

No free public configuration is approved. Measure native footprint, proxy request limits, peak parallel memory and failure recovery on any future target. No services provisioned.
