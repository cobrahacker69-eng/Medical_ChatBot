# Performance

[Historical dashboard comparison](../phase6-final/PERFORMANCE.md) used single observations of 479 and 824 ms. Neither isolates the cause. A fresh isolated Flask/Chromium run with fake identity and no hosted database recorded one first dashboard view following sign-in and five normal reloads per version. Compare [before](before.json) and [after](after.json).

| Metric | Before | After |
|---|---:|---:|
| First dashboard load, ms | 326.1 | 306.7 |
| Warm median, ms | 134.2 | 67.2 |
| Warm maximum, ms | 143.9 | 256.6 |
| Warm median TTFB, ms | 16.1 | 7.4 |
| Warm median resource transfer, bytes | 149808 | 300 |

Repeated delivery of static resources was directly visible. Private short-lived caching of versioned JS and CSS reduced warm transfers. The maximum increased, so the small sample establishes no tail-latency guarantee. The first dashboard visit follows login and is not a cold OS or fresh PostgreSQL connection. TTFB covers Flask and template processing together. DOM timings combine parsing, CSS and script effects. No individual attribution to a specific script, Supabase authentication or database query is justified. Existing dashboard access still verifies identity, loads grants, checks consent and conditionally loads recent records. No authorization cache was introduced.

Final frozen runs measured local retrieval median/p95 1.37/3.31 ms over 280 operations, FTS 3.53/7.87 over 60, multi-turn processing 6.30/21.34 and safety 1.23/8.25. Frozen document extraction and generation 870.5/1471 ms. Previous concurrent care/chat observation was 49 ms in [Phase 7](../phase7/browser.json). No production concurrency or hosted cold/warm conclusion. Repeat with approved hosted synthetic profiling and enough samples for tail estimates before release.
