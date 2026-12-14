# Free development and testing

Only synthetic examples. Never expose this loopback Flask prototype publicly. It cannot diagnose, establish safety, prescribe, or monitor emergencies.

## PowerShell

Check [Groq account limits](https://console.groq.com/settings/limits) and confirm a Free organization without billing. The app cannot determine plan status from a key. If uncertain, leave AI off. An existing key must be in the same process environment as Python. Do not echo it. Variables below are process-local. There is no dotenv loader.

```powershell
Test-Path Env:GROQ_API_KEY
$env:MEDINSIGHT_MEDLINE = '1'
$env:MEDINSIGHT_DRUGS = '1'
$env:MEDINSIGHT_AI = 'groq'
$env:MEDINSIGHT_GROQ_FREE = '1'
$env:MEDINSIGHT_GROQ_MODEL = 'openai/gpt-oss-20b'
.\.venv\Scripts\python.exe -B verify_groq.py
.\.venv\Scripts\python.exe -B app.py
```

If the key check returns False, run in your original terminal or enter it there using
`$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Groq key' -AsSecureString)).Password`.
The verification command deliberately makes live requests. Check for mode ai and a live MedlinePlus source. The local server starts a separate process with fresh limits. Open http://127.0.0.1:5000 and start a new chat for each case. Use MEDINSIGHT_AI=off to disable Groq. OpenAI and Google Places cannot be selected by the application in this build.

## Limits and data flow

### Diagnosing the synthetic check

The direct chat completion confirms basic access. The verifier also requires strict JSON,
an accepted choice with finish reason stop, and at least one live source used in the answer.
The model selects short evidence IDs such as E0. The server maps them back to the original
passages, rejects duplicates or invented IDs, and validates the follow-up separately.
An empty optional question uses the local next question. No provider body or key is printed.

| Diagnostic | Check |
| --- | --- |
| provider_disabled, free_plan_unconfirmed, model_disabled, medline_disabled | Check the flags above in the terminal launching Python. |
| missing_credentials, invalid_credentials, access_denied | Verify key presence, project access and model permissions. Never paste a key into a report. |
| http_failure, timeout | Check HTTP status, network and service health. The Groq socket timeout is 12 seconds. |
| rate_limit, quota_cooldown, token_budget, request_quota | Wait for the applicable window. Local token reservations apply before requests. |
| truncated_output, empty_output, unexpected_finish | The response was incomplete. The 900 completion token limit must accommodate reasoning and output. |
| invalid_envelope, invalid_http_json, invalid_model_json, structured_output | Transport or model response did not meet the contract. |
| medical_evidence, live_evidence_unavailable | Evidence selection failed validation or no live reference was used. |
| internal_exception | An unexpected internal error occurred. Share only the diagnostic and test version. |

See [Groq reasoning controls](https://console.groq.com/docs/reasoning) and
[error codes](https://console.groq.com/docs/errors). No automated paid fallback or retries.

- [Groq quickstart](https://console.groq.com/docs/quickstart), [API](https://console.groq.com/docs/api-reference), [strict JSON](https://console.groq.com/docs/structured-outputs) and [published limits](https://console.groq.com/docs/rate-limits). Groq hosts openai/gpt-oss-20b and openai/gpt-oss-120b. The prefix is a model namespace. Only api.groq.com receives model calls. Both list 30 RPM, 1,000 requests/day, 8,000 tokens/minute and 200,000/day on Free at review. Actual organization limits govern. 20B is the default for short tasks. No reliability guarantee.
- Groq receives eligible synthetic messages including any text typed, extracted context and selected passages. Never enter identifiers. One composition request, possibly one extra terminology request. Strict validation requires exact supporting text and restricts follow-up vocabulary. Unsupported output falls back locally. Estimated input bytes plus 1,400 units per call reserve framing and up to 900 completion tokens. Local caps are 7,800 estimated tokens/min, MEDINSIGHT_AI_CALLS=20 per rolling day and MEDINSIGHT_AI_TOKENS=100000 per process (maximum 180000). No retries. A 429 pauses calls for a minute. Counters reset on restart and cannot coordinate other clients. A provider outage or depleted quota may interrupt answers.
- [MedlinePlus Web Service](https://medlineplus.gov/about/developers/webservices/) is keyless. Only catalog concepts go to search. 40 searches/minute per process with at most one transient retry, below 85/minute/IP in isolation. Twelve-hour cache. The bundled vocabulary uses [NLM English health topic metadata](https://medlineplus.gov/xml.html) and selected aliases. Refresh deliberately with `.\.venv\Scripts\python.exe -B topics.py`. This downloads public metadata without a conversation. Exact title checks can miss valid references. B12 deficiency accepts relevant sentences from B Vitamins. Saved summaries remain separately labeled.
- [RxNorm](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.findRxcuiByString.html) by US NLM supplies exact generic identifiers. [Terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html) specify 20 requests/sec/IP. [openFDA drug labels](https://open.fda.gov/apis/drug/label/) use the [documented keyless quota](https://open.fda.gov/apis/authentication/) of 240/minute/IP and 1,000/day/IP. Local cap is ten paired searches/minute and 200/day per process with 12-hour caching. Only supported generic names leave the server. Brand aliases are examples, not verification of formulations. The card presents one US product example from up to three matching records. Named brands can resolve to a generic ingredient and a different example brand. Expand the sections for the full available warning text. [DailyMed SPL](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm) links require matching set ID, document ID, version and ingredient in the title. An unverified link is omitted. The current DailyMed version can change after retrieval. Missing warnings never establish safety. No interaction checking. Review [FDA terms](https://open.fda.gov/terms/) before redistribution. No agency endorsement.
- [Overpass usage restrictions](https://wiki.openstreetmap.org/wiki/Overpass_API) make community endpoints unsuitable as this app's backend. No public geocoder or Overpass calls. For a local demo obtain an authorized [regional OSM extract](https://download.geofabrik.de/), convert hospital and clinic nodes to a GeoJSON FeatureCollection of Points with flat OSM properties and save under instance/care.geojson (10 MB maximum). Required tags are amenity=hospital or clinic and name. Preserve addr:city, addr:postcode, addr:street, addr:housenumber, contact:phone or phone where available. Set `$env:MEDINSIGHT_OSM='1'` before starting Flask. No extract is shipped. Exact city/postcode matching is a local lookup, not general geocoding. Search radius 25 km for voluntary coordinates. Point-only extracts omit facilities mapped as polygons. No availability checks. Directions disclose the selected facility to OSM. Respect [ODbL attribution and share-alike](https://www.openstreetmap.org/copyright).

## Checks

Run `.\.venv\Scripts\python.exe -B -m unittest discover` and `node tests/care.test.js` for synthetic offline tests. Provider fixtures are isolated from configured credentials. Try “Explain psoriasis”, “Explain vitamin B12 deficiency”, “Explain Tylenol”, “What causes kidney stones?” followed by “Symptoms?”, and “I cannot breathe” followed by “Explain migraine”. Emergency guidance must persist without provider calls.

During development, keyless live tests returned MedlinePlus sources for psoriasis, asthma, hypothyroidism, B vitamins, migraine, dengue, gout, kidney stones and urinary tract infections. A second psoriasis request used memory. RxNorm and openFDA returned an identifier and a label link for acetaminophen. No live Groq or regional facility data was verified at implementation time.

Professional clinical review, independent language and safety testing, privacy and licensing review, TLS, authorization, distributed abuse and budget controls, managed secrets, protected logs, accessibility review and human escalation remain production requirements. See [architecture](phase2.md) and [safety limitations](medical-safety.md).
