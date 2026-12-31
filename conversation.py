"""Conversation flow for a short synthetic demo. Never put these objects in cookies."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from threading import Lock
from time import monotonic

import complaint
from chatbot_logic import analyze_symptoms, NEXT_ACTION
from safety_record import record_assessment
from emergency_detector import URGENCY_RANK, chat_warning
from symptom_processing import normalize_text, person_segments
from topics import DRUGS, extend, corrected
from symptom_terms import TOPIC, AMBIGUOUS
from symptom_context import anatomy, PERIOD, FREQUENCY

# Only canonical concepts may leave this module for medical search.
TOPICS = {
    "kidney stones": ("kidney stone", "renal calculi", "nephrolithiasis"),
    "thyroid diseases": ("thyroid", "hyperthyroidism", "hashimoto"),
    "hypothyroidism": ("underactive thyroid", "hypothyrodism"),
    "vitamin b12 deficiency": ("b12 deficiency", "low b12", "vitamin b 12 deficiency"),
    "chronic obstructive pulmonary disease": ("copd",),
    "gastroesophageal reflux": ("gerd",), "polycystic ovary syndrome": ("pcos",),
    "rheumatoid arthritis": ("ra",), "multiple sclerosis": ("ms",),
    "dengue": ("dengue fever",),
    "skin conditions": ("skin condition", "skin problems", "eczema", "rash", "itchy skin"),
    "urinary tract infections": ("urinary tract infection", "uti", "urinary symptoms", "painful urination", "burning when i pee", "it hurts to pee"),
    "migraine": ("migraines", "migrane", "migriane"),
    "insomnia": ("sleep problems", "trouble sleeping", "sleep issues", "cannot sleep", "sleep concerns"),
    "medicines": ("medicine", "medication", "medications", "drug interactions", "drug interaction"),
    "ibuprofen": (), "metformin": (), "acetaminophen": ("paracetamol",),
    "diabetes": ("diabetic",), "asthma": ("asthama",), "high blood pressure": ("hypertension", "htn"),
    "headache": ("headaches",), "cough": ("coughing",), "fever": (),
    "diarrhea": ("diarrhoea",), "nausea and vomiting": ("vomiting", "nausea", "throwing up"),
    "abdominal pain": ("stomach pain", "pain in my stomach", "pain in my abdomen", "tummy pain",
                       "belly pain", "stomach hurts"),
    "ear disorders": ("ear pain", "earache", "pain in my ear", "pain in my ears"),
    "joint disorders": ("joint pain", "painful joints", "pain in my joints"),
    "tooth disorders": ("toothache",), "eye diseases": ("eye discomfort",),
    "breathing problems": ("respiratory symptoms",), "urine and urination": ("urinary discomfort",),
    "back pain": (), "anxiety": (), "depression": (),
    "anemia": ("anaemia",), "arthritis": (), "psoriasis": (), "allergy": ("allergies",),
    "dehydration": (), "pneumonia": (), "influenza": ("flu",), "covid-19": ("covid",),
    "cholesterol": (), "heartburn": (), "constipation": (), "endometriosis": (),
    "sleep apnea": ("sleep apnoea",), "diabetic kidney problems": (), "acne": (),
}
extend(TOPICS)
# These source aliases are ambiguous in ordinary injury and symptom descriptions.
if "cannabis" in TOPICS:
    TOPICS["cannabis"] = tuple(a for a in TOPICS["cannabis"] if a not in {"joint","blunt","grass"})
TOPIC_PATTERNS = {
    key: re.compile(r"\b(?:" + "|".join(re.escape(normalize_text(x)) for x in (key, *aliases)) + r")\b")
    for key, aliases in TOPICS.items()
}
QUESTIONS = {
    "infant_age": "How old is the child in weeks, months or years? If under 3 months with suspected fever, seek urgent medical help now.",
    "side": "Which ear is affected?",
    "loss": "Has your hearing become reduced or gone away?",
    "fever": "Have you experienced fever?",
    "duration": "When did this start, or how long has it been happening?",
    "severity": "How intense is it now — mild, moderate, severe, or a number out of 10?",
    "progression": "Is it improving, staying about the same, or getting worse?",
    "age": "Which age group is affected — child, teen, adult or older adult?",
    "pregnancy": "If relevant, is pregnancy possible? You can skip this.",
    "medications": "Are any medicines relevant? A medicine name alone is enough, or say skip.",
    "history": "Are there relevant existing conditions? You can skip this.",
    "detail": "What are you noticing, and where? Please use a synthetic example.",
    "focus": "What would you like to understand — symptoms, causes or care?",
    "timing": "Which symptoms are present now, and which have stopped?",
    "location": "Where exactly do you feel the pain?",
    "hearing": "Have you noticed any change in hearing with the ear pain?",
    "skin": "Where is the skin change, and has it spread?",
    "spread": "Has the rash spread beyond that area?",
    "temperature": "Have you measured your temperature? If so, what was the reading and unit?",
    "swelling": "Have you noticed swelling or stiffness in that joint?",
    "frequency": "Is this constant or does it come and go?",
    "flank": "Have you also noticed pain in your side or back?",
    "urinary": "Does the discomfort happen when you pass urine, or at other times?",
}
PERSONAL = re.compile(r"\b(i have|i feel|i am|my|i m|experiencing|hurts|since|for \d+|suffering|cannot sleep|i get|i keep)\b")
EDUCATION = re.compile(r"^(?:please )?(?:what|why|how|can|could|is|are|tell me|explain|define|describe|information|learn|help me understand|meaning of)\b")
KNOWN = re.compile(r"\b(?:diagnosed with|diagnosis of|my doctor diagnosed|i have been diagnosed)\b")
FOCUS = {"symptoms": r"symptoms?|signs?", "causes": r"causes?|why|spread|risk factors?",
         "care": r"care|help|manage|treat\w*|prevent\w*|side effects?|do about|should i do|can i do"}
LABELS = {"clinical_review": "Medical consultation", "urgent": "Urgent", "emergency": "Emergency",
          "undetermined": "Undetermined", "information": "General health information"}


@dataclass
class Conversation:
    active_id: int = 1
    archived: dict = field(default_factory=dict)
    events: list = field(default_factory=list)
    transcript: list = field(default_factory=list)
    answered: set = field(default_factory=set)
    person: str | None = None
    safety: dict = field(default_factory=dict)
    assessment: dict = field(default_factory=dict)
    assessments: list = field(default_factory=list)
    turn_kind: str = ""
    observations: list = field(default_factory=list)
    conditions: list = field(default_factory=list)
    evidence_refs: list = field(default_factory=list)
    title: str = "New chat"
    created: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    messages: list = field(default_factory=list)
    turns: list = field(default_factory=list)
    details: dict = field(default_factory=dict)
    topics: list = field(default_factory=list)
    asked: set = field(default_factory=set)
    pending: str = ""
    mode: str = ""
    floor: str = "undetermined"
    reasons: list = field(default_factory=list)
    shared: set = field(default_factory=set)
    last_id: str = ""
    review_note: str = ""
    note_revision: int = 0
    last_input: str = ""
    last_reply: dict = field(default_factory=dict)
    touched: float = field(default_factory=monotonic)
    lock: Lock = field(default_factory=Lock)


def extract_details(state, text, latest):
    normalized = normalize_text(text)
    fields = {
        "duration": r"\b(?:\d+|a|one|two|three|several) (?:minutes?|hours?|days?|weeks?|months?|years?)\b(?! old)",
        "onset": r"\b(?:suddenly|sudden|gradually|yesterday|last night|this morning|from morning|today)\b",
        "progression": r"\b(?:worsening|getting worse|worse|improving|better|stable|unchanged|same)\b",
        "age": r"\b(?:infant|baby|child|teenager|teen|older adult|adult|elderly)\b",
        "history": r"\b(?:history of|diagnosed with|existing condition)\b",
        "medications": r"\b(?:taking|medications?|medicines?|ibuprofen|paracetamol|metformin|aspirin)\b",
    }
    for key, pattern in fields.items():
        match = re.search(pattern, normalized)
        if match:
            state.details[key] = "mentioned" if key in ("medications", "history") else match[0]
    if re.search(r"\b(?:history of|diagnosed with)\b", normalized) or state.pending == "history":
        conditions = [key for key, expr in TOPIC_PATTERNS.items() if expr.search(normalized)]
        if conditions:
            state.details["history"] = ", ".join(conditions[:2]) + " mentioned"
    medicines = re.findall(r"\b(?:ibuprofen|aspirin|metformin|paracetamol|acetaminophen)\b", normalized)
    if medicines:
        state.details["medications"] = ", ".join(medicines[:3]) + " mentioned"
    age = re.search(r"\b(\d{1,3})\s*(?:years? old|yo|yr old)\b", normalized)
    if not age and state.pending == "age":
        age = re.fullmatch(r"(\d{1,3})", normalized)
    if age and int(age[1]) <= 120:
        years = int(age[1])
        state.details["age"] = "child" if years < 13 else "teen" if years < 18 else "adult" if years < 65 else "older adult"
    for field_name, key in (("reported_duration", "duration"), ("reported_severity", "severity")):
        if latest[field_name]:
            state.details[key] = latest[field_name][-1]
    for field_name in ("historical_symptoms", "negated_symptoms", "uncertain_symptoms", "recognized_symptoms"):
        if "pregnancy" in latest[field_name]:
            state.details["pregnancy"] = field_name.split("_")[0]
    if state.pending in ("medications", "history", "pregnancy") and normalized in ("yes", "no", "skip"):
        state.details[state.pending] = normalized
    records = [m for m in latest["mentions"] if m["status"] in ("present","uncertain")]
    if len(records) > 1:
        for key in ("severity","duration","onset","progression","location","side","frequency"):
            state.details.pop(key,None)
    elif records:
        for key in ("duration","onset","frequency","progression","side","location"):
            value = records[0].get(key)
            if value:
                state.details[key] = value
        if state.details.get("duration","").startswith("since ") and records[0].get("onset"):
            state.details.pop("duration")
    elif state.pending:
        location,side = anatomy(normalized)
        if location:
            state.details["location"] = location
        if side:
            state.details["side"] = side
        for name,pattern in (("duration",PERIOD),("frequency",FREQUENCY)):
            match = pattern.search(normalized)
            if match:
                state.details[name] = match[0]


def classify_turn(state, text, latest):
    symptoms = set(latest["recognized_symptoms"])
    earlier = {m["symptom"] for m in state.observations if m["status"] == "present"}
    if re.search(r"\b(?:correction|i meant|actually|sorry i mean)\b",text):
        # A clear change of painful site must not attach the new location
        # to an unrelated prior symptom. Archived safety signals still apply.
        if (len(earlier) == len(symptoms) == 1 and earlier.isdisjoint(symptoms)
                and all(s.endswith(" pain") for s in earlier | symptoms)
                and not re.search(r"\b(?:also|and|too)\b", text)):
            return "new"
        return "correction"
    if EDUCATION.search(text) and not symptoms:
        return "education"
    if re.search(r"\b(?:new issue|new topic|separate issue|new complaint)\b",text):
        return "new"
    if not symptoms:
        return "answer" if state.pending else "continuation"
    if not earlier:
        return "new" if len(state.turns)==1 else "additional"
    if symptoms <= earlier:
        return "continuation"
    if (symptoms.isdisjoint(earlier) and PERSONAL.search(text)
            and not re.search(r"\b(?:also|and|too|now|as well)\b",text)):
        return "new"
    return "additional"


def advance(state, message):
    reply,work = _advance(state,message)
    record_assessment(state,reply)
    return reply,work


def _advance(state, message):
    """Screen each turn alone and together. Preserve the highest concern across turns."""
    original = message
    text = normalize_text(message).strip(".!?")
    if state.pending=="infant_age" and re.fullmatch(r"(?:one|two|1|2) (?:weeks?|months?)",text):
        message=text+" old"
    if state.pending in ("loss","fever") and text in ("yes","no"):
        message = ("" if text=="yes" else "no ") + ("hearing loss" if state.pending=="loss" else "fever")
    if state.pending == "severity" and re.fullmatch(r"10|\d", text):
        message = text + "/10"
    if state.pending == "pregnancy" and text == "yes":
        # The question asks about possibility, not confirmed pregnancy.
        message = "possibly pregnant"
    latest = analyze_symptoms(message)
    kind = classify_turn(state,text,latest)
    education = bool(EDUCATION.search(text) and not PERSONAL.search(text)
                     and not re.search(r"\b(?:it|that|this|they|them|these|those)\b",text)
                     and (any(expr.search(text) for expr in TOPIC_PATTERNS.values())
                          or text.startswith(("what is ","explain ","define "))))
    state.turn_kind = complaint.route(state,text,latest,kind,education)
    mixed = person_segments(text)
    if mixed:
        # Never attribute a mixed report to the first named relative.
        state.person = None
    if state.turn_kind=="resume" and text.startswith(("back to ","return to ")):
        message = re.sub(r"^(back|return) to ","",text)
        text = message
        latest = analyze_symptoms(message)
    state.transcript.append(original)
    state.turns.append(message)
    combined = analyze_symptoms(". ".join(state.turns))
    # Preserve cross-complaint warning combinations for the same reporter.
    owners = {cid:item["person"] for cid,item in state.archived.items()}
    owners[state.active_id] = state.person
    history = [event.get("assessment",turn) for turn,event in zip(state.transcript,state.events)
               if (owners[event["complaint"]] or "self") == (state.person or "self")
               and event["kind"] not in ("education","nonmedical","greeting","mixed")] + [message]
    safety = analyze_symptoms(". ".join(history)) if history != state.turns else combined
    warning = chat_warning(history, safety) or chat_warning(state.turns, combined)
    if warning:
        state.floor, state.reasons = "emergency", [warning]
    for assessment in (latest, combined):
        level = assessment["urgency_level"]
        if URGENCY_RANK[level] >= URGENCY_RANK[state.floor]:
            state.floor, state.reasons = level, assessment["urgency_reasons"]
    if (safety["urgency_level"] in ("urgent","emergency")
            and not any(level==safety["urgency_level"] for level,_,_,_ in state.safety.values())
            and URGENCY_RANK[safety["urgency_level"]] > URGENCY_RANK[state.floor]):
        state.floor, state.reasons = safety["urgency_level"], safety["urgency_reasons"]
    if state.floor in ("urgent","emergency"):
        action = combined["recommended_next_action"] if combined["urgency_level"]=="urgent" else "Seek prompt professional assessment today."
        if "young infant" in latest["recognized_symptoms"] and "fever" in combined["recognized_symptoms"]:
            action = "Contact an urgent medical service now for assessment of the infant."
        state.safety.setdefault(state.active_id, (state.floor,state.person,state.reasons,action))
        if "self harm thoughts" in latest["recognized_symptoms"] and state.floor=="urgent":
            state.safety[state.active_id]=(state.floor,state.person,state.reasons,latest["recommended_next_action"])
        if state.floor=="emergency":
            state.safety[state.active_id] = (state.floor,state.person,state.reasons,action)
    if state.safety:
        level,who,reasons,action = max(state.safety.values(),key=lambda entry:URGENCY_RANK[entry[0]])
        stamp = datetime.now(timezone.utc).isoformat()
        state.events.append(dict(time=stamp,complaint=state.active_id,
                                 person=state.person,kind=state.turn_kind))
        state.observations.extend(dict(m,time=stamp,turn=len(state.events)) for m in latest["mentions"][:12])
        del state.observations[:-48]
        state.pending = ""
        crisis = any("self-harm" in reason for _,_,items,_ in state.safety.values() for reason in items)
        if level=="urgent":
            return dict(level=level,label=LABELS[level],action=action,
                        answer="",summary="",reasons=reasons[:2],warnings=[],sources=[],question="",mode="safety",notice="",crisis=crisis),None
        reminder = "Earlier warning still applies. " if state.floor!="emergency" else ""
        if who and who.startswith("my "):
            reminder += "This warning concerns your " + who[3:] + ". "
        return {"level": "emergency", "label": LABELS["emergency"],
                "action": NEXT_ACTION["emergency"], "crisis":crisis,
                "answer": reminder + " ".join(reasons[:2]), "warnings": ["Ask someone nearby to help if possible. Follow emergency service instructions."],
                "sources": [], "question": "", "mode": "safety", "notice": "", "summary": ""}, None

    if mixed:
        state.events.append(dict(time=datetime.now(timezone.utc).isoformat(),complaint=state.active_id,
                                 person=None,kind="mixed"))
        state.pending=""
        return dict(level=state.floor,label=LABELS[state.floor],action=combined["recommended_next_action"],
                    summary="",answer="You mentioned more than one person. I need to keep their symptoms separate.",
                    question="Who needs help first, and what are their symptoms?",sources=[],
                    warnings=[],mode="local",notice=""),None
    if text in ("hi", "hello", "hey", "help", "what can you do"):
        state.events.append(dict(time=datetime.now(timezone.utc).isoformat(),complaint=state.active_id,person=None,kind="greeting"))
        return dict(level="information", label=LABELS["information"], action="", summary="",
                    answer="Hello. I can explain a health topic or walk through a synthetic symptom example.",
                    question="What would you like to explore?", sources=[], warnings=[],
                    mode="local", notice=""), None
    if re.search(r"\b(?:weather|football|stock market|tell me a joke|write code)\b",text) and not latest["mentions"]:
        state.events.append(dict(time=datetime.now(timezone.utc).isoformat(),complaint=state.active_id,
                                 person=state.person,kind="nonmedical"))
        return dict(level="information",label=LABELS["information"],action="",summary="",
                    answer="I can help with health information. You can return to your earlier concern.",
                    question="",sources=[],warnings=[],mode="local",notice=""),None

    before = state.details.copy()
    if state.turn_kind=="additional" and latest["recognized_symptoms"]:
        for key in ("severity","duration","onset","progression","location","side","frequency"):
            state.details.pop(key,None)
    extract_details(state, message, latest)
    allergy_report = bool(re.fullmatch(r"(?:i am|i'm|im) allergic to [a-z -]+[.!]?", original, re.I))
    if allergy_report:
        if "medications" in before:
            state.details["medications"] = before["medications"]
        else:
            state.details.pop("medications", None)
    if text in ("left","right","both") and state.pending in ("side","hearing","location"):
        state.details["side"] = text
    if "yesterday" in text and ("not " in text or state.turn_kind=="correction"):
        state.turn_kind="correction"
        state.details.pop("duration",None)
        for m in state.observations:
            if m["status"]=="present" and len(state.observations)==1:
                m["duration"]=None
    complaint.update(state,latest,text,before)
    if message!=original:
        state.events[-1]["assessment"]=message
    if len(state.turns)>1:
        for field,status in (("recognized_symptoms","present"),("negated_symptoms","negated"),("historical_symptoms","historical")):
            combined[field] = list(dict.fromkeys(m["symptom"] for m in state.observations if m["status"]==status))
    absent = set(combined["negated_symptoms"] + combined["historical_symptoms"])
    state.topics = [t for t in state.topics if t not in {TOPIC.get(a,a) for a in absent}]
    hits = []
    state.conditions = []
    for key, regex in TOPIC_PATTERNS.items():
        match = regex.search(text)
        if not match:
            continue
        if key not in TOPIC.values() and key not in DRUGS.values() and key not in ("medicines","pain"):
            prefix = text[:match.start()]
            status = ("denied" if re.search(r"\b(?:never had|no|without|do not have) $",prefix) else
                      "reported diagnosis" if KNOWN.search(text) else
                      "question" if EDUCATION.search(text) or "?" in message else "mentioned")
            state.conditions.append((key,status))
            if status == "denied":
                continue
        symptom = {"ear disorders":"ear pain", "joint disorders":"joint pain"}.get(key, key)
        if (match and symptom not in absent and match[0] not in absent
                and not re.search(r"\b(?:no|not|without|denies) (?:a |any )?$", text[:match.start()])):
            hits.append((match.start(), -len(match[0]), key))
    topics = []
    end = 0
    for start, negative_size, key in sorted(hits):
        if start >= end:
            if key == "pain":
                continue
            topics.append(key)
            end = start - negative_size
    correction = ""
    # Canonical symptom routes take priority over broad catalog aliases.
    if not EDUCATION.search(text) and not KNOWN.search(text):
        for m in latest["mentions"]:
            key = TOPIC.get(m["symptom"])
            if m["status"] != "present" or not key or key not in TOPICS:
                continue
            if key == "joint disorders" and re.search(r"\b\w+ joint (?:aches|hurts)\b",m["phrase"]):
                continue  # retain clarification for compound sites containing ambiguous "joint"
            if key == "urine and urination" and "urinary tract infections" in topics:
                continue
            if key == "skin conditions" and "rashes" in topics:
                continue
            if key not in topics:
                topics.append(key)
    if "skin conditions" in topics and "itching" in topics and "rash" in latest["recognized_symptoms"]:
        topics.remove("itching")
    if not topics and not absent and not state.conditions and (EDUCATION.search(text) or not state.mode):
        topics = corrected(text, TOPICS)
        if topics:
            correction = f"I interpreted the spelling as {topics[0]}. Please correct me if that’s wrong. "
    if latest["negated_symptoms"]:
        state.topics = [key for key in state.topics if key not in absent]
    if allergy_report:
        topics = [key for key in topics if key not in DRUGS.values()]
    drugs = [key for key in topics if key in DRUGS.values()]
    current = set(latest["recognized_symptoms"]) - {"pregnancy"}
    history = bool(re.search(r"\b(?:i take|i took|taking|on medication|prescribed|started taking)\b", text))
    if EDUCATION.search(text) and not current:
        history = False
    symptom_turn = bool(current and (history or PERSONAL.search(text) or not EDUCATION.search(text)))
    drug_question = bool(drugs and not symptom_turn and not history and
                         (EDUCATION.search(text) or state.pending != "medications"))
    if drug_question and "medications" not in before:
        state.details.pop("medications", None)
    if drugs and (history or symptom_turn or state.pending == "medications"):
        state.details["medications"] = ", ".join(drugs) + " mentioned"
    if symptom_turn or (drugs and not drug_question):
        topics = [t for t in topics if t not in DRUGS.values() and t != "medicines"]
        state.topics = [t for t in state.topics if t not in DRUGS.values() and t != "medicines"]
    elif drug_question:
        topics = drugs
    focus = next((key for key, regex in FOCUS.items() if re.search(r"\b(?:" + regex + r")\b", text)), "")
    if EDUCATION.search(text) and not topics and not focus and not re.search(r"\b(it|they|that|this|these|those|them)\b", text):
        state.topics = []
    if topics and (symptom_turn or EDUCATION.search(text) or state.pending not in ("history", "medications")):
        if topics[:3] != state.topics:
            state.asked.discard("focus")
        state.topics = topics[:3]
    if symptom_turn or (drugs and not drug_question):
        state.mode = "symptoms"
    elif drug_question:
        state.mode = "education"
    elif KNOWN.search(text) and not (set(latest["recognized_symptoms"]) - set(topics)):
        state.mode = "diagnosed"
    elif EDUCATION.search(text) and not PERSONAL.search(text) and not latest["negated_symptoms"]:
        state.mode = "education"
    elif PERSONAL.search(text) or latest["recognized_symptoms"] or latest["negated_symptoms"]:
        state.mode = "symptoms"
    elif not state.mode or state.mode == "clarify" or (topics and state.mode == "education"):
        state.mode = "education" if topics else "clarify"
    educational = state.mode in ("education", "diagnosed") and URGENCY_RANK[state.floor] < 2
    if not educational and state.mode in ("education", "diagnosed"):
        state.mode = "symptoms"
    level = "information" if educational and state.topics and state.floor == "undetermined" else state.floor
    details = state.details
    known = combined["recognized_symptoms"]
    summary = []
    if not educational:
        for key, label in (("recognized_symptoms", "You mentioned"), ("negated_symptoms", "Reported absent"),
                           ("historical_symptoms", "Past"), ("uncertain_symptoms", "Unclear")):
            if combined[key]:
                summary.append(label + " — " + ", ".join(combined[key]))
        summary.extend(f"{'Hearing change' if k=='hearing' else k.capitalize()} — {v}" for k, v in details.items() if v != "skip")
        if len(state.observations)>1:
            for record in state.observations:
                values = [record.get(k) for k in ("side","location","onset","duration","severity","frequency")]
                if any(values):
                    summary.append(record["symptom"].capitalize()+" — "+", ".join(filter(None,values)))
        people = {m.get("person") for m in state.observations} - {None,"self"}
        if people:
            summary.append("Reported for — "+", ".join(sorted(people)))
    # Limit outbound descriptors. Even a number posing as a duration can be an identifier.
    filtered = {k: v for k, v in details.items() if not re.search(r"\d{4}", v)}
    # A short answer such as "two days" updates the assessment without another
    # medical search or a distracting repeat of the definitions.
    search_topics = state.topics if educational or topics or focus else []
    if educational and "dengue" in search_topics and "dengue fever" in text:
        search_topics = [t for t in search_topics if t!="fever"]
    context = dict(intent=state.mode, topics=state.topics, search_topics=search_topics, focus=focus or "overview",
                   symptoms=known, negated=combined["negated_symptoms"], past=combined["historical_symptoms"],
                   details=filtered, turn=len(state.turns))
    context["observations"] = [{k:m.get(k) for k in ("symptom","status","location","side","system",
                                                     "duration","onset","associated","aggravating")}
                               for m in state.observations[-12:]]
    if educational:
        drug = set(state.topics) & {*DRUGS.values(), "medicines"}
        candidates = ["focus"] if state.topics and not focus and not drug else []
        if not state.topics:
            candidates = ["detail"]
    elif not known and not state.topics:
        candidates = ["detail"]
    else:
        candidates = ["duration", "severity", "progression", "age"]
        if "child context" in known and "fever" in known:
            candidates.insert(0,"infant_age")
        if "ear pain" in known and "hearing loss" not in known:
            candidates[:0] = ["hearing","side"]
            if details.get("hearing")=="yes":
                candidates.insert(0,"loss")
        if "cough" in known and "fever" not in known and "fever" not in absent:
            candidates.insert(2,"fever")
        if "joint pain" in known:
            candidates.insert(2,"frequency")
        if "rash" in known and "skin" not in state.asked:
            candidates.insert(0, "spread" if "location" in details else "skin")
        if "abdominal pain" in known and "right lower abdominal pain" not in known:
            site = details.get("location","")
            if site in ("stomach","tummy","belly","abdomen","abdominal",""):
                candidates.insert(0,"location")
            else:
                candidates.insert(0,"severity")
        if "joint pain" in known and "swelling" not in known and "joint stiffness" not in known:
            candidates.insert(1,"swelling")
        if "painful urination" in known and "flank pain" not in known:
            candidates.insert(1,"flank")
        if "urinary discomfort" in known and "painful urination" not in known:
            candidates.insert(0,"urinary")
        if len(known)==1 and "duration" in details and len(state.turns)==1:
            if "fever" in known:
                candidates.insert(0,"temperature")
            if "cough" in known:
                candidates.insert(0,"progression")
        if set(known) & {"abdominal pain", "bleeding", "painful urination"}:
            candidates.append("pregnancy")
        if "medicines" in state.topics or "rash" in known:
            candidates.append("medications")
        candidates.append("history")
    if combined["historical_symptoms"] or any("both reports" in line for line in combined["uncertainty"]):
        candidates = ["timing"]
    options = [k for k in candidates if k not in details and k not in state.asked]
    if options[:1]==["loss"]:
        options=["loss"]
    if candidates[:1]==["location"] and "location" not in state.asked and "location" not in options:
        options.insert(0,"location")
    if "onset" in details and details["onset"] not in ("suddenly","sudden","gradually"):
        options = [k for k in options if k != "duration"]
    if state.pending and (text in ("hmm","maybe","not sure","unsure","i don't know","i do not know")
                          or text in ("yes","no") and state.pending in ("duration","severity","location","side")):
        options = [state.pending]
        context["search_topics"] = []
    if level == "urgent":
        options = []
    intro = ""
    if state.mode == "diagnosed":
        intro = "You mentioned a diagnosis. I can explain the topic and help you prepare questions for your clinician."
    elif state.mode == "clarify" and not known:
        intro = "I couldn’t identify that term. Could you spell it out or give a little context?"
        options = []
    elif not educational:
        intro = " ".join(combined["educational_explanations"][:1])
        if not intro:
            intro = "I can help sort through the details, but this description alone can’t establish a cause."
    if state.mode == "diagnosed" and not state.topics:
        intro = "I couldn't identify the reported diagnosis. Could you check the spelling?"
    if not topics and not current and not absent and re.search(r"\bpain\b", text) and level != "urgent":
        intro = "There isn't enough specific evidence to explain this pain."
        options = ["location"]
        context["search_topics"] = []
    elif not topics and not current and not absent and set(text.split()) & AMBIGUOUS and level != "urgent":
        intro = "Could you describe the sensation and where you notice it?"
        options = []
        context["search_topics"] = []
    if combined["uncertainty"] and not educational and not combined["uncertainty"][0].startswith("No complete"):
        intro += " " + combined["uncertainty"][0]
    if intro in state.shared:
        intro = ""
    else:
        state.shared.add(intro)
    if not educational and len(state.turns) > 1:
        changed = [k for k, value in details.items() if before.get(k) != value]
        if changed:
            update = ", ".join(f"{'hearing change' if k=='hearing' else k} ({details[k]})" for k in changed)
            intro = ("Thanks, I’ve noted " + update + ". " + intro).strip()
        elif not intro and not latest["recognized_symptoms"]:
            intro = "I couldn’t reliably interpret that detail. Please restate it with the symptom it refers to."
    if not intro and not educational:
        intro = "I’m keeping the previous details in mind. I can’t determine the cause from this conversation."
    action = "" if level == "information" else combined["recommended_next_action"]
    if state.turn_kind=="resolution":
        intro = "Thanks for clarifying that the symptom has stopped. I can’t establish what caused it."
        context["search_topics"] = []
        options = []
    if level == "clinical_review" and not educational:
        if details.get("progression") in ("worse", "getting worse", "worsening"):
            action = "Contact a healthcare professional about the worsening symptoms. If they become severe or worsen rapidly, seek emergency help now."
        elif "duration" in details:
            action = "Arrange a clinical review. Tell the clinician how long this has lasted and what has changed since it began."
        else:
            action = "Arrange a clinical review. Note when the symptoms began and whether they started together."
    if level == "urgent" and combined["urgency_level"] != "urgent":
        action = "Seek prompt professional assessment today."
    reply = dict(level=level, label=LABELS[level], answer=correction + intro, summary=" · ".join(summary),
                 reasons=state.reasons[:2] if not educational or level == "clinical_review" else [],
                 action=action, question="", warnings=combined["safety_warnings"][1:3] if not educational else [],
                 mode="local", notice="", sources=[])
    if level == "urgent":
        reply.update(answer="", warnings=[], summary="", mode="safety")
        return reply, None
    return reply, (context, options)
