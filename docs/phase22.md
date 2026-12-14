# Phase 2.2 local guide

Start with `.\.venv\Scripts\python.exe -B app.py` on Windows and visit http://127.0.0.1:5000. Use synthetic cases only. Medical providers remain opt-in. See [free provider setup](free-development.md). No API key is needed for the offline care directory.

## Interface and privacy

Every route extends templates/base.html. Flask supplies MENU and the active page. public/shell.js handles keyboard/mobile navigation, history controls, CSRF submissions and browser display preferences. public/chat.css supplies theme tokens, public/style.css supplies page components. Settings stores only contrast and larger-text choices in localStorage. Reports is an empty state. Uploads, personal records, profiles and account preferences require future identity and storage work.

Emergency guidance renders without providers or login. [India’s Ministry of Home Affairs](https://www.mha.gov.in/emergency-response-support-system-erss) confirms 112 for India. The India-only telephone link opens a dialer. It cannot dispatch help. No user country is inferred. Emergency contacts and voluntary sharing with responders remain future work.

## Temporary chats

A tab remembers one random ID in sessionStorage. The HTTP-only signed Flask cookie contains a separate session nonce. Chat content stays in bounded process memory and is rendered as text. GET /api/conversations lists only that session’s threads. GET /api/restore uses the X-Conversation header to avoid IDs in URLs. New tabs without a selected ID can resume the latest thread if the cookie remains valid. Refresh, navigation and returning from another tab reload stored user and assistant messages without rerunning medical providers. A stale or missing ID displays an error. If the session cookie is cleared, expired or invalidated, previous chats are inaccessible.

POST /api/new creates an independent thread. Temporary chats also supports reopening, renaming and deleting via /api/rename and /api/reset. Mutations require CSRF. Each thread holds the original displayed messages, the structured assessment context, prior safety floor, citations, response modes and UTC timestamps. Concurrent writes use a per-thread lock and turn number. The maximum is 64 threads per process, 16 user messages per thread and around 3,800 input characters. Idle threads expire after 20 minutes, pruned on access. This is not timed secure deletion. Closing the browser may end ownership. Restarts lose all threads.

ConversationRepository defines the storage boundary for future PostgreSQL work. After authentication, bind every lookup to verified account ownership, store ordered messages and versioned assessment snapshots, enforce permission checks, and use transactional turn/version checks. Consent, retention, deletion, encryption, distributed limits and clinical review are prerequisites for public use.

## Bengaluru directory

Source is [Geofabrik Southern Zone](https://download.geofabrik.de/asia/india/southern-zone.html), © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Preserve credit and share-alike obligations for distributed derivative databases. The local GeoJSON is ignored by Git. Its metadata records the source, snapshot, scope, import time and coverage. The point import uses the 2026-12-13 21:20:59 UTC snapshot.

Coverage is a rectangle from 12.84° to 13.13° N and 77.45° to 77.77° E. The point directory includes 864 hospitals and 973 clinics. It includes named hospital/clinic amenity or healthcare tags, prioritizes English names, checks coordinates, and collapses matching names at the same rounded 0.001° location. These are mapped listings, not verified services. Duplicate sites, incorrect tags and omissions remain possible. The point-only build omits area-only facilities. The full-file importer can also include closed ways using bounding-box centres. Relations are excluded.

Use the existing regional PBF when available. The download option is large and only needed if a local source is absent.

```powershell
.\.venv\Scripts\python.exe -m pip install osmium==4.4.0
# Only for a fresh approved download
.\.venv\Scripts\python.exe -B prepare_care.py --download --nodes-only
# Reuse .venv/southern-zone.osm.pbf
.\.venv\Scripts\python.exe -B prepare_care.py --nodes-only
# Optional full-file rebuild including closed ways, after download completion
.\.venv\Scripts\python.exe -B prepare_care.py
$env:MEDINSIGHT_OSM = '1'
.\.venv\Scripts\python.exe -B app.py
```

The node-only reader stops at the first matching way in the type-ordered Geofabrik stream. It can use a prefix containing the entire node section. Do not use the full importer with a partial file. Restart Flask after a rebuild. No runtime osmium dependency. Local lookup defaults on when instance/care.geojson is available. Set MEDINSIGHT_OSM=0 to disable.

All care links lead to /care. Bengaluru or Bangalore returns up to ten listings from the rectangle. Other names and postcodes match exact tagged areas, with no geocoding or assumed city centre. Device search requires a click, sends coordinates to local Flask only, and orders up to ten records by approximate straight-line distance. No location history. Opening directions sends the facility destination to OpenStreetMap. No Google service or live Overpass dependency. Emergency departments, beds, opening status and treatment suitability are unverified. No emergency filter is offered without verified data.

## Checks

Run `.\.venv\Scripts\python.exe -B -m unittest discover` and `node tests/care.test.js`. The optional real directory test requires the extract. In Chrome, describe cough and fever, reply “two days”, refresh, visit every section and return. Verify both turns, sources and next question, then answer “4”. Enter “chest pain”, visit Emergency and return. Confirm escalation persists. Select New chat and reopen the prior thread under Temporary chats. Exercise care through navigation, composer, an assessment response and Emergency. Try Bengaluru, a listed postal code, an unknown area and denied location permission.
