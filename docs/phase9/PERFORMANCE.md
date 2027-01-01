# Windows measurements

|Sample|Result|
|---|---|
|[Chromium dashboard](after.json) first load and warm median|330.4 ms and 86.1 ms, warm resource transfer 300 bytes|
|Prior Phase 8 comparison|306.7 ms and 67.2 ms. Both current samples slower. No causal attribution|
|[Fixture startup and shutdown hook](performance.json)|2347.76 ms and 0.09 ms|
|Four simultaneous guest chats|44.00, 36.93, 5.89 and 4.71 ms in 45.98 ms elapsed|
|Injected retrieval failure fallback|3.30 ms|
|Safety median and p95|1.99 and 17.28 ms|
|Retrieval median and p95|1.63 and 4.49 ms|
|Conversation flow median and p95|9.03 and 19.30 ms|
|Four development report cases|1172.5 ms median, peak recorded 91,795,456 bytes, zero automatic acceptance|

Hosted read-only database samples in milliseconds were 1715.1, 869.2, 197.9, 204.5, 189.3 and 218.8. Median excluding first was 204.5. Earlier samples ranged from 333.0 to 6124.4. Network and connection setup vary substantially.

Local fixture measurements from tests/phase9_measure.py preceded final logging instrumentation. Hook duration excludes full process teardown. No production throughput, whole-host peak memory, sustained load, hosted cold starts or real provider outage timings established.
