# Approved offline dependencies

The operator explicitly approved both Tesseract with English data and pypdfium2 after reviewing names, releases, sources, licenses, estimated sizes, Windows requirements, security risks and offline tests. No system-level install, cloud OCR or additional language download was requested.

|Dependency|Verified on this Windows x64 host|Use|
|---|---|---|
|[pypdf 7.4.2](https://pypi.org/project/pypdf/7.4.2/)|Existing BSD-3-Clause package, Python >=3.10, previous 441 kB download and 4.35 MB installation|Selectable PDF pages|
|[Pillow 13.0.0](https://pypi.org/project/Pillow/13.0.0/)|Existing MIT-CMU package, Python >=3.11, previous 7.3 MB download and 16.50 MB installation|Image revalidation, EXIF and preprocessing|
|[pypdfium2 5.16.0](https://pypi.org/project/pypdfium2/5.16.0/)|BSD-3-Clause, Apache-2.0 and dependency notices. Windows AMD64 PyPI wheel checked with PyPI SHA-256. 4,293,701 bytes downloaded and 9,269,677 bytes installed. PDFium 161.0.8216.0|Grayscale page rendering|
|[Tesseract 5.5.6 Windows build](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.6)|Apache-2.0 engine plus bundled library notices. 20,531,742 bytes downloaded, 90,759,068 bytes installed. Build 5.5.6.20261219 with Leptonica 1.87.0|Printed English recognition|

CPython 3.14.0. pip check passed. At review the PyPI release metadata for pypdf, Pillow and pypdfium2 reported no listed vulnerabilities for these versions. The installed pins include fixes for [pypdf memory expansion](https://github.com/py-pdf/pypdf/security/advisories/GHSA-rv89-cpj4-746j) and [Pillow bundled decoder exposure](https://github.com/python-pillow/Pillow/security/advisories/GHSA-78g4-xqwv-q3g8). This is a point-in-time check. Native engine vulnerabilities and unlisted issues remain possible. Recheck before updates.

## Windows setup and verification

The 64-bit Tesseract installer was unsigned under Authenticode. Its SHA-256 matched the official GitHub release asset digest `094084a2c183be3b2d834ae5e15a942ebb85695ea164b1364e50d650c931d7e8`. The [installer source](https://github.com/tesseract-ocr/tesseract/blob/5.5.6/nsis/tesseract.nsi) documents current-user setup. Installation used /CurrentUser and a destination inside the ignored .venv/Tesseract-OCR directory. The installer was removed after verification. Rebuilding the virtual environment can remove this installation. No system PATH reliance. The distribution includes English and orientation data. Only English is loaded. The bundled [English model](https://github.com/tesseract-ocr/tessdata_fast/blob/main/eng.traineddata) is 4,113,088 bytes and checked against its recorded SHA-256 on use.

The worker loads libtesseract-5.dll by fixed absolute path using Python ctypes. It passes a memory buffer, dimensions and stride to the C API. No pytesseract wrapper, shell, CLI filename, image URL or temporary OCR file. Image revalidation checks signatures, format, dimensions, frame count and decode. EXIF rotation, alpha compositing on white, grayscale, conservative contrast and optional low-weight smoothing avoid destructive thresholding. Smoothing is off by default. Compact images up to 1,040 pixels per side with at least three ink bands and median band height up to 11 pixels receive 2.5× Lanczos resizing. Orientation without EXIF is not generally inferred. No handwriting or multilingual claims.

PDFium does not initialize forms, draw annotations or run embedded actions. One page is opened at a time with a target near 200 DPI reduced to fit both pixel and side ceilings. OCR and direct readings remain separate. Missing binaries or unusable English data yield unavailable or failed results. The actual tests exercised PNG, rotated JPEG, mixed pages and scanned PDFs. See [evaluation](EVALUATION.md).
