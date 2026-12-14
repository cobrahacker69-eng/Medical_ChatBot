"""Conversation flow for a short synthetic demo. Never put these objects in cookies."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from threading import Lock
from time import monotonic

from chatbot_logic import analyze_symptoms
from emergency_detector import URGENCY_RANK, chat_warning
from symptom_processing import normalize_text
from topics import DRUGS, extend, corrected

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
    "abdominal pain": ("stomach pain",), "back pain": (), "anxiety": (), "depression": (),
    "anemia": ("anaemia",), "arthritis": (), "psoriasis": (), "allergy": ("allergies",),
    "dehydration": (), "pneumonia": (), "influenza": ("flu",), "covid-19": ("covid",),
    "cholesterol": (), "heartburn": (), "constipation": (), "endometriosis": (),
    "sleep apnea": ("sleep apnoea",), "diabetic kidney problems": (), "acne": (),
}
extend(TOPICS)
TOPIC_PATTERNS = {
    key: re.compile(r"\b(?:" + "|".join(re.escape(normalize_text(x)) for x in (key, *aliases)) + r")\b")
    for key, aliases in TOPICS.items()
}
QUESTIONS = {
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
    "location": "Where do you feel the pain?",
    "skin": "Where is the skin change, and has it spread?",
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
    last_input: str = ""
    last_reply: dict = field(default_factory=dict)
    touched: float = field(default_factory=monotonic)
    lock: Lock = field(default_factory=Lock)


def extract_details(state, text, latest):
    normalized = normalize_text(text)
    fields = {
        "duration": r"\b(?:\d+|a|one|two|three|several) (?:minutes?|hours?|days?|weeks?|months?|years?)\b(?! old)",
        "onset": r"\b(?:suddenly|sudden|gradually|yesterday|last night|this morning|today)\b",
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


def advance(state, message):
    """Screen each turn alone and together. Preserve the highest concern across turns."""
    text = normalize_text(message).strip(".!?")
    if state.pending == "severity" and re.fullmatch(r"10|\d", text):
        message = text + "/10"
    if state.pending == "pregnancy" and text == "yes":
        # The question asks about possibility, not confirmed pregnancy.
        message = "possibly pregnant"
    latest = analyze_symptoms(message)
    state.turns.append(message)
    combined = analyze_symptoms(". ".join(state.turns))
    warning = chat_warning(state.turns, combined)
    if warning:
        state.floor, state.reasons = "emergency", [warning]
    for assessment in (latest, combined):
        level = assessment["urgency_level"]
        if URGENCY_RANK[level] >= URGENCY_RANK[state.floor]:
            state.floor, state.reasons = level, assessment["urgency_reasons"]
    if state.floor == "emergency":
        return {"level": "emergency", "label": LABELS["emergency"],
                "action": "Contact local emergency services now. Do not wait for this chat.",
                "answer": " ".join(state.reasons[:2]), "warnings": ["Ask someone nearby to help if possible. Follow emergency service instructions."],
                "sources": [], "question": "", "mode": "safety", "notice": "", "summary": ""}, None

    if len(state.turns) == 1 and text in ("hi", "hello", "hey", "help", "what can you do"):
        return dict(level="information", label=LABELS["information"], action="", summary="",
                    answer="Hello. I can explain a health topic or walk through a synthetic symptom example.",
                    question="What would you like to explore?", sources=[], warnings=[],
                    mode="local", notice=""), None

    before = state.details.copy()
    extract_details(state, message, latest)
    absent = set(latest["negated_symptoms"] + latest["historical_symptoms"])
    hits = []
    for key, regex in TOPIC_PATTERNS.items():
        match = regex.search(text)
        if (match and key not in absent and match[0] not in absent
                and not re.search(r"\b(?:no|not|without|denies) (?:a |any )?$", text[:match.start()])):
            hits.append((match.start(), -len(match[0]), key))
    topics = []
    end = 0
    for start, negative_size, key in sorted(hits):
        if start >= end:
            topics.append(key)
            end = start - negative_size
    correction = ""
    if not topics and not absent and (EDUCATION.search(text) or not state.mode):
        topics = corrected(text, TOPICS)
        if topics:
            correction = f"I interpreted the spelling as {topics[0]}. Please correct me if that’s wrong. "
    if latest["negated_symptoms"]:
        state.topics = [key for key in state.topics if key not in absent]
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
        if topics[:2] != state.topics:
            state.asked.discard("focus")
        state.topics = topics[:2]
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
        summary.extend(f"{k.capitalize()} — {v}" for k, v in details.items() if v != "skip")
    # Limit outbound descriptors. Even a number posing as a duration can be an identifier.
    filtered = {k: v for k, v in details.items() if not re.search(r"\d{4}", v)}
    # A short answer such as "two days" updates the assessment without another
    # medical search or a distracting repeat of the definitions.
    search_topics = state.topics if educational or topics or focus else []
    context = dict(intent=state.mode, topics=state.topics, search_topics=search_topics, focus=focus or "overview",
                   symptoms=known, negated=combined["negated_symptoms"], past=combined["historical_symptoms"],
                   details=filtered, turn=len(state.turns))
    if educational:
        drug = set(state.topics) & {*DRUGS.values(), "medicines"}
        candidates = ["focus"] if state.topics and not focus and not drug else []
        if not state.topics:
            candidates = ["detail"]
    elif not known and not state.topics:
        candidates = ["detail"]
    else:
        candidates = ["duration", "severity", "progression", "age"]
        if "rash" in known:
            candidates.insert(1, "skin")
        if "abdominal pain" in known and "right lower abdominal pain" not in known:
            candidates.insert(1, "location")
        if set(known) & {"abdominal pain", "bleeding", "painful urination"}:
            candidates.append("pregnancy")
        if "medicines" in state.topics or "rash" in known:
            candidates.append("medications")
        candidates.append("history")
    if combined["historical_symptoms"] or any("both reports" in line for line in combined["uncertainty"]):
        candidates = ["timing"]
    options = [k for k in candidates if k not in details and k not in state.asked]
    if "onset" in details and details["onset"] in ("today", "yesterday", "last night", "this morning"):
        options = [k for k in options if k != "duration"]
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
    if combined["uncertainty"] and not educational and not combined["uncertainty"][0].startswith("No complete"):
        intro += " " + combined["uncertainty"][0]
    if intro in state.shared:
        intro = ""
    else:
        state.shared.add(intro)
    if not educational and len(state.turns) > 1:
        changed = [k for k, value in details.items() if before.get(k) != value]
        if changed:
            update = ", ".join(f"{k} ({details[k]})" for k in changed)
            intro = ("Thanks, I’ve noted " + update + ". " + intro).strip()
        elif not intro and not latest["recognized_symptoms"]:
            intro = "I couldn’t reliably interpret that detail. Please restate it with the symptom it refers to."
    if not intro and not educational:
        intro = "I’m keeping the previous details in mind. I can’t determine the cause from this conversation."
    action = "" if level == "information" else combined["recommended_next_action"]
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
