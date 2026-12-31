# Care guidance

A strict request for hospitals or clinics opens /care with only kind=hospital or kind=clinic. General navigation opens /care. The user selects location there. Search details, report values and chat are absent from navigation parameters. No appointment booking, dispatch, travel times or capability claims. The existing map requires a separate explicit action.

Report navigation leads to /reports with sign-in required. The assistant cannot interpret measurements or treat a user-confirmed transcription as clinical verification. The dashboard counts only active unconfirmed and unrejected rows for the current user, session and document binding. Expired items are pruned. A separate session for the same synthetic user did not see the count.

Emergency and urgent pathways retain priority guidance. A synthetic user asking to find a clinic while reporting crushing chest pressure received emergency handling without a navigation shortcut.
