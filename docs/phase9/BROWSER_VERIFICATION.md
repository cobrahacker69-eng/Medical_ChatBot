# Browser evidence

[Live loopback results](live.json) from tests/phase9_live.cjs cover readiness, keyboard Google entry with Supabase authorize destination and PKCE challenge, guest emergency chat, clearing and care search (864 Bengaluru hospitals). Google navigation was intercepted before external completion. Zero recorded page errors. [Desktop](desktop.png) and [mobile](mobile.png) captures use synthetic data.

After restart /readyz returned true and sign-in included Google. Fresh Chromium visits to / returned 200 and rendered 4709 and 4714 characters at widths 390 and 1366 respectively without horizontal overflow.

[Local browser matrix](after.json) used tests/phase9_browser.py and tests/phase9.cjs with synthetic account state. Nine routes covering home/chat, dashboard, reports, care, emergency, settings, notice, assessment and guest sign-in × light, warm, dark, midnight and system × two widths gave 90 layouts. No recorded page errors or overflow. Summary and privacy interactions, keyboard actions and reduced motion exercised. This checks representative controls and geometry. It does not establish full accessibility compliance or fresh hosted account completion.
