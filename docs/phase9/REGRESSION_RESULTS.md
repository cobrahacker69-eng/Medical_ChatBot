# Final local results

Windows account, existing virtual environment, python -B -m unittest discover -s tests -t . completed **464/464 in 36.008 seconds**. Phase 8 contributed 452 and tests/test_phase9.py added 12. The earlier 462 run predates two tests. JavaScript syntax and care checks passed.

|Frozen synthetic evaluation|Observed|
|---|---|
|[Medical safety](safety0.json)|180/180|
|Emergency detection and false positives|100/100 and 0/80|
|Medical action agreement|180/180|
|Installed retrieval|126/129 with wrist and two ear abstentions|
|[Conversation flows](metrics.json)|52/52|
|[Independent cases](independent.json)|15/15|

See [replay script](replay.py) and [evaluation](evaluation.json). Historical expectations preserved. Prior OCR holdout remains 56/120 complete rows, carried forward without rescoring. These are engineering tests with no clinical validation.

Offline preflight confirmed installed package versions, model and Leaflet checksums, branch deployment exclusion and local migration head. Phase 8 care verifier matched both live and recovery SHA-256 against the Phase 7 inventory of 1,837 facilities.
