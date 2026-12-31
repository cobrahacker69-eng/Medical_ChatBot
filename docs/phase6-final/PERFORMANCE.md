# Local performance

[Incoming Atelier sweep](initial.json) and [integrated sweep](final/review.json). Values in milliseconds unless marked. Measurements include browser scheduling and local fixture work. These are single sweeps on a shared machine, not statistically controlled comparisons.

| Observation | Incoming | Integrated |
|---|---:|---:|
| Median across 14 route loads | 349 | 391 |
| Sign-in load | 610 | 329 |
| Dashboard load | 479 | 824 |
| Median theme switch including layout | 4.30 | 3.60 |
| Chat interaction to response | 333 | 151 |
| Temporary title filter including automation | 80 | 19 |
| Browser task time for two hovers | 123 | 57 |
| Median phone frame interval | 17 | 17 |
| Peak observed load shift | 0.000364 | 0.000364 |
| Dashboard resource entries | 15 | 15 |
| Dashboard encoded resource bytes | 145,992 | 145,822 |
| Dashboard sampled JS heap bytes | 9,487,908 | 9,617,107 |

The overall and dashboard timings regressed in this sample. Dashboard request count stayed constant. The integrated chat timer waits for a new reply even when history is present. There was no evidence of duplicate callback POSTs. Measurements do not rule out leaks or redundant background traffic. Repeat cold and warm traces under stable load before making performance guarantees.

[Callback cancellation](final/live.json) measured 720, 270, 421 and 425 ms across mobile and desktop in both themes. Median 423 ms. Each recorded seven resources, no continuing infinite animations and no horizontal overflow. Heap snapshots rose from 9.3 to 20.1 MB across navigations without forced collection. No comparable initial callback measurement was available. Hosted Google latency was not measured.

[Reader timings](checks/reader.json) were 4,106 ms for mixed extraction, 2,464 ms for PNG, 1,406 ms for JPEG, 992 ms for cancellation and 112 ms for removal. Median preview was 1,095 ms from three samples versus 1,041 ms in the [preceding checkpoint](../holistic/checks/reader.json). The restricted database warm median was 135.7 ms. Do not infer hosted capacity from these local tests.
