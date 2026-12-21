# Reports workspace proposal

No interface or navigation changes in 6A. Current references include [mobile Reports in dark mode](screens/reports-390-dark.png), [desktop Reports in light mode](screens/reports-1280-light.png), [mobile Timeline](screens/timeline-390-light.png) and [saved entries](screens/persistence/timeline.png). The Saved timeline button in these images belongs to the disposable synthetic workspace.

## Information hierarchy

- Keep templates/base.html, existing sidebar route, dashboard shortcuts and header emergency access. Reports starts with the existing session summaries, empty state and gated Saved Timeline link. Keep “Open full chat” scoped to temporary chats. Preserve /timeline, its filter and its separate whole-conversation deletion.
- Only after a functioning service is authorized, add a temporary documents section. Upload Report explains supported types, caps, local processing, expiry and deletion before selection. Include a labeled file control, explicit submission, progress, cancel, safe rejection and retry with a fresh submission.
- Active Report lists neutral filenames, status, expiration time and Delete report. Give each card an accessible distinguishing label using its position and receipt time. Make switching and deleting separate actions. Confirmation names the document and dependent comparisons. Show immediate revocation and separate cleanup status.
- Extracted Results shows page anchors, exact values, units, printed ranges, laboratory flags, warnings and a separate correction column. Link each row to the source region. Require confirmation or exclusion of unresolved rows. Report Overview labels the source, corrections, calculated comparisons, education, limitations, verified references and questions separately.
- Ask About Report opens a bounded thread for the selected reviewed revision with a temporary label and emergency access. Never merge into ordinary chat. Compare Reports requires a second owned reviewed source. Show dates, units and limitations. Explain unavailability when an input cannot be aligned. Hide controls for unimplemented features.

## Layout and interaction

Desktop uses a two-column preview and results grid with min-width zero on both panes. Keep an inert page image, page selector, zoom and source text alternative in the left pane. On the right show review cards and an accessible results table. Place overview and conversation below review, with the selected report and delete action visible. Never embed an active original. Do not open previews in publicly addressable tabs.

At the public/shell.js 980 px drawer breakpoint use a single column, jump links to preview, results, overview and questions, and a visible delete action outside collapsed panels. At the workspace.css 600 px breakpoint stack each row with repeated headings. Wrap long units and names, constrain zoom to the preview, preserve page scroll and avoid horizontal page overflow. Restore focus after switching between source and result, closing confirmations or deleting. Announce progress politely, errors immediately and never communicate uncertainty by color alone.

Reuse theme.js prepaint, theme.css Segoe UI/system fonts, --ink, --muted, --paper, --panel, --line, --field, --focus, --solid, --warning and --danger with paired backgrounds. Reuse style.css .panel and .primary, member.css report presentation, chat.css reply layout, controls.html token and confirm macros and workspace.js keyboard behavior. Preserve reduced motion, large type, contrast and both themes. Persist display choices only. Use escaped Jinja output and textContent. No raw HTML, clickable file-supplied references, automatic clipboard copies or browser persistence. Test 320–1600 px and keyboard-only flows before enabling.
