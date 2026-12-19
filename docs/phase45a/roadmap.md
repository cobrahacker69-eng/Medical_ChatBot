# Phase 4.5 design and implementation gates

Proposal only. Approval requested for B alone. Every stage keeps the original 235 tests, authentication, ownership, PostgreSQL RLS, consent, guest isolation, provider limits and emergency priority intact. No chat persistence, paid APIs or patient data. New indexes hold public knowledge only. All thresholds below are proposed software gates.

## Request design

1. Retain original text in ephemeral state. Run current safety controls on raw latest and combined input before any provider call. In parallel conceptually, normalize text with span offsets, detect structured mentions, then run additive warning checks. Take the highest concern. Never require successful retrieval, AI or a clarification before existing emergency instructions.
2. Represent each mention by concept ID, original span, site and side, assertion, subject, time, onset, duration, severity, progression, turn and confidence. Attach modifiers within a clause. Keep explicit negation, history, uncertainty and corrections distinct. Use longest specific aliases and constrained pain/site patterns in both orders. Ambiguous fuzzy matches prompt confirmation. Never infer a condition from a symptom.
3. Maintain an in-memory issue list with current focus, related symptom IDs, answers, pending field, asked keys and displayed passage IDs per issue. Bind short answers only to a compatible pending slot. Separate new issues, preserve related symptoms and ask which concern a vague answer describes. Isolate educational switches from personal details while retaining the safety floor. Route all concerns through safety even if only two fit the presentation.
4. Search by canonical concept and approved mappings. Reject incompatible anatomy, negated-only evidence, withdrawn sources and unapproved licenses before ranking. Combine exact aliases, SQLite FTS5/BM25 and optional local semantic results by reciprocal rank. Rerank by site, question focus, symptom overlap, applicable timing, source freshness and novelty. Require minimum relevance and a margin over competing topics calibrated on held-out cases. No generic Pain fallback for a localized query. Return one best passage per concern before adding optional detail.
5. Choose a single unanswered high-value clarification locally. Use approved educational text and immutable passage IDs. The optional model may order eligible IDs or abstain. Validate again before rendering. On timeout or invalid output use only locally eligible evidence. If empty, acknowledge uncertainty, ask a focused question and preserve safety guidance. Separate evidence unavailable, consent disabled, quota exhausted and invalid selection in redacted diagnostics. Keep technical codes out of normal conversation.
6. Example behavior with no cleared evidence, after independent warning checks, would be “You’ve had stomach pain for two days. Where in your abdomen does it hurt most?” For the ear turn, “You mentioned ear pain since this morning. Have you noticed any change in hearing?” Confirm ambiguous timing and avoid carrying over two days. These are draft prompts for review.

## B • Medical knowledge base

Build a versioned, read-only SQLite artifact using the standard library. FTS5 support was confirmed in the workspace Python. Proposed tables cover source rights and version, topic, alias, body group, symptom-to-topic mapping, passage and clarification. Each passage needs a canonical URL, locale, release, hash, usage status and review state. Separate authored language from publisher text. Add a typed coverage report.

Extend topics.py and add knowledge/build.py, knowledge/schema.sql, source manifest and fixture tests. Keep topic-index.json compatible. Use only cleared [sources](sources.md), beginning with synthetic XML fixtures and eligible MedlinePlus fields. No API calls on startup. Validate allowlisted origin, archive size, entity handling, duplicate IDs, language, removed topics and rollback. Reject unknown rights by default. Measure build time, peak memory, disk and load latency before scaling.

**Gate** — repeatable logical content hashes, complete provenance for every enabled passage, rollback after invalid updates, and reviewed mappings or explicit evidence gaps for all ten families. Both incidents must map to specific topic candidates or abstention in fixture tests. No production routing changes in B.

## C • Symptom recognition

Use B's IDs in symptom_processing.py, conversation.py and topics.py. Add bounded site grammar, laterality, plurals, onset variants, clause-scoped negatives, coordinated symptoms and token-level spelling candidates. Preserve raw safety matching independently. Run entirely locally. Add the seven missed emergency variants to regression tests immediately and pair each with educational, negated and historical controls. Test speed at the existing input cap.

**Gate** — both exact incidents and their timing captured, all six explicit negatives preserved, all 24 emergency probes escalate, no original test regression. Block rollout if the new parser suppresses any existing escalation. Schedule safety review here as well as F.

## D • Medical retrieval

Use B and C in evidence.py, providers.py and a proposed knowledge/search.py. Start with exact and FTS5 search. Compare against a local concept graph expansion and optionally a small license-cleared CPU embedding model with precomputed public vectors and linear cosine search. No remote embedding calls or vector server. Measure additional disk, RAM, cold start and p95 latency. Keep semantic ranking only with better held-out relevance and no increase in unrelated citations. Aggregate retry budgets per outbound IP or disable optional live search when coordination is unavailable.

**Gate** — zero generic Pain citations in localized probes, wrong titles and malicious XML rejected, at least 90% recall at three on a separately reviewed answerable set, explicit abstention on every designated no-match fixture. Test stale cache, outage, conflicts and paraphrases.

## E • Conversation and reasoning

Depend on C and D. Update Conversation, advance, extract_details and chat.compose_reply with per-issue slots and question selection. Keep the session repository, owner boundaries and expiry. Use local templates for site, hearing, discharge, severity, associated symptoms and progression. Test corrections, multiple simultaneous concerns, answers without symptom names, different people, expired sessions and topic resets. No extra provider calls for slot-only answers.

**Gate** — all seven follow-ups and four switches pass with no repeated answered field or inherited duration. Retain independent cross-turn warnings. Unknown terms receive clarification without invented facts.

## F • Medical safety expansion

Build on C and E in emergency_detector.py, chatbot_logic.py, prompts.py and docs/medical-safety.md. Maintain a reviewed source, rationale and version per rule. Add contextual warning combinations, contradiction handling and tests for potentially unrelated severity. Use local rules only. Require qualified review before relaxing any existing conservative policy. Test provider-disabled and failing modes with spies proving zero external calls on priority responses.

**Gate** — all 24 emergency and one urgent benchmark expectations met, no downgraded legacy warning, no delayed action, no generated question on priority turns. Report over-escalations separately on reviewed controls. Unreviewed rules stay experimental.

## G • Model and response optimization

Keep the configured default openai/gpt-oss-20b provisionally for constrained selection. The alternative allowlisted model is openai/gpt-oss-120b. Neither can repair evidence removed upstream. Current software reserves estimated bytes plus 1,400 against 7,800/minute, defaults to 20 calls/day and 100,000 budget units, caps the instance token pool at 180,000 and uses a 12-second request timeout plus 60-second quota cooldown. The pool decrements until instance replacement. These are local controls. [Groq limits](https://console.groq.com/docs/rate-limits) vary by organization. Verify free availability and [schema support](https://console.groq.com/docs/structured-outputs) immediately before any comparison. No live latency, free capacity or quality comparison was performed, so no model change is justified.

After D–F, align groq_ai.py, chat.validate_plan and tests around explicit abstain, select and clarify outcomes. Keep consent gating and validated evidence-only output. Compare deterministic selection and both available free models on identical frozen synthetic packets in randomized paired order over multiple days within confirmed limits. Track blinded relevance, unsupported claims, correct abstention, valid schema, timeouts, 429s, successful calls, token usage and p50/p95 elapsed time including failures. Omit unavailable or paid arms and record why.

**Gate** — valid abstention never forces a citation, all eight injected failures remain safe, no uncited medical additions, no consent bypass. Switch only after demonstrated quality gain without safety regression and acceptable measured latency, availability and free capacity.

## H • Presentation

After E–G, update public/chat.js, public/chat.css and the chat template as needed. Render action first on urgent turns, then brief acknowledgment, linked evidence and at most one relevant question otherwise. Keep local mode useful, distinguish unavailable evidence from disabled AI, and preserve source attribution, copy behavior and prototype limitations. No extra calls. Test keyboard, screen reader order, small screens, unsafe links, text escaping and restored replies.

**Gate** — both incident transcripts pass content and display review, priority actions come first, no raw failure codes in ordinary replies and every displayed medical passage links to its source.

## I • Quality evaluation

Freeze these results and version future rubrics separately. Extend tests and docs/phase45a with independent, clinician-reviewed synthetic holdouts, adversarial distractors and multi-turn cases. Separate development and holdout paraphrase families. Run offline CI, isolated auth/RLS and consent regressions, browser tests and optional quota-bounded synthetic provider trials. Publish grouped misses, false escalations, citation entailment, calibration of abstention, latency, availability and resource costs. Report denominators and uncertainty.

**Gate** — 235 original tests plus new suites green, no missed designated warnings or unrelated localized citations, no data isolation regressions, proposed ≥95% required concept recall and ≥90% acceptable questions on the reviewed holdout. Review every remaining safety discrepancy before expanding scope. Passing these gates does not confer clinical validation or authorize Phase 5.
