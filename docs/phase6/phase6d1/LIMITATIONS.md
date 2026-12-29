# Release blockers

Checkpoint verification reproduced a source-review enforcement gap. Direct confirmation returned 409 on three synthetic OCR rows. Saving the first row with unchanged fields returned 200 and subsequent individual confirmation returned 200 without requiring evidence of source inspection. Interpretation remained disabled. Do not treat the save action as proof of review.

The complete failure ledger is in [development](development.json) and [holdout](holdout.json). Match the document ID and zero-based row index to [frozen expectations](fixtures.json) to compare every field. Development IDs 4 and 19 included >56.50 read as >86.50, >157.74 as >187.74 and a lost minus sign on -124.52. IDs 10 and 25 changed 1O.5 to 10.5. Across all layouts, 55 of 148 printed units missed exact match in development and 48 of 148 in holdout. Association failed on 11 and 15 rows respectively. See [original glyph substitutions](AUDIT.md).

No clinical use. No automatic interpretation. Unresolved OCR has no direct confirmation path. Identical resubmission remains possible. The human must check each field. Automatic gating alone cannot establish safety.

- Holdout ID 49 row 5 dropped the minus sign from -28.88. ID 50 sideways yielded 8, 2, blank, 4 and 5 in place of <6.51, 73.75, 13.85, <106.52 and <156.64. Detected became 86. IDs 40 and 55 converted ambiguous 1O.5 to 10.5. See [all row failures](holdout.json).
- Investigate competing orientation hypotheses using header alignment and abstain on weak geometry. Evaluate original-resolution sign and decimal crops separately. Compare unit crops against multiple readings without substituting a statistical guess. Require a fresh unseen test set. Do not optimize against exposed holdout rows.
- No robust recovery of micro symbols, arbitrary perspective, arbitrary layouts, sex/age-specific multiline intervals or complex footnotes. Header fallback, missing metadata, wrapped fragments, clipped table boundaries and extra rows require source inspection. A detected table can exclude unrelated rows on the same page. Crop budgets and prepared-image transformations limit source precision.
- Single-process temporary storage, incomplete OS isolation, Pillow advisory and upstream TLS concern remain. No new OCR engines recommended. No subsequent phase authorized.
