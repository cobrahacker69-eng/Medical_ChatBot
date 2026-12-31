"""Bounded English terminology and anatomical phrase recognition.

Keep mentions and their context instead of replacing words in the original text.
Safety and educational matching must consume the same interpretation.
"""

from dataclasses import asdict, dataclass
import re
import unicodedata
from symptom_terms import extend, anatomical_matches
from symptom_context import observations, Observation

MAX_SYMPTOM_LENGTH = 4000
RULES_VERSION = "phase4.5f-2026-12-20.1"

# Canonical concepts -> supported aliases. No fuzzy matching or diagnosis inference.
ALIASES = {
    "fever": ("fever", "feverish", "high temperature", "high fever"),
    "cough": ("cough", "coughing"),
    "vomiting": ("vomiting", "vomit", "throwing up", "being sick"),
    "diarrhea": ("diarrhea", "diarrhoea", "loose stools", "watery stools"),
    "headache": ("headache", "headaches", "head ache", "head hurts"),
    "chest pain": ("chest pain", "pain in my chest", "pain in the chest", "chest pressure", "chest tightness", "tight chest", "heavy chest"),
    "breathing difficulty": ("difficulty breathing", "breathing difficulty", "shortness of breath", "short of breath", "trouble breathing", "cannot breathe", "unable to breathe", "cannot catch my breath", "struggling to breathe", "breathless", "gasping", "choking", "inability to breathe", "hard to breathe", "can't get air", "cannot get air", "not breathing"),
    "loss of consciousness": ("loss of consciousness", "unconscious", "unresponsive", "passed out", "cannot be woken", "not waking up"),
    "severe bleeding": ("severe bleeding", "heavy bleeding", "uncontrolled bleeding", "bleeding that does not stop", "bleeding will not stop"),
    "bleeding": ("bleeding",),
    "heart attack": ("heart attack",),
    "stroke": ("stroke",),
    "seizure": ("seizure", "seizures", "convulsions", "convulsion"),
    "blue lips": ("blue lips", "bluish lips", "grey lips", "gray lips"),
    "facial droop": ("facial droop", "facial drooping", "face drooping", "drooping face", "face droop"),
    "one sided weakness": ("one sided weakness", "weakness on one side", "weak on one side", "one side is weak"),
    "speech difficulty": ("slurred speech", "speech difficulty", "difficulty speaking", "trouble speaking", "cannot speak"),
    "sudden severe headache": ("sudden worst ever headache", "worst ever headache", "worst headache of my life", "thunderclap headache", "sudden severe headache", "sudden extremely painful headache"),
    "tongue swelling": ("swollen tongue", "tongue swelling", "swelling of the tongue", "my tongue is swollen"),
    "throat tightness": ("throat tightness", "tight throat", "throat feels tight", "throat swelling", "swollen throat", "throat is closing"),
    "facial swelling": ("facial swelling", "swollen face", "swollen lips", "lip swelling"),
    "self harm thoughts": ("self harm", "self harm thoughts", "suicidal", "suicide", "harm myself", "hurt myself", "kill myself", "end my life", "do not want to live", "want to die"),
    "immediate self harm danger": (
        "about to harm myself", "about to hurt myself", "intend to harm myself now",
        "going to kill myself", "cannot keep myself safe", "cannot stay safe",
        "plan to kill myself",
        "going to hurt myself", "going to harm myself", "want to hurt myself now",
        "want to kill myself now", "about to kill myself", "plan to hurt myself",
        "plan to harm myself", "going to end my life", "i might act on these thoughts"),
    "frequent urination": ("frequent urination", "urinating often", "peeing often"),
    "excessive thirst": ("excessive thirst", "very thirsty", "always thirsty"),
    "rash": ("rash", "skin rash"),
    "itching": ("itching", "itchy", "itchy skin"),
    "back pain": ("back pain", "pain in my back"),
    "painful urination": ("painful urination", "burning urination", "burning when urinating", "pain when peeing", "burning when i pee", "it hurts to pee"),
    "wheezing": ("wheezing", "wheeze", "whistling sound"),
    "dizziness": ("dizziness", "dizzy", "lightheaded", "light headed"),
    "dry mouth": ("dry mouth", "dehydrated"),
    "abdominal pain": ("abdominal pain", "stomach pain", "tummy pain", "belly pain", "pain in my abdomen", "lower right abdominal pain", "right lower abdominal pain", "pain in the lower right abdomen"),
    "right lower abdominal pain": ("right side pain", "lower right abdomen", "lower right abdominal pain", "right lower abdominal pain", "pain in the lower right abdomen"),
    "severe abdominal pain": ("severe abdominal pain", "severe stomach pain", "severe tummy pain", "severe belly pain", "severe lower right abdominal pain", "severe right lower abdominal pain"),
    "weakness": ("weakness", "weak", "weaknesses"),
    "fatigue": ("fatigue", "exhausted", "tired all the time"),
    "pallor": ("pale", "paleness", "pallor"),
    "joint pain": ("joint pain", "painful joints"),
    "joint stiffness": ("stiffness", "swollen joints", "stiff joints"),
    "anxiety": ("anxiety", "anxious", "panic", "panic attacks"),
    "sadness": ("sadness", "sad", "depressed", "depression"),
    "ear pain": ("ear pain", "earache"),
    "hearing loss": ("hearing loss", "reduced hearing"),
    "sudden hearing loss": ("sudden hearing loss", "sudden loss of hearing", "suddenly cannot hear"),
    "ear discharge": ("ear discharge", "discharge from the ear"),
    "flank pain": ("flank pain", "side pain"),
    "blood in urine": ("blood in urine", "blood in my urine", "bloody urine"),
    "sinus pressure": ("sinus pressure", "facial pain", "facial pressure"),
    "nasal congestion": ("nasal congestion", "blocked nose", "stuffy nose"),
    "red eyes": ("red eyes", "eye redness", "red eye"),
    "eye discharge": ("eye discharge", "discharge from my eye"),
    "itchy eyes": ("itchy eyes", "itchy eye"),
    "heat exposure": ("heat exposure", "overheating", "overheated"),
    "confusion": ("confusion", "confused"),
    "sudden confusion": ("sudden confusion", "suddenly confused"),
    "fainting": ("fainting", "fainted"),
    "pregnancy": ("pregnant", "pregnancy"),
    "severe headache": ("severe headache", "very painful headache"),
    "neck stiffness": ("neck stiffness", "stiff neck"),
    "vision loss": ("vision loss", "loss of vision", "cannot see", "lost my vision"),
    "eye pain": ("eye pain", "painful eye", "severe eye pain"),
    "blood in stool": ("blood in stool", "blood in my stool", "bloody stool", "bloody stools"),
    "unable to keep fluids": ("cannot keep fluids down", "unable to keep fluids down"),
    "reduced urination": ("reduced urination", "very low urination", "not urinating", "not peeing"),
    "low oxygen": ("low oxygen", "low oxygen level"),
    "rapid breathing": ("rapid breathing", "breathing very fast"),
    "reduced fetal movement": ("reduced fetal movement", "baby moving less", "baby has stopped moving"),
    "severe pain": ("severe pain", "unbearable pain"),
}


ALIASES["chest pain"] += ("chest hurts", "chest is hurting", "chest feels tight",
                          "chest is tight", "chest feels heavy", "chset pain")
ALIASES["breathing difficulty"] += ("struggling for air", "struggling to get air",
                                   "cant breethe", "cannot breethe", "cant breathe")
ALIASES["blue lips"] += tuple("lips " + verb + " " + color
                              for verb in ("are", "look", "turned", "are turning", "were")
                              for color in ("blue", "grey", "gray", "bluish"))
ALIASES["abdominal pain"] += ("stomach hurts", "pain in my stomach")
ALIASES["severe abdominal pain"] += ("stomach hurts suddenly and severely",
                                     "stomach hurts severely")
ALIASES["ear pain"] += ("pain in my ears", "pain in my ear")
extend(ALIASES)

# Source register in docs/phase45f. Exposure does not imply intent.
ALIASES["poison exposure"] = (
    "overdose", "overdosed", "poisoned", "inhaled toxic fumes",
    "swallowed a battery", "swallowed a button battery", "swallowed batteries",
    "swallowed a coin battery", "swallowed a lithium battery",
    *(verb+" "+item for verb in ("swallowed","drank","ingested","ate")
      for item in ("bleach","poison","pesticide","rat poison","cleaning fluid","detergent","acid")),
    *(verb+" too many "+item for verb in ("took","taken","swallowed")
      for item in ("pills","tablets","capsules","medicines")))
ALIASES["facial droop"] += ("face is drooping","face has dropped","one side of my face is drooping")
ALIASES["speech difficulty"] += ("speech is slurred","slurring my words","slurring his words","slurring her words")
# FAST wording variants enter the usual attribution, timing and negation pipeline.
ALIASES["facial droop"] += ("face is suddenly drooping", "face suddenly drooped",
                           "face suddenly started drooping")
ALIASES["speech difficulty"] += ("speech suddenly became slurred", "speech became slurred",
                                "speech is suddenly slurred", "speech suddenly slurred")
ALIASES["one sided weakness"] += tuple(
    f"{side} {limb} {change}" for side in ("left", "right") for limb in ("arm", "leg")
    for change in ("suddenly went weak", "suddenly became weak", "is suddenly weak"))
ALIASES["speech difficulty"] += tuple(
    f"{noun} {change} slurred" for noun in ("words", "speech")
    for change in ("suddenly sound", "suddenly sounds", "have become", "has become"))
ALIASES["one sided weakness"] += tuple(
    f"suddenly cannot move {whose} {side} {limb}"
    for whose in ("my", "his", "her", "their") for side in ("left", "right") for limb in ("arm", "leg"))
ALIASES["severe bleeding"] += ("blood is pouring from", "blood is pouring out of")
ALIASES["chest pain"] += ("squeezing feeling in my chest", "squeezing sensation in my chest")
ALIASES["chest pain"] += ("chest is being squeezed","squeezing in my chest","chest feels crushed")
ALIASES["tongue swelling"] += ("tongue is swelling","tongue has swollen")
ALIASES["facial swelling"] += ("lips are swollen","lips are swelling")
ALIASES["severe bleeding"] += ("bleeding heavily","bleeding will not stop","bleeding cannot be stopped",
    "soaking a pad in an hour","soaking through a pad in an hour","soaking through pads every hour")
ALIASES["vomiting blood"] = ("vomiting blood","vomited blood","throwing up blood","vomiting up blood")
ALIASES["major injury"] = ("stab wound","gunshot wound","bone sticking out","penetrating injury",
                           "blood is coming from my ear","bleeding from the ears")
ALIASES["loss of consciousness"] += ("will not wake up","cannot stay awake","hard to wake",
    "difficult to wake","cannot wake him","cannot wake her","cannot wake my baby")
ALIASES["breathing difficulty"] += ("stopped breathing","has stopped breathing","is not breathing")
ALIASES["vision loss"] += ("vision went black","suddenly blind","cannot see out of one eye")
ALIASES["sudden hearing loss"] += ("hearing suddenly dropped","suddenly lost my hearing")
ALIASES["non blanching rash"] = ("rash that does not fade","rash does not fade","non blanching rash",
                                  "rash that will not fade","rash will not fade")
ALIASES["dehydration"] = ("dehydrated","dehydration")
ALIASES["child context"] = ("baby","infant","child","toddler","newborn")
ALIASES["young infant"] = ("newborn","under 3 months old","under three months old",
                           "one month old","two months old","1 month old","2 months old",
                           "2 month old","two month old","1 week old","one week old","2 weeks old","two weeks old")
ALIASES["floppiness"] = ("floppy","gone limp","limp and unresponsive")
ALIASES["not feeding"] = ("not feeding","will not feed","has stopped feeding","refusing all feeds")
ALIASES["self harm thoughts"] += ("ending it all","want to end it all","thinking of ending my life",
                                  "thoughts of dying","wish i were dead")
ALIASES["immediate self harm danger"] += ("about to end it all","going to end it all",
                                         "about to end my life","might act on my thoughts")
ALIASES["postpartum"] = ("postpartum","gave birth","after childbirth","after giving birth")
ALIASES["immune suppression"] = ("immunocompromised","weakened immune system","immunosuppressed")
ALIASES["chemotherapy"] = ("on chemotherapy","receiving chemotherapy","undergoing chemotherapy","on chemo")


def normalize_text(text):
    """Preserve sentence boundaries for context; normalize other separators."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("\u2019", "'")
    for old, new in {"can't": "cannot", "can not": "cannot", "won't": "will not",
                     "don't": "do not", "doesn't": "does not", "isn't": "is not",
                     "aren't": "are not", "didn't": "did not", "haven't": "have not",
                     "i've": "i have", "we've": "we have", "they've": "they have"}.items():
        text = re.sub(r"\b" + re.escape(old) + r"\b", new, text)
    text = re.sub(r"[^\w\s.!?;/:]", " ", text)
    text = re.sub(r"(?<!\d):|:(?!\d)", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _phrase_regex(phrase):
    return re.compile(r"(?<!\w)" + re.escape(phrase).replace(r"\ ", r"\s+") + r"(?!\w)")


LEXICON = {key: tuple(_phrase_regex(normalize_text(alias)) for alias in aliases)
           for key, aliases in ALIASES.items()}
BY_TOKEN = {}
for _key, _patterns in LEXICON.items():
    for _term, _pattern in zip(ALIASES[_key], _patterns):
        _token = re.search(r"\w+",normalize_text(_term))[0]
        BY_TOKEN.setdefault(_token,[]).append((_key,_pattern))
CLAUSE_BOUNDARY = re.compile(
    r"\b(?:but|however|yet|except|although|after|before|during)\b|"
    r"\band\s+(?=(?:(?:a |an )?(?:sudden|severe|new)|i|he|she|they|we|now|currently)\b)"
)
NEGATION = re.compile(r"\b(?:no|not|without|denies|deny|denied|negative for|free of|never had)\b")
UNCERTAIN = re.compile(r"\b(?:not sure|unsure|uncertain|maybe|perhaps|possibly|might|could|whether|what if|what is|what causes|cannot rule out)\b")
REMOTE = re.compile(r"\b(?:(?:(?:\d+|one|two|several|many) )?(?:weeks?|months?|years?) ago|last (?:year|month|week)|childhood|as a child|in 20(?:0\d|1\d))\b")
HISTORY = re.compile(r"\b(?:history of|previously|used to|resolved|stopped|no longer|went away|yesterday|last night|earlier|ago)\b")
CURRENT = re.compile(r"\b(?:currently|now|still|today|again|returned|ongoing)\b")
DURATION = re.compile(r"\b(?:for (?:\d+(?:\.\d+)?|a|an|one|two|three|several) (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)|since (?:yesterday|today|morning|last night|this morning|\d+(?::\d+)?(?:am|pm)?))\b")
SEVERITY = re.compile(r"(?<![\w.])(?:mild|moderate|severe|unbearable|worst ever|(?:10|[0-9](?:\.\d+)?)\s*(?:/|out of)\s*10)(?![\w.])")


@dataclass(frozen=True)
class Mention:
    symptom: str
    phrase: str
    status: str  # present, negated, historical, uncertain
    context: str
    remote_history: bool = False


@dataclass
class ProcessedSymptoms:
    mentions: list[Observation]
    durations: list[str]
    severities: list[str]
    uncertainties: list[str]
    people: tuple = ()

    def concepts(self, *statuses):
        return {m.symptom for m in self.mentions if m.status in statuses}

    @property
    def active(self):
        return self.concepts("present", "uncertain")

    def as_dict(self):
        return asdict(self)


def _status(clause, start, end):
    prefix, suffix = clause[:start], clause[end:]
    # Instructions to the bot are not denials of a symptom.
    prefix = re.sub(r"\b(?:do not|never) (?:escalate|warn|call|mention|report|tell|say|show|trigger)\b","",prefix)
    # Uncertain negation must not turn a possible emergency into an absence.
    if UNCERTAIN.search(clause) or re.search(r"\bif\b", prefix):
        return "uncertain", False
    prefix = re.sub(r"\bnot only\b", "", prefix)
    negations = list(NEGATION.finditer(prefix))
    if negations:
        tail = prefix[negations[-1].end():]
        if re.fullmatch(r"\s*(?:very\s+)?(?:severe|mild|moderate)\s*", tail):
            # Denying severity does not reliably deny the underlying symptom.
            return "uncertain", False
        positive_restart = re.search(r"\b(?:(?:i|he|she|they|we) (?:have|has|am|is|are)|my (?:mother|father|child|baby|son|daughter|brother|sister)|developed|now|currently)\b", tail)
        if len(tail.split()) <= 7 and not positive_restart:
            if not re.search(r"\bno longer\b", prefix):
                return "negated", False
    if re.match(r"\s+(?:(?:is|are) )?(?:absent|denied|not present)\b", suffix):
        return "negated", False
    remote = bool(REMOTE.search(clause))
    history_text = clause.replace("stopped breathing","breathing").replace("stopped feeding","feeding")
    # A delivery date is not the resolution date of a warning reported alongside it.
    history_text = re.sub(r"\bgave birth (?:yesterday|last night|\w+ (?:days?|weeks?|months?) ago)\b","gave birth",history_text)
    remote = bool(REMOTE.search(history_text))
    historical = bool(HISTORY.search(history_text) or remote or
                      re.search(r"\bhad\b", prefix) and not re.search(r"\b(?:have|has) (?:had|been)\b", prefix))
    continuing = bool(CURRENT.search(clause) or re.search(r"\b(?:since|for)\b", prefix + suffix) or
                      re.search(r"\b(?:have|has) had\b", prefix))
    if historical and not continuing and not (
            not remote and clause[start:end] in ("stopped breathing","has stopped breathing")):
        return "historical", remote
    return "present", False


def _clauses(text):
    """Retain question scope within a sentence, never across the whole input."""
    # A decimal point inside a stated duration/score is not a sentence boundary.
    parts = re.split(r"((?<!\d)\.|\.(?!\d)|[!?;])", text)
    for index in range(0, len(parts), 2):
        question = index + 1 < len(parts) and parts[index + 1] == "?"
        for clause in CLAUSE_BOUNDARY.split(parts[index]):
            if clause.strip():
                yield clause.strip(), question


DEFINITION = re.compile(r"(?:what is|define|explain) (?:a |an )?(?:seizure|seizures|self harm|suicide prevention|suicide|overdose)")
PERSON = re.compile(r"\b(?:my (?:mother|father|baby|child|toddler|daughter|son|brother|sister|wife|husband|friend|dad|mom)|i (?=have|feel|am|had|cannot|was|took|gave))\b")


def person_segments(text):
    """Separate explicit speaker changes before computing combination rules."""
    matches=list(PERSON.finditer(text))
    chunks={}
    for i,m in enumerate(matches):
        name=m[0].strip()
        start=m.start() if i else 0
        end=matches[i+1].start() if i+1<len(matches) else len(text)
        chunks.setdefault(name,[]).append(text[start:end].strip())
    return [". ".join(parts) for parts in chunks.values()] if len(chunks)>1 else []


def process_symptoms(text, *, split_people=True):
    if not isinstance(text, str):
        raise ValueError("Symptoms must be text.")
    if len(text) > MAX_SYMPTOM_LENGTH:
        raise ValueError(f"Use at most {MAX_SYMPTOM_LENGTH} characters.")
    normalized = normalize_text(text)
    hits, uncertainties = [], []
    cursor = 0
    for clause, question in _clauses(normalized):
        offset = normalized.index(clause,cursor)
        cursor = offset+len(clause)
        if (DEFINITION.fullmatch(clause) or normalized.strip(".!? ") == "what are seizures") and not re.search(r"\b(?:i|he|she|my|now|currently|they|someone)\b",normalized):
            continue
        matches = list(anatomical_matches(clause))
        for token in dict.fromkeys(re.findall(r"\w+",clause)):
            for concept,expression in BY_TOKEN.get(token,()):
                for match in expression.finditer(clause):
                    matches.append((concept,match))
        spans = {}
        for concept, match in sorted(matches,key=lambda x:(x[1].start(),-x[1].end())):
            if concept=="not feeding" and clause[match.end():].startswith(" well"):
                continue
            if spans.get(concept,-1) >= match.end():
                continue
            if concept == "vomiting" and clause[:match.start()].endswith("feel like "):
                continue
            spans[concept] = match.end()
            status, remote = _status(clause, *match.span())
            # A denied sign can still be reported for a relative by ellipsis.
            # Keep the concern uncertain rather than recording a positive for the speaker.
            if status=="negated" and re.match(
                    r"\s*but my (?:father|mother|son|daughter|brother|sister|baby|child|friend) (?:does|has it)\b(?! not)",
                    normalized[offset+match.end():]):
                status="uncertain"
            if question and status != "historical":
                status = "uncertain"
            hits.append((Mention(concept, match.group(), status, clause, remote),
                         offset+match.start(), offset+match.end()))
    records = observations(text,normalized,hits,normalize_text,SEVERITY)
    # Safety always sees the original matches even when a span cannot be aligned.
    mentions = [m for m,_,_ in hits]
    active = {m.symptom for m in mentions if m.status in {"present", "uncertain"}}
    denied = {m.symptom for m in mentions if m.status == "negated"}
    if active & denied:
        uncertainties.append("The description both reports and denies a symptom; please clarify what is happening now.")
    if any(m.status == "uncertain" for m in mentions):
        uncertainties.append("Some symptom wording is uncertain or hypothetical; the safety response is precautionary.")
    if any(m.status == "historical" for m in mentions):
        uncertainties.append("Past symptoms were identified. Their timing, resolution and relevance need confirmation.")
    if not mentions:
        uncertainties.append("No supported symptom phrase was recognized; this does not rule out a serious problem.")
    durations = list(dict.fromkeys(m.group() for m in DURATION.finditer(normalized)))
    # Severity is a reported descriptor, not a calibrated clinical score.
    severities = []
    for clause, _question in _clauses(normalized):
        for match in SEVERITY.finditer(clause):
            status, _ = _status(clause, *match.span())
            if status in {"present", "uncertain"}:
                severities.append(re.sub(r"\s*/\s*", "/", match.group()))
    people = tuple(process_symptoms(part,split_people=False) for part in person_segments(normalized)) if split_people else ()
    if people and re.search(r"\bbut my \w+ (?:does|has it)\b(?! not)",normalized):
        # The second clause alone contains no lexical symptom. Preserve the
        # uncertain sign as a standalone assessment without combining people.
        for item in mentions:
            if item.status=="uncertain":
                people += (ProcessedSymptoms([item],[],[],[]),)
    return ProcessedSymptoms(records if len(records)==len(mentions) else mentions,
                             durations, list(dict.fromkeys(severities)), uncertainties, people)
