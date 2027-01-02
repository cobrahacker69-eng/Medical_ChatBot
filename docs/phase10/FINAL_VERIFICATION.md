# Phase 10 final verification

Approved base 39d1d6bc9b9d2fd0acdf8011d53bbdc8eb63f0a0. Local engineering changes and evidence ready for review. Accuracy acceptance failed. Production NO-GO.

Recovered Windows unittest console results were 471/471 in 63.446 seconds and 39/39 targeted in 9.996 seconds, including seven new tests. The targeted cases overlap the full suite. tests/test_phase10.py covers grouped numbers, explicit powers, composites, native columns, detached ranges, ink and geometric joins. JavaScript syntax passed. No change to application code after these results. Resume added verification tooling and documentation only.

Read-only reconciliation via python -B -m tests.phase10_verify confirmed identical paired source hashes, raw scores, corrected scores, frozen digest and warning counts. [Frozen](FROZEN_HOLDOUT.md) 56/120, [independent](INDEPENDENT_EVALUATION.md) 30/48. [Development](variants.json) 20/20 numeric and best 8/20 unit tokens.

[Safety](safety0.json) 180/180, 100/100 emergencies, 0/80 false positives and 180/180 actions. [Retrieval](evaluation.json) 126/129, [multi-turn](metrics.json) 52/52, [independent chat cases](independent.json) 15/15. [Browser](BROWSER_VERIFICATION.md) 90/90 plus focused keyboard check. Bengaluru inventory and recovery verification matched 1,837 facilities. No external clinical or production validation.

Preserve Phase 9 restrictions. No new dependencies, production settings, commits, pushes or deployment. See [engine decision](OCR_ENGINE_COMPARISON.md) for the separate approval scope.
