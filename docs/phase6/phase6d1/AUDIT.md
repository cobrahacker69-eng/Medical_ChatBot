# Frozen before changes

Replayed all six Phase 6D image groups through LabAPI. Eight non-exact rows by group and one-based row.

1. 1/3 WBC cells/µL became cells/uL (glyph).
2. 2/2 HbA1c became HbAic (character confusion).
3. 3/3 Urea -4.0 to 1.0 became -4.0to1.0 (word segmentation).
4. 4/1 TSH mIU/L became mlU/L (case and shape).
5. 4/2 Free T4 gained a period (punctuation).
6. 5/3 Blood Not detected merged to Notdetected (parser misses result boundary).
7. 6/1 Novel marker µg/L became pg/L (unsafe plausible substitution).
8. 6/3 Iron µg/dL became yg/dL (glyph).

Clean synthetic images already fail. PDF text bypasses recognition. PSM 6 and one targeted PSM 7 comparison leave most fields unchecked. Plain text loses blank cells. Word positions existed but were attached after parsing. The reader shows one crop per page. Preserve the owner-scoped temporary store and bounded extraction child. Use spatial headers and review evidence instead of statistical value replacement.
