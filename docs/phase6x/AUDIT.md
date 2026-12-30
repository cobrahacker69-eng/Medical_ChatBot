# MedInsight AI · Phase 6X local audit

Baseline be87dbf3da4fa765ea17077df2ae6002227a306d on feature/medicare-upgrade. Local demonstration review with synthetic data only. [Implementation](IMPLEMENTATION.md) · [Design](DESIGN_SYSTEM.md) · [Checks](FUNCTIONAL_VERIFICATION.md) · [Measurements](PERFORMANCE.md) · [Open issues](LIMITATIONS.md) · [Recovery](PROGRESS.md).

|Priority|Finding|Outcome|
|---|---|---|
|High|Theme bootstrap followed stylesheets. Callback stylesheet had an unclosed quote.|Load display settings in the head, repair callback markup and version changed cached assets.|
|High|No shared destination finder. Session titles, document list and care listings lacked filters.|Keyboard finder and scoped filtering. No report or conversation contents in global results.|
|High|Duplicate submissions and silent loading states|Guard account submissions, show busy status and restore failed actions. Retain cancellation, expiry and source checks.|
|Medium|Account pages, dashboard, reports and sidebar lacked consistent hierarchy.|Shared surfaces, focus states, guided fictional demo, dashboard actions and compact drawer.|
|Medium|Display preferences and pending account edits lacked feedback.|Real checkboxes, saved display status, unsaved profile and consent messages.|

## Visual comparison

The entry combines landing and sign-in. [Live desktop light](final/entry-1280-light.png) · [desktop dark](final/entry-1280-dark.png) · [phone light](final/entry-390-light.png) · [phone dark](final/entry-390-dark.png) · [report demonstration](final/report-demo.png). Earlier fixture captures have Google unavailable by design. Pink regions in baseline captures are field masks.

|Page|Baseline|Desktop light|Desktop dark|Mobile light|Mobile dark|
|---|---|---|---|---|---|
|dashboard|[Before](before/dashboard1280.png)|[1280](after/dashboard1280.png)|[1280](final/dashboard1280.png)|[390](final/dashboard390.png)|[390](after/dashboard390.png)|
|chat|[Before](before/chat1280.png)|[1280](after/chat1280.png)|[1280](final/chat1280.png)|[390](final/chat390.png)|[390](after/chat390.png)|
|reports|[Before](before/reports1280.png)|[1280](after/reports1280.png)|[1280](final/reports1280.png)|[390](final/reports390.png)|[390](after/reports390.png)|
|care|[Before](before/care1280.png)|[1280](after/care1280.png)|[1280](final/care1280.png)|[390](final/care390.png)|[390](after/care390.png)|
|emergency|[Before](before/emergency1280.png)|[1280](after/emergency1280.png)|[1280](final/emergency1280.png)|[390](final/emergency390.png)|[390](after/emergency390.png)|
|settings|[Before](before/settings1280.png)|[1280](after/settings1280.png)|[1280](final/settings1280.png)|[390](final/settings390.png)|[390](after/settings390.png)|

[Entry baseline](before/sign-in1280.png) · [Drawer baseline](before/drawer.png) · [Drawer dark](after/drawer.png) · [Drawer light](final/drawer.png). The after series preceded the final reduced-motion and preference optimizations. Desktop and phone samples use Chromium viewports, not physical devices.
