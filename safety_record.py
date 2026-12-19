"""Internal, bounded decision provenance. Never passed to a model or browser."""
from symptom_processing import RULES_VERSION
from emergency_detector import EMERGENCY_SIGNALS, URGENT_SIGNALS, URGENCY_RANK

SOURCES = {
    "poison exposure":"POISON", "non blanching rash":"SEPSIS",
    "major injury":"HEAD", "dehydration":"WATER", "chemotherapy":"CHEMO",
    "self harm thoughts":"CRISIS", "immediate self harm danger":"CRISIS",
    "pregnancy":"MAT", "postpartum":"MAT", "reduced fetal movement":"MAT",
    "severe bleeding":"ACE", "speech difficulty":"CDC", "facial droop":"CDC",
    "one sided weakness":"CDC", "stroke":"CDC","vision loss":"CDC",
    "child context":"SEPSIS", "immune suppression":"WHO","young infant":"INFANT",
    "sudden hearing loss":"HEARING", "tongue swelling":"ALLERGY",
    "throat tightness":"ALLERGY","facial swelling":"ALLERGY",
}


def record_assessment(state,reply):
    cid = state.active_id
    if state.safety:
        cid = max(state.safety,key=lambda key:URGENCY_RANK[state.safety[key][0]])
    current = cid==state.active_id
    details = state.details if current else state.archived[cid]["details"]
    observations = state.observations if current else state.archived[cid]["observations"]
    person = state.safety[cid][1] if state.safety else state.person
    level = reply["level"]
    reasons = state.safety[cid][2] if state.safety else reply.get("reasons",[])
    signs = {m["symptom"] for m in observations if m["status"] in ("present","uncertain")
             or (m["status"]=="historical" and not m.get("remote_history"))}
    if current and state.safety:
        # Cross-turn combinations can involve a previous complaint of this person.
        for item in state.archived.values():
            if item["person"]==person and item["mode"]=="symptoms":
                for obs in item["observations"]:
                    if obs["status"]=="present" and any(obs["symptom"] in reason.lower() for reason in reasons):
                        signs.add(obs["symptom"])
    if level not in ("urgent","emergency"):
        signs &= set(EMERGENCY_SIGNALS)|set(URGENT_SIGNALS)
    if state.safety:
        for key,description in {**EMERGENCY_SIGNALS,**URGENT_SIGNALS}.items():
            if description in reasons:
                signs.add(key)
    context = {k:v for k,v in details.items() if k in ("age","history","pregnancy","severity",
                                                       "duration","onset","progression","frequency","location")}
    for obs in observations:
        if obs["status"]=="present":
            for k in ("severity","onset","duration","location","progression","frequency"):
                if obs.get(k):
                    context.setdefault(k,obs[k])
    state.assessment = dict(version=RULES_VERSION,level=level,complaint=cid,person=person,
        signs=sorted(signs),reasons=list(reasons),context=context,
        missing=[k for k in ("age","onset","duration","severity","progression") if k not in context],
        action=reply["action"],references=sorted({"POLICY"}|{SOURCES.get(s,"POLICY") for s in signs}),
        outstanding=list(state.safety),uncertainty="Self-report only. Unreported signs remain unknown.",
        self_care="not established")
    state.assessments.append(state.assessment)
    del state.assessments[:-16]
