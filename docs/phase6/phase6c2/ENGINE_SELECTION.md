# Decision after isolated evaluation

Keep RapidOCR outside the application. Neither engine approached 95% unit preservation or 99% numeric preservation in position. RapidOCR improved several numeric measures but matched fewer complete scan rows and scan units. Micro-symbol units failed with both. Do not run a two-engine automatic correction pass. The limited positive signal for typed numbers is insufficient to justify integrating a slower engine or combining engines routinely.

Selectable PDF text remains preferable for review. Require individual comparison with source even for direct text. Keep OCR as transcription assistance, preserve original strings and human provenance, exclude unresolved fields and keep automatic interpretation disabled. No Phase 6D. No dependency deployment or additional model acquisition is recommended. Retain the isolated test artifacts only for authorized local review.

The observed resource ceiling was sufficient for the tested CPU-only configuration. Single-page and three-page probes do not establish ten-page or arbitrary input feasibility. The 512-pixel detector setting may lose fine details. Do not select settings by reusing these held-out results as development data. The independent benchmark comprises 48 references and their corresponding raster and scan views, not 96 unique reports.
