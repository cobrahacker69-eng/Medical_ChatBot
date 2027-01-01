# Dependency review

[Installed metadata](packages.json), [observed versions](observed-versions.txt) and [advisory snapshot](advisories.json) are inventories. Exact-version PyPI checks covered 26 distributions on 1 January 2027. One reported advisory affects Pillow 13.0.0. [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) concerns native integer division or modulo in ImageMath. No patched release was listed in the review. No direct application use found. Worker audit policy blocks ImageMath and _imagingmath imports. Native code and other paths remain a risk.

Before release recheck upstream, obtain approval for a fixed compatible wheel, verify hashes and transitive requirements, test malformed images, PDF rendering, OCR, memory and the entire suite on CPython 3.14 and the target OS. Keep the previous artifact isolated for rollback. No installs or upgrades.

Observed Windows Python 3.14.0, Flask 3.1.3, Werkzeug 3.1.9, SQLAlchemy 2.0.59, psycopg and binary 3.3.10, Alembic 1.20.1, pypdf 7.4.2, pypdfium2 5.16.0, Gunicorn 27.0.1. Supabase uses standard HTTPS. Browser tooling uses Node 24.18.0 and playwright-core 1.66.1. Leaflet 1.9.4 BSD-2-Clause files checked against Phase 7 hashes. Avoid untrusted popup HTML per [package review](https://security.snyk.io/package/npm/leaflet/1.9.4).

Tesseract 5.5.6.20261219 reports Leptonica 1.87.0, libjpeg-turbo 3.2.0, libpng 1.6.59, libtiff 4.7.2, libwebp 1.6.0 and zlib 1.3.2. Native libraries, runtime and browser still require independent patch inventory. PyPI coverage cannot clear those components.
