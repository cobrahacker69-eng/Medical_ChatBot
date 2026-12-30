# Implementation

The Flask account, database and medical processing paths are unchanged. Templates load theme.js before stylesheets and interface.css after route styles. The display script responds to browser theme preference, cross-tab storage and restored pages. A theme-only event avoids reapplying text, motion and contrast fields. Storage failure falls back to the current page.

The page finder uses only existing navigation links and static keywords. Ctrl or Command + K opens it. Arrows move through matches, Enter follows a destination and Escape dismisses the native dialog. Temporary title filtering stays within the authorized conversation list. Closing invalidates outstanding list reads. Document search uses the displayed filename, abbreviated ID, local date and format. Existing measurement search includes tests, units, categories and unresolved status. Care filters apply to the returned facilities, independently of directory order or name sorting.

Account edits show pending changes. Native form guards, provider busy flags, upload progress, extraction, deletion and review feedback preserve the existing operations. Search and chart interactions do not create new medical records. The public reader example deliberately contains a decimal discrepancy and explains rejection.

No dependency, hosted configuration, retention, OCR engine, safety routing or interpretation changes. No external document requests. The account-enabled local command is start-local.ps1 -Accounts -Google.
