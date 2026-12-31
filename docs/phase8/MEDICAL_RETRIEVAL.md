# Evidence audit

[Final frozen retrieval](evaluation.json) uses the unchanged 129 cases. The original comparison mode passed 111 and the installed mode 126, unchanged from Phase 7. Local lookup uses canonical terms and existing aliases, lexical search, exact titles, source-bound passages and contextual ranking. Overview ranking now rewards an explicit definition of the matched topic. Passage text and citation URLs are separately deduplicated. The remote MedlinePlus adapter retains a twelve-hour cache and constrained XML parsing. Existing drug lookup keeps US product labels separate from language-model input. No live drug calls were required.

Reviewed 2026-12-31. New bounded fallback passages use [Aspirin](https://medlineplus.gov/druginfo/meds/a682878.html) and [Seizures](https://medlineplus.gov/seizures.html) only for direct education when other evidence and cards are absent. No fallback for dosage requests or rejected selector output. Local origin dates represent source checks, not real-time updates. [Independent checks](independent.json) include expected URLs and a fabricated-link negative case.

- Case 50 needs a joint-disorders citation for a specific wrist complaint. The general reference does not substantiate wrist-specific guidance. The existing regression explicitly requires no answer citation there. A separate [Wrist pain](https://medlineplus.gov/ency/article/003175.htm) background link is available when a current wrist location is recognized.
- Cases 126 and 127 deliberately exercise an abstaining selector, including after a topic change. No passage is forced. Current ear pain can instead expose separate [Earache](https://medlineplus.gov/ency/article/003046.htm) reading. No background URL is counted as evidence or sent into a plan.

WHO, CDC and Indian public-health sources require appropriate licensing, topical mapping, publication dates and maintenance review before ingestion. No new ingestion or blanket freshness guarantee.
