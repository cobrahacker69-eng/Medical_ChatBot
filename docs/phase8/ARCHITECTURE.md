# Phase 8 architecture

Baseline 83fa298 on feature/medicare-upgrade. Read alongside [document architecture](../phase6/ARCHITECTURE.md), [safety policy](../medical-safety.md), [database notes](../database.md), [integration security](../phase6-final/SECURITY_REVIEW.md) and [directory provenance](../phase7/README.md). The database guide includes historical milestones. Current account behavior follows accounts.py and workspace.py.

Temporary POST /api/chat checks CSRF, session key, turn ordering, limits and idempotence. It stages state under a single-conversation lock. Conversation.advance runs symptom analysis, complaint routing, cross-turn safety and assessment recording. Chat composes local guidance or a bounded evidence plan. The UI keeps separate fields for guidance, reasons, warnings, questions, actions and citations. Navigation is an enumerated local destination. The renderer creates plain DOM elements and keeps the general answer fallback.

POST /api/summary reads the active complaint from the same locked temporary object. No new table, cookie contents, AI tool or provider. Dashboard review totals read existing temporary records under the registry lock after account verification. The temporary report service still runs bounded document processing separately from chat. No document content is submitted to a language model. No deployment configuration changed.
