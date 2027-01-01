# Operational signals

operations.py maintains bounded counters and the last 128 allowed events in process. Inspect snapshots internally. No public metrics route or telemetry exporter. Signals include slow requests at two seconds, server and account errors, throttling, oversized requests, worker failures, cleanup, database timeouts, provider failures and retrieval gaps or failures even when fallback succeeds.

Flask exception logging uses a constant message. Account access logging filters sensitive request details. Keep cookies, authorization headers, callback parameters, addresses, prompts, reports, identifiers and raw exceptions out of diagnostics, proxy logs and support captures. Test upstream logging separately before release.

Check /livez for listener health and /readyz for configuration, local directory and drain state. Neither confirms provider connectivity. On repeated readiness errors isolate the instance and verify configuration. On worker errors suspend intake and check resource usage. Investigate rising timeouts with read-only diagnostics. Restart loses local counters. Alert thresholds, retention, on-call ownership and privacy approval for any future sink remain open.
