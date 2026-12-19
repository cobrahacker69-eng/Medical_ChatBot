"""Educational patterns; professional clinical review is pending.

Requirements contain canonical concepts, never raw text. All 23 original topic
areas remain. Urgency floors are evaluated for EVERY match, independently of
which explanation is selected. See docs/medical-safety.md for policy and sources.
"""

from dataclasses import dataclass

DISCLAIMER = (
    "Research prototype: not clinically validated, not a diagnosis, and not a substitute "
    "for a qualified clinician. It can miss emergencies and misunderstand language."
)
FALLBACK_QUESTIONS = [
    "What symptoms are happening now, and which have stopped?",
    "When did each symptom start, and is it worsening?",
    "How severe is each symptom?",
    "What is the person's age, relevant medical history, pregnancy status and current medication?",
]
GENERAL_WARNING = (
    "If symptoms are severe, rapidly worsening, or you think there is an emergency, "
    "contact local emergency services now regardless of this result."
)


@dataclass(frozen=True)
class Pattern:
    id: str
    title: str
    requires: tuple[tuple[str, ...], ...]
    minimum_urgency: str
    reason: str
    explanation: str
    questions: tuple[str, ...]
    warnings: tuple[str, ...]


SYMPTOM_PATTERNS = (
    Pattern("respiratory", "Respiratory symptoms", (("fever",), ("cough",)), "clinical_review",
            "Fever with cough needs assessment in context.",
            "Fever and cough can have several causes, including respiratory infections; text cannot identify the cause.",
            ("How long have fever and cough lasted?",), ("New breathing difficulty needs immediate assessment.",)),
    Pattern("gastrointestinal", "Vomiting and diarrhea", (("vomiting",), ("diarrhea",)), "clinical_review",
            "Vomiting with diarrhea needs assessment of hydration and severity.",
            "These symptoms may occur with gastrointestinal illness; fluid loss is an important concern.",
            ("Can you keep fluids down, and are you passing urine normally?",), ("Blood in stool or inability to keep fluids down needs urgent review.",)),
    Pattern("headache", "Headache symptoms", (("headache",),), "clinical_review",
            "Headache requires context about onset and associated symptoms.",
            "Headache has many causes; a migraine or another diagnosis cannot be established here.",
            ("Was the onset sudden, and is this a new or unusually severe headache?",), ("Sudden severe headache, weakness or speech changes need emergency assessment.",)),
    Pattern("chest", "Chest and breathing symptoms", (("chest pain",), ("breathing difficulty",)), "emergency",
            "Chest symptoms together with breathing difficulty need emergency assessment.",
            "Chest symptoms with breathing difficulty can have serious causes.",
            (), ("Do not delay seeking emergency help.",)),
    Pattern("diabetes", "Thirst and urination changes", (("frequent urination",), ("excessive thirst",)), "clinical_review",
            "Persistent thirst and urination changes need clinical assessment.",
            "Blood sugar problems are one possible explanation, but examination and testing are needed.",
            ("Any recent weight loss, vomiting or unusual drowsiness?",), ("Confusion or rapid breathing with these symptoms needs emergency assessment.",)),
    Pattern("allergy", "Rash and itching", (("rash",), ("itching",)), "clinical_review",
            "Rash and itching need context about exposures and progression.",
            "Allergies and other skin conditions can cause rash and itching; the cause is not established here.",
            ("Any new medicine, food, swelling or rapidly spreading rash?",), ("Tongue or throat swelling or breathing difficulty needs emergency assessment.",)),
    Pattern("urinary", "Urinary symptoms with back pain", (("back pain",), ("painful urination", "fever")), "urgent",
            "Back pain with urinary symptoms or fever needs same-day assessment.",
            "Urinary or kidney problems are among the possibilities; a clinician needs to assess this combination.",
            ("Is there fever, blood in urine or worsening side pain?",), ("Severe pain, confusion or deterioration needs immediate assessment.",)),
    Pattern("breathing", "Wheezing and breathing difficulty", (("wheezing",), ("breathing difficulty",)), "emergency",
            "Wheezing with breathing difficulty needs emergency assessment.",
            "Airway problems have several causes and cannot be distinguished by this prototype.",
            (), ("Follow emergency service instructions.",)),
    Pattern("dehydration", "Dizziness and dry mouth", (("dizziness",), ("dry mouth",)), "clinical_review",
            "Dizziness and dry mouth need assessment of fluid loss and other causes.",
            "Dehydration is one possible explanation, but these symptoms are not specific to it.",
            ("Any fluid loss, fainting, reduced urination or heat exposure?",), ("Collapse or confusion needs immediate assessment.",)),
    Pattern("appendicitis", "Lower-right abdominal pain", (("abdominal pain",), ("right lower abdominal pain",)), "urgent",
            "Lower-right abdominal pain needs urgent same-day assessment.",
            "Appendicitis is one possible cause of lower-right abdominal pain; urgent assessment is needed to establish the cause.",
            ("When did the pain start, and has it moved or worsened?",), ("Severe abdominal pain needs emergency assessment.",)),
    Pattern("stroke", "Speech and weakness warning signs", (("speech difficulty",), ("weakness", "one sided weakness")), "emergency",
            "Speech changes with weakness need emergency assessment, even if recently resolved.",
            "Stroke is one possible cause; do not wait for a chatbot assessment.", (), ("Note when the symptoms started for emergency responders.",)),
    Pattern("fatigue", "Fatigue and pale appearance", (("fatigue",), ("pallor",)), "clinical_review",
            "Fatigue with pale appearance needs clinical assessment.",
            "Anemia and other conditions can cause these symptoms; testing is needed to determine the cause.",
            ("How long has this lasted, and is there bleeding or breathlessness?",), ("Chest pain, breathing difficulty or collapse needs emergency assessment.",)),
    Pattern("joint", "Joint pain and stiffness", (("joint pain",), ("joint stiffness",)), "clinical_review",
            "Joint pain and stiffness need assessment of the affected joints and severity.",
            "Inflammation, injury and other causes can produce these symptoms; this is not an arthritis diagnosis.",
            ("Which joints are affected, and are they hot, swollen or associated with fever?",), ("A hot swollen joint with fever needs urgent assessment.",)),
    Pattern("mental_health", "Anxiety and low mood", (("anxiety",), ("sadness",)), "clinical_review",
            "Anxiety and low mood deserve support from a healthcare professional.",
            "These feelings can have several causes. This tool cannot diagnose depression or anxiety disorders.",
            ("Do you feel able to stay safe, and is someone available to support you?",), ("If you may act on self-harm thoughts or cannot stay safe, seek emergency help now.",)),
    Pattern("ear", "Ear symptoms", (("ear pain",), ("hearing loss", "ear discharge", "fever")), "clinical_review",
            "Ear pain with associated symptoms needs clinical assessment.",
            "Infection and other ear problems can cause these symptoms; an ear examination may be needed.",
            ("Was hearing loss sudden, and is there swelling or discharge?",), ("Sudden hearing loss or rapidly worsening symptoms needs urgent assessment.",)),
    Pattern("pneumonia", "Fever, cough and breathing difficulty", (("fever",), ("cough",), ("breathing difficulty",)), "emergency",
            "Breathing difficulty with fever and cough needs immediate assessment.",
            "Pneumonia and other respiratory conditions can cause this combination; clinical assessment is required.", (), ("Do not delay emergency assessment to answer follow-up questions.",)),
    Pattern("food_allergy", "Swelling with breathing difficulty", (("facial swelling", "tongue swelling", "throat tightness"), ("breathing difficulty",)), "emergency",
            "Swelling with breathing difficulty may be a severe allergic reaction and needs emergency assessment.",
            "A severe allergic reaction is possible; food exposure is not assumed from symptoms alone.", (), ("Follow the emergency plan supplied by your clinician if you have one.",)),
    Pattern("kidney_stone", "Side pain and blood in urine", (("flank pain",), ("blood in urine",)), "urgent",
            "Side pain with blood in urine needs urgent same-day assessment.",
            "Stones, infection and other urinary conditions can cause this combination; the cause is not established.",
            ("Is there fever, vomiting or difficulty passing urine?",), ("Severe or worsening pain needs immediate assessment.",)),
    Pattern("sinus", "Facial pressure and congestion", (("sinus pressure",), ("nasal congestion",)), "clinical_review",
            "Facial pressure and congestion need context about duration and severity.",
            "Sinus inflammation and other conditions can cause these symptoms; infection is not established here.",
            ("How long has this lasted, and are there eye or vision changes?",), ("Vision changes, eye swelling or severe headache need urgent assessment.",)),
    Pattern("conjunctivitis", "Red or irritated eyes", (("red eyes",), ("eye discharge", "itchy eyes")), "clinical_review",
            "Eye redness with discharge or itching needs assessment in context.",
            "Conjunctivitis is one possibility, but other eye conditions need consideration.",
            ("Any eye pain, light sensitivity, contact lens use or vision change?",), ("Vision loss or severe eye pain needs immediate assessment.",)),
    Pattern("heat", "Heat exposure with altered awareness", (("heat exposure",), ("confusion", "fainting")), "emergency",
            "Heat exposure with confusion or fainting needs emergency assessment.",
            "Serious heat illness is possible and requires immediate assessment.", (), ("Seek emergency help immediately.",)),
    Pattern("seizure", "Seizure with loss of consciousness", (("seizure",), ("loss of consciousness",)), "emergency",
            "Seizure with loss of consciousness needs emergency assessment.",
            "The cause and severity cannot be established from text.", (), ("Follow emergency service instructions.",)),
    Pattern("pregnancy", "Pregnancy warning symptoms", (("pregnancy",), ("bleeding", "severe abdominal pain", "severe headache")), "emergency",
            "Reported pregnancy with bleeding or severe pain needs immediate assessment under this precautionary policy.",
            "Several pregnancy-related and other conditions can cause these symptoms; obstetric assessment is needed.", (), ("Contact urgent maternity or emergency care without delay.",)),
)


def matching_patterns(processed):
    """Return all eligible patterns; a later selection must not hide safety signals."""
    if processed.people:
        return list(dict.fromkeys(p for person in processed.people for p in matching_patterns(person)))
    return [p for p in SYMPTOM_PATTERNS
            if all(any(concept in processed.active for concept in group) for group in p.requires)]
