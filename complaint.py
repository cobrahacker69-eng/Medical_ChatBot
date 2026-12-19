"""Session-only complaint routing. Never serialize this state into provider requests."""
import re
from datetime import datetime, timezone

from symptom_context import TRIGGER


FIELDS = ("turns", "observations", "conditions", "evidence_refs", "details", "topics",
          "asked", "pending", "mode", "floor", "reasons", "shared", "person", "answered")
FAMILY = re.compile(r"\bmy (brother|sister|mother|father|baby|toddler|son|daughter|child|wife|husband|friend|dad|mom)\b")
RETURN = re.compile(r"\b(?:back to|return to|earlier|previous (?:issue|problem)|as i said)\b")
RESOLUTION = re.compile(r"\b(?:anymore|no longer|resolved|gone now|went away|has stopped)\b")


def switch(state, target=None):
    state.archived[state.active_id] = {key:getattr(state,key) for key in FIELDS}
    if target is None:
        state.active_id = len(state.archived)+1
        fresh = type(state)()
        values = {key:getattr(fresh,key) for key in FIELDS}
    else:
        state.active_id = target
        values = state.archived.pop(target)
    for key,value in values.items():
        setattr(state,key,value)


def route(state, text, latest, kind, education):
    family = FAMILY.search(text)
    person = family[0] if family else "self" if re.search(r"\b(?:i have|i feel|my)\b",text) else None
    if not family and re.search(r"\bmy (?:one|two|1|2) (?:weeks?|months?) old\b",text):
        person="my infant"
    symptoms = latest["recognized_symptoms"]
    if family and "not mine" in text and state.observations:
        state.person = person
        for m in state.observations:
            m["person"] = person
        if state.active_id in state.safety:
            level,_,reasons,action=state.safety[state.active_id]
            state.safety[state.active_id]=(level,person,reasons,action)
        return "correction"
    # Explicit self-reference after a relative must not fill the relative's
    # pending fields, even when the new wording is not recognized.
    if person == "self" and state.person and state.person != person and text.startswith("my own "):
        kind = "new"
    if state.archived and (RETURN.search(text) or
            (state.mode == "education" and not education and (symptoms or re.match(
                r"^(?:right|left|mild|moderate|severe|yes|no|yesterday|\w+ days?)$",text)))):
        for cid,item in reversed(state.archived.items()):
            if item["mode"] != "symptoms" or person and person != item["person"]:
                continue
            if symptoms and not any(m["symptom"] in symptoms for m in item["observations"]):
                continue
            switch(state,cid)
            return "resume"
    if state.turns and (kind == "new" or education or
            (person and state.person and person != state.person and symptoms)):
        switch(state)
        kind = "education" if education else "new"
    if person and (symptoms or family or "diagnosed" in text):
        state.person = person
    if not state.person and symptoms and not education:
        state.person = "self" if re.search(r"\bi\b",text) else None
    return kind


def update(state, latest, text, before):
    stamp = datetime.now(timezone.utc).isoformat()
    event = dict(time=stamp, complaint=state.active_id, kind=state.turn_kind,
                 person=state.person, question=state.pending)
    state.events.append(event)
    records = state.observations
    for m in latest["mentions"]:
        m.update(time=stamp, turn=len(state.events))
        if state.person and m.get("person") in (None,"self","he","she"):
            m["person"] = state.person
        if RESOLUTION.search(text) and len(latest["mentions"]) == 1:
            m.update(status="historical", resolved=True)
        previous = next((r for r in reversed(records) if r["symptom"] == m["symptom"]),None)
        if previous and (state.turn_kind in ("correction","resume") or previous["status"] != m["status"]):
            if state.turn_kind in ("correction","resume"):
                for k in ("duration","onset","severity","side","location"):
                    if not m.get(k):
                        m[k] = previous.get(k)
            records.remove(previous)
        records.append(m)
    active = [m for m in records if m["status"]=="present"]
    if len(active)==1 and not latest["mentions"] and RESOLUTION.search(text):
        active[0].update(status="historical",resolved=True)
    trigger = TRIGGER.search(text)
    if trigger and len(active)==1:
        state.details["aggravating"] = trigger[0]
    if state.pending and text in ("yes","no") and state.pending in (
            "hearing","spread","swelling","flank","fever"):
        state.details[state.pending] = text
    changed = {k:v for k,v in state.details.items() if before.get(k)!=v}
    state.answered.update(changed)
    event["changes"] = changed
    if len(active)==1:
        for key in ("location","side","onset","duration","frequency","progression","severity","aggravating"):
            if key in changed:
                active[0][key] = changed[key]
    if not any(m["status"]=="present" for m in records) and any(m.get("resolved") for m in records):
        state.evidence_refs = []
        state.turn_kind = event["kind"] = "resolution"
    del records[:-48]
