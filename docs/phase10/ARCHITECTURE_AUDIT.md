# Phase 10 transcription architecture

Base 39d1d6bc9b9d2fd0acdf8011d53bbdc8eb63f0a0. Intake validates file type, size, structure and image limits before extraction. reading.py selects native PDF text per page or raster OCR where required. It does not merge contradictory text layers. No model calls or document persistence.

|Loss point|Observable failure|Response|
|---|---|---|
|Rendering|Small glyphs, missing font coverage, clipped edges|Keep original preview and compare with file|
|Recognition|Missing signs, decimal position, micro and raised digits|Bounded enlarged crops and left-edge ink check|
|Segmentation|Whitespace inserted inside a literal|Require geometric proximity, independent crop text agreement and explicit review|
|Layout|Floating reference, repeated name, wrapped line|Flag competing rows, never assign by medical plausibility|
|Parsing|Grouped decimals, powers and compound values split at spaces|Preserve composite text and reject ambiguous scalar conversion|
|Confirmation|Misleading agreement between correlated passes|Mandatory acknowledgement, separate correction, no automatic interpretation|

A wrong unit alone spoils an otherwise exact row. Enlarged crops share the English model's glyph limitations. Do not equate broader parser coverage with better recognition. See [independent results](INDEPENDENT_EVALUATION.md).
