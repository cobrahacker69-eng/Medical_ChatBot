# Atelier integration

Retained the accepted templates, visual system, animations and Flask/Jinja application. The review covered the eleven modified frontend files and three added Atelier assets, plus the settings redirects in workspace.py. All 28 distinct static references discovered by the template and CSS scan resolved locally.

- Studio and Atelier now share one pointer listener and animation-frame budget. Fine-pointer, visibility, motion preferences and cleanup still apply. The gradient fallback and control colors give the contrast probe an opaque base. Hidden search matches stay hidden.
- Large text and the text-size selector now use consistent state. Settings navigation restores the active section. Theme and preview controls share the actual preference. The temporary manager reuses the existing session-owned history element.
- A saved conversation no longer labels itself temporary. Enter and Ctrl/Cmd+Enter behavior follow the saved preference.
- The callback removes query material, rejects empty and repeated codes before token exchange, retains CSRF and state handling, stops indefinite motion at terminal states and redirects only after authenticated success. No animation timer blocks the redirect.
- A regression caught missing wording that medical safeguards cannot be disabled. The assurance was restored. Consent changes return to /settings#data and purge returns to /settings#manage. This fixed a reproducible return to the wrong panel after withdrawal.
- Historical browser scripts remain unchanged. The new replay targets the actual dashboard action and settings panels. The earlier timeout on an obsolete dashboard link was a replay mismatch. The hidden post-withdrawal controls were an application defect.

[Dashboard](final/dashboard1280-light.png) · [Chat](final/chat390-dark.png) · [Settings](final/settings1280-light.png) · [Callback cancellation](final/callback-390-dark.png) · [Comparison](checks/screens/compare-1280.png)
