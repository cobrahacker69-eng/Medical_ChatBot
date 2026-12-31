"""Read-only projection of a temporary thread, plus a separate user annotation."""
import re

NAV = re.compile(
    r"(?:please )?(?:find|show|open|locate|search for|help me review|review|upload)"
    r"(?: me)?(?: a| my| the)?(?: nearby| nearest)? "
    r"(clinics?|hospitals?|medical care|(?:lab|medical|blood test) reports?)"
    r"(?: near me| nearby| in bengaluru)?[.?!]?", re.I)

READING = {"wrist", "ear"}


def navigation(message):
    match = NAV.fullmatch(" ".join(message.split()))
    if not match:
        return None
    noun = match[1].lower()
    if "report" in noun:
        return "reports", ("Open Medical reports after signing in. Review each value against the "
                           "original document. This tool cannot interpret your results clinically.")
    kind = "clinic" if noun.startswith("clinic") else "hospital" if noun.startswith("hospital") else "care"
    return kind, ("Search the Bengaluru directory by area, or choose Use my location there. "
                  "Confirm services with the facility. In an emergency call local services immediately.")


def background(state):
    # A background link is never a citation for the assessment or a model input.
    for item in reversed(state.observations):
        if item["turn"] != len(state.transcript) or item["status"] != "present":
            continue
        site = (item.get("location") or "").rstrip("s")
        if item["symptom"] == "ear pain":
            site = "ear"
        if site in READING:
            return site


def project(state):
    notes = []
    for i, (message, event) in enumerate(zip(state.transcript, state.events), 1):
        if event.get("complaint") != state.active_id:
            continue
        # Preserve negations, corrections and attribution. Do not infer a medication list.
        if re.search(r"\b(?:allerg\w*|taking|take|medication|medicine|stopped|actually|correction|instead)\b", message, re.I):
            notes.append(dict(turn=i, text=message))
    last = state.last_reply or {}
    return dict(turn=len(state.transcript), revision=state.note_revision,
                concern=next((msg for msg, event in zip(state.transcript, state.events)
                              if event.get("complaint") == state.active_id), ""),
                details={k: str(state.details[k]) for k in
                         ("duration", "severity", "progression", "location", "frequency")
                         if state.details.get(k)},
                notes=notes, correction=state.review_note, question=last.get("question", ""),
                action=last.get("action", ""))
