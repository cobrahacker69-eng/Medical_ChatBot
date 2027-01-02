# Phase 10.1 readiness for separate authorization

Planning only. No installation, weight download, integration or increased limits approved. Phase 10 improved source review. Extraction accuracy did not improve. Frozen results remain 56/120. The independent set remains 30/48 and median time rose from 866 to 942 ms. Production remains NO-GO.

## Proposed isolated evaluation

Use the [versioned proposal and official distribution sources](OCR_ENGINE_COMPARISON.md). Request separate approval for a trusted Windows x64 CPython 3.13.18 build (source-only upstream, current app uses 3.14), paddlepaddle==3.3.1 CPU, paddleocr==3.8.0 and paddlex[ocr-core]==3.8.0. Resolve and review the transitive lock, licenses, advisories and hashes before installation. Use only the official PP-OCRv5_mobile_det and PP-OCRv5_mobile_rec inference bundles, about 4.7 and 16 MB. Allow 2?4 GB of isolated disk excluding interpreter build costs. Do not modify the app environment.

Run offline with no credentials, one worker process, 256 MiB ceiling, bounded output and existing 30-second deadline. Stop on a budget violation. First check character inventory. Then compare fixed crops and page layouts on a newly sealed synthetic set. Record exact unit, number, association and complete-row counts, withheld rows, warnings, automatic acceptances, CPU, memory and elapsed time. Reject apparent improvements caused by suppression. Never tune on either final cohort.

## Integration and rollback

Integration requires separate approval after reproducible gains, no new unwarned errors, mandatory individual acknowledgement, isolation and regression checks. Keep the current engine available. On failure terminate only the isolated trial, confirm scratch cleanup, retain sanitized measurements and leave the application unchanged. If a future approved integration regresses, disable the candidate, restore the reviewed reader artifact and recheck source review, cancellation, expiry and account isolation. Never restore medical payloads.
