# Changes

The extraction child still decodes one page at a time. medical_reports/reading.py calls geometry.py inside the worker. reliability.py validates both older five-part details and new optional comparison data. spatial.py reconstructs bands. labs.py now uses header anchors before falling back to the original parser. Result evidence is held in the existing owned record. public/documents.js and documents.css extend the existing review UI.

No schema, new service, dependency, authentication or deployment change. Text-only PDFs retain the direct path. Mixed pages keep their readings separate. Original upload bytes stay in the temporary registry. The prepared raster can differ from the original. No second extraction job is created for review.
