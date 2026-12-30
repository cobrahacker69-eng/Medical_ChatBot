# Exact transcription

The primary string, comparison operator, decimal representation and printed exponent remain separate. Decimal parsing retains precision in the literal and avoids binary floating point for values and interval limits. Never infer the sign, exponent, separator, missing comparison operator or unit. Range limits are parsed only when structurally recognized. Labelled age, sex and laboratory descriptions are opaque source text. Missing limits never invoke defaults. A printed flag is not a calculated classification.

PSM 7 alternative reads are independent of the page segmentation but use the same model. Integer-only fields prompt a sign and decimal check. Ambiguous embedded letters or a tilde prompt glyph review. Qualitative strings preserve negation and are never mapped by the parser to a number. Token merges can still destroy negation at OCR time. Retain the raw line even when no interpretation is possible.

[Historical replay](history.json) still drops the minus on -28.88 and reads ambiguous 1O.5 as 10.5. The previously sideways document 50 now retains its numeric operators and Detected. [New errors](field_errors.json) include .40 read as 40, .79 as 19, -9.26 as 9.26 and 9.41e-2 as 9.4162. Every such mismatch blocks automation.
