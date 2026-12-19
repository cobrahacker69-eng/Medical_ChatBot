# Phase 4.5B • local knowledge and emergency screening

18 December 2026 · feature/medicare-upgrade · base 5d04c728f4b7017b9023bbba16ad30957859c7df

This is a synthetic engineering prototype. Neither the rules nor retrieved education have been clinically validated. Do not use the demo for patient care.

## Install and operate

Use the existing project environment with Python and SQLite FTS5. No additional package, key, server, vector store or model is required. The workspace already contains the imported library. For a fresh installation run from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -B import_knowledge.py
.\start-local.ps1 -GuestOnly
```

Open [the local app](http://127.0.0.1:5000/). The existing authenticated startup procedure remains in the [project README](../../README.md). The importer is a separate administrative command, never a startup or chat request. The local service opens instance/medline.sqlite read-only for each lookup. No user, chat, profile or query data belongs there. Existing ignore rules exclude the SQLite file and ZIP from version control. Supabase, account data, PostgreSQL policies, consent, model and history settings are unchanged.

For the audited offline release use the retained archive. Use the full recorded hash, never one supplied by an untrusted file sender.

```powershell
.\.venv\Scripts\python.exe -B import_knowledge.py --archive instance/mplus_topics_compressed_2026-12-17.zip --sha256 3dee62e24a3230b7a8685e44b8f38cb3aa0e90861e8db840855c286a68d475cc
.\.venv\Scripts\python.exe -B -m unittest discover -v
.\.venv\Scripts\python.exe -B docs/phase45b/evaluate.py
```

The evaluation writes evaluation.json only in this directory. Running the old baseline script directly would overwrite its historical output. Use the wrapper above.

## Source and updates

Courtesy of MedlinePlus from the National Library of Medicine. [Health-topic XML releases](https://medlineplus.gov/xml.html) are normally posted Tuesday through Saturday. [NLM's reuse guidance](https://medlineplus.gov/about/using/usingcontent/) identifies health-topic summaries among reusable content. The importer takes English topic metadata, terms, MeSH descriptors, groups, relationships, canonical URLs and plain text of full-summary only. It ignores external site entries, images, drug monographs, linked documents, translations and licensed encyclopedia articles. It never follows content links. The ZIP contains both languages. No restricted articles were scraped. Group membership and related links describe publisher organization. They carry no diagnostic probabilities.

The dated [official ZIP](https://medlineplus.gov/xml/mplus_topics_compressed_2026-12-17.zip) was downloaded over HTTPS. It measured 4,809,106 bytes with one 30,184,079-byte XML member. The XML reported 2,033 records across languages. The publisher generation time is recorded verbatim without assuming a timezone. SHA-256 is a locally calculated reproducibility pin. It is not an independent publisher signature. The importer verifies CRC, filename, publication date, root total, identifiers, permitted URLs, row counts, foreign keys, FTS integrity and SQLite integrity. It permits the exact NLM DTD declaration by removing it, rejects other DTD/entity declarations and never requests external entities. A malformed paragraph tag in this release is treated as a line break. Unexpected HTML elements abort staging.

To refresh, retain the last verified ZIP and hash or an offline copy of the database. Use the normal command for newest dated ZIP discovery or supply --url with an exact HTTPS archive URL under medlineplus.gov/xml/. The network operation sends only fixed public requests with a 30-second socket timeout, no redirects, a 500 KB listing ceiling, 10 MB compressed and 80 MB uncompressed limits. No chat input or credentials participate. Check the printed report against the prior release. Updates rebuild a sibling file and replace the active file only after validation. Repeat imports replace a snapshot without accumulating duplicates. The UTC import timestamp records each successful refresh. There is no automatic archive history. If Windows reports a sharing violation, stop the app and retry. On damage or a bad release, reimport the previously pinned archive, verify the counts and restart. Missing or invalid indexes give empty local results. Enabled live search and eligible saved notes remain fallback paths. Emergency screening runs first.

## Schema and coverage

[Import report with all 44 group counts](import.json) · [Search and benchmark results](evaluation.json)

SQLite user_version 1 is built by import_knowledge.py. Update VERSION and rebuild from source for incompatible changes. Older readers reject incompatible versions.

|Table|Contents|
|---|---|
|release|One source URL, archive digest, publisher date, UTC import/update time and credit for the snapshot|
|topic|1,017 unique numeric IDs, normalized titles, original titles, canonical URLs, 1,015 plain-text summaries. Back Injuries and Exercise for Children have no summary.|
|term|928 also-called assignments (925 distinct normalized names), 1,560 see references (1,430 distinct), 1,354 MeSH assignments (1,251 distinct normalized names). Kinds and descriptor IDs stay separate.|
|category and membership|44 publisher groups, 1,827 topic assignments. A topic can belong to several groups.|
|related|3,315 directed publisher references with checked endpoints|
|search|1,017 FTS5 rows keyed by topic ID with title, terms and summary|

The previous 1,011-title metadata file and 16 local note records remain for compatibility. The new library adds independent searchable summaries, terminology and relationships. The two title inventories overlap and must not be added together. The publisher groups include blood/heart/circulation, lungs, digestion, brain, ENT, eyes, oral health, skin, joints, kidneys, endocrine, metabolism, infections, immune conditions, mental health, reproductive and pregnancy topics, children, older adults, injury, poisoning, cancer and nutrition. Rare Diseases, G6PD Deficiency and Vitamin D Deficiency are examples of indexed topics. No completeness claim is made for rare disorders or any specialty.

## Search contract and limitations

```python
from knowledge import Library
library = Library()
library.search("stomach pain", group="Digestive System", limit=3)
library.search("pyrexia", exact=True)
library.search("headache", related=True)
library.search("blood sugar levels")
```

Search returns dictionaries with source URL, digest, release, credit, topic URL, ID, title, normalized title, summary and match type. Empty lists indicate insufficient matches or unavailability. Queries are capped at 120 characters, 12 tokens and 20 results. Bound parameters, normalized literal FTS terms, indexed joins and short-lived read-only connections support concurrent requests. Title or curated anatomical navigation comes first, then terminology, then BM25 full-text candidates weighted 12/6/1. Related lookup uses only source links. Ambiguous exact matches abstain. Generic Pain and ambiguous slang are suppressed. Navigation labels are application mappings kept outside source metadata.

Chat uses a stricter subset. conversation.py identifies canonical topics, evidence.LocalReferences requests exact matches and screens text, and chat.py sends only eligible passages to the existing selector after the consent gate. Full-text candidates are for library exploration. Chat does not pass arbitrary full summaries or FTS candidates directly to Groq. Local excerpts and three anchored application paraphrases are labeled separately. Failed evidence validation suppresses retrieved database or live passages. Existing approved local note fallback is retained. An unavailable match produces a notice or clarification. Source URLs and titles remain attached to selected passages. Search relevance does not imply that a safe conversational excerpt exists. Broad eye and breathing pages are deliberately withheld from automatic local excerpts.

The application still relies on the existing chat vocabulary and rule-based matching. The database exposes more terms than chat can recognize. Ambiguous language, unsafe text, timing, stale prior context and unreviewed clinical wording remain risks. Clinical review of escalation thresholds, negation, third-person attribution, mappings, excerpts and paraphrases is required. Phase 4.5C should target the remaining extraction and modifier failures with independently reviewed controls. Per-issue conversation state and deeper ranking remain future work. Permanent history stays disabled.

See [verification and clinical guidance](verification.md) for incident behavior and remaining failures.
