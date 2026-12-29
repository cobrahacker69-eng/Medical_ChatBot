# Bounded image adjustments

Existing EXIF handling, grayscale and compact small-print scaling precede a maximum 540-pixel probe. A low-resolution filtered background estimate triggers subtraction only on sufficiently uneven bright backgrounds. Portrait inputs can receive a clockwise quarter turn if horizontal alignment improves. Compare projection energy at ±1 through ±4 degrees. Apply a small rotation only above the gain threshold with dimension headroom. Suppress repeated dark grid rules only when both axes qualify.

This is a heuristic. No general orientation classifier, projective correction, adaptive binarization, blind sharpening or arbitrary border removal. Thin punctuation and glyphs crossing detected rules can be damaged. The JPEG simulation combines perspective, modest blur and compression. It does not demonstrate real camera performance. See the paired development comparison. No individual operation was proven independently.
