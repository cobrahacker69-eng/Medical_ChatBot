# Pre-change failure inventory

Reproduced on d543d22. Fixed English, PSM 6 (queried C API), 200 dpi hint. Original tests/reading_fixtures.py SAMPLE rows Beta and Delta on lines 4 and 6 contained µg/mL, mm² and -2.5. These are the primary failing regions before and after preprocessing. Pixel canvas 960×400, except stored EXIF JPEG 400×960. Scan embeds the same primary raster and renders at 1667×2223. Page mean confidence is not word accuracy.

|Input → prepared|Beta unit|Delta unit|Delta number|Mean|
|---|---|---|---|---|
|PNG → gray|g/mL|mm|-2.5|81|
|JPEG → gray|g/mL|mm|-2.5|82|
|sideways JPEG → upright gray|g/mL|mm|-2.5|82|
|faint JPEG → contrast 1.12|g/mL|mm|-2.5|85|
|blur JPEG → gray|fig/mL|mm&|-2.5|82|
|10px JPEG → 2400×1000|fg/mL|mmu|-25|73|
|scan → gray|Kg/mL|mm|-2.5|82|

Pillow default font masks for both special characters equal the same absent-glyph square. This source defect precedes recognition. Changing rotation, contrast or OCR cannot recover the missing distinctions reliably. The negative sign survived but the decimal vanished. Low-resolution JPEG and segmentation are likely contributors. Primary strings already contain these errors before tokenization. Whitespace compression, joined header words and the attached H flag also contribute to edit distance. Frozen unit regex checks expected substrings, so it cannot measure all extra or misassigned tokens. Keep original scoring unchanged.

On the original small JPEG, PSM 3, 4, 6 and 11 with Lanczos at 1, 2, 2.25, 2.5 and 2.7 still missed the decimal. Bicubic and threshold 155 failed too. Sparse mode split rows. Single-line mode 7 retained the normal decimal but missed the small one. Raw line 13 also damaged normal text. No replacement by inference.
