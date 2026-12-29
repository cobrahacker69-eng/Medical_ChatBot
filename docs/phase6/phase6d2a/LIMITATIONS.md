# Unresolved release blockers

**Headerless OCR regression — release blocker.** The historical complete-row score fell from 10/18 in Phase 6D.1 to 0/18 in Phase 6D.2A. The orientation gate withheld all 18 rows. Compare the [previous measurements](../phase6d1/measurements.json) with the [current replay](measurements.json). This loss of coverage remains unresolved.

1. OCR exact transcription remains unacceptable. In particular, 45 of 108 displayed holdout units and four numbers differed. A plausible reading may still be wrong. Never infer a missing sign or unit.
2. Strong reliance on recognizable English headers prevents structured results for some readable, bordered or headerless tables. Review original pages and use manual entry. Unknown layouts, hidden PDF text, page ordering, wrapped fragments and dense tables can still defeat the parser.
3. Perspective is unverified. No safe contour-based warp was established. Rotation of the viewer does not rerun OCR. EXIF, scale and deskew can introduce rounding. Original preview is grayscale, and PDF resolution is bounded. Native detail retrieves a region rather than streaming the full document.
4. Quality estimates are heuristic, particularly for blur, clipping and skew. No automatic crop was applied. White borders, thin rules or compression can still alter recognition. The original upload remains available during its lifetime.
5. Explicit acknowledgement is an assertion. Server enforcement cannot determine whether a person actually compared the content. No automatic interpretation.
6. The runtime, Pillow and pooler concerns in [security](SECURITY.md) remain.

Recommendation for a separately authorized next phase: investigate high-resolution token crops for units, signs and decimals, selective disagreement detection, competing geometry for headerless and bordered layouts, and a fresh independent corner-labelled test set. Maintain the same ownership, review and resource protections. No subsequent phase started.
