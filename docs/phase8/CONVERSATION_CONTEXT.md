# Temporary summary contract

A summary shows the active topic's opening message, extracted duration, severity, progression, location or frequency when present, selected verbatim statements with turn numbers, latest guidance and open question. Quotes preserve earlier statements, including corrections. They are not a reconciled medication or allergy list. Extraction is bounded by the existing 16-turn, 3,800-character temporary thread.

Summary opens a native dialog. A correction up to 400 printable characters can be saved or cleared. It appears above the original information. It is an annotation, never an instruction to the model. To change the assistant's understanding send a correction in chat. Switching active complaints clears the annotation. Saved histories do not get this feature.

The endpoint takes a conversation ID, and edits also require current turn and revision. Server ownership comes from session CSRF context. Access never creates a chat. Deletion, expiry or session loss invalidates access. Summary reads do not renew the timer. Closing or hiding the dialog clears its DOM contents. An already open page can show a prior snapshot until closed. Tests cover cross-session denial, stale edits, deletion, expiry and correction round trip after reload.

Four independent assertions matched opening message, corrected duration and verbatim medicine and allergy statements in one synthetic exchange. Limited examples cannot establish general summary accuracy.
