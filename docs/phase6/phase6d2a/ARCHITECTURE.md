# Local transport and state

A single bounded subprocess handles each extraction, one page at a time. Image decoding and raster rendering stay in that child. Direct PDF text still uses the independent path. Page capture metadata travels separately from optional OCR word details. Uncertain or clipped OCR pages retain raw text but are excluded from generation. A mixed page may still provide selectable text.

The authenticated GET /api/documents/preview uses X-Document, X-Page, X-View (source or processed) and optional X-Point (two normalized integers 0–9999 separated by a hyphen). It uses the existing worker slot and verifies ownership and lifetime both before and after rendering. The worker returns only a bounded PNG. No original upload URL, PDF scripting, new database table, credential transfer or provider request. Local canvases release their bitmap when switching or closing. Preview work can finish after closure within the timeout, but stale responses are discarded.

The layout parser retains OCR boxes in processed coordinates. For unambiguous spatial rows it maps corners back by undoing the center rotation and deskew and dividing by prepared input size. Source coordinates are normalized relative to EXIF-oriented image or rendered PDF page. Rounding, deskew interpolation and OCR segmentation make outlines estimates. When a reliable box is unavailable use the entire page.
