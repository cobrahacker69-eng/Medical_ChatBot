# Local performance

|Chromium measurement|Baseline|Final|
|---|---:|---:|
|Median page elapsed time, 14 pages|203.5 ms|184 ms|
|Median theme and geometry probe|2.10 ms|2.35 ms|
|p95 probe|5.40 ms|7.10 ms|
|Summed DOM nodes across pages|2210|2441|

Computed from [before](before/review.json) and [final](final/review.json). Load samples use performance.now after page navigation. Probe includes a conditional theme click and a synchronous root width read. Some initial samples already have the requested mode. These measurements exclude physical display latency. Additional controls increased node count. The timing differences do not establish a universal speedup.

56 additional switches changed the class synchronously and held the computed body background across the next two animation frames. Dark mode was active at DOMContentLoaded after reload on all 14 routes. Public live toggles caused zero navigations. No sampled intermediate flash. Browser compositor behavior before first paint on every device is unverified.

[Reader timings](checks/reader.json) during overlapping browser work include mixed extraction 3970 ms, concurrent chat 377 ms, cancellation 1426 ms, initial preview 4016 ms, preview median 3444 ms and row rendering 65–155 ms. The earlier Phase 6 [reader](../phase6/final/reader.json) measured 1933, 250 and 1005 ms for the first three. Runs were under different loads. Preview and cancellation remain slow. No OCR changes or increased resource budgets.
