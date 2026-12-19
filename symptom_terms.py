"""Application terminology. Only reviewed symptom mappings enter the matcher."""
import re

# Selected English MedlinePlus reference terms (2026-12-17), never bulk MeSH promotion.
MEDLINE = {"fever": ("pyrexia",), "painful urination": ("dysuria",),
           "breathing difficulty": ("dyspnea", "dyspnoea"), "abdominal pain": ("bellyache", "stomach ache")}
SPELLINGS = {"ear pain": ("earach",), "headache": ("headeche", "headach", "hedache"),
             "fever": ("fevr", "feveer"), "cough": ("couging", "caughing"),
             "painful urination": ("painful urinaton",), "abdominal pain": ("stomack pain", "stomack ache")}
COMMON = {
    "nausea": ("nausea", "nauseous", "queasy", "feel like throwing up", "feel like vomiting"),
    "runny nose": ("runny nose", "nose keeps running", "nose is running", "rhinorrhea"),
    "sore throat": ("sore throat", "scratchy throat"),
    "painful swallowing": ("painful swallowing", "hurts to swallow", "throat burns when i swallow", "odynophagia"),
    "dizziness": ("room is spinning", "room spins", "vertigo"),
    "palpitations": ("palpitations", "heart is racing", "heart is beating very fast", "heart is pounding"),
    "rash": ("rashes", "skin rash"), "body aches": ("body aches", "body ache", "muscle aches"),
    "painful urination": ("pain passing urine", "burns when i pee", "pain while urinating"),
    "urinary discomfort": ("urinary discomfort",),
    "hearing loss": ("hearing feels reduced", "reduced hearing", "hearing is muffled","hearing has reduced"),
    "joint stiffness": ("stiffness in my joints", "stiff joints"),
    "ear pain": ("sore ears", "sore ear", "earaches"), "toothache": ("toothache", "toothaches"),
    "headache": ("head is pounding", "head keeps pounding"),
    "chest pain": ("tightness in my chest", "chest feels squeezed"),
    "breathing difficulty": ("struggling to catch my breath", "gasping for air"),
    "eye irritation": ("irritated eyes", "gritty eyes", "eye discomfort"),
    "sneezing": ("sneezing", "sneeze a lot"), "hives": ("hives", "urticaria"),
    "period cramps": ("period cramps", "menstrual cramps", "painful periods"),
    "hot flashes": ("hot flashes", "hot flushes"), "night sweats": ("night sweats",),
    "chills": ("chills", "shivering"), "low mood": ("low mood", "feeling down"),
    "poor feeding": ("feeding poorly", "poor feeding", "not feeding well"),
    "reduced fetal movement": ("baby is moving less than usual", "reduced baby movements"),
    "constipation": ("constipation", "constipated"), "bloating": ("bloated", "bloating"),
    "heartburn": ("heartburn", "acid burning in my throat"),
}

SITES = {
    "abdominal pain": "stomach|tummy|belly|abdomen|navel|abdominal",
    "ear pain": "ear|ears", "headache": "head", "back pain": "back",
    "chest pain": "chest", "eye pain": "eye|eyes", "sore throat": "throat",
    "toothache": "tooth|teeth", "neck pain": "neck",
    "joint pain": "knee|knees|ankle|ankles|hip|hips|wrist|wrists|shoulder|shoulders|joint|joints|elbow|elbows",
    "limb pain": "arm|arms|hand|hands|finger|fingers|leg|legs|foot|feet|toe|toes",
}
SITE_CONCEPT = {site:key for key, words in SITES.items() for site in words.split("|")}
SITE = r"(?:(?:upper|lower|left|right|both|middle|inner|outer) ){0,3}(?P<site>" + "|".join(SITE_CONCEPT) + r")\b"
LOCATION = re.compile(r"\b"+SITE)
CHEST = re.compile(r"\b(?:tightness|pressure|squeezing) (?:in|across) (?:my|the|his|her|their) chest\b")
PAIN = r"(?:pains?|paining|painful|aches?|aching|hurts?|hurting|sore)"
LINK = r"(?:(?:is|are|has been|have been|started|keeps|still|really|very|badly|mild|severe|constantly) ){0,4}"
PATTERNS = (
    re.compile(r"\b"+SITE+r" (?:joint |that )?"+LINK+r"(?P<kind>"+PAIN+r"|swollen|swelling)\b"),
    re.compile(r"\b(?P<kind>"+PAIN+r"|swollen|swelling) (?:(?:in|inside|around|below|above|on|near|of) )?(?:(?:my|the|his|her|their) )?"+SITE),
)
AMBIGUOUS = {"pain","ache","pressure","burning","discomfort","soreness","joint","weak","cold"}
TOPIC = {"ear pain":"ear disorders","joint pain":"joint disorders","painful urination":"urine and urination",
         "urinary discomfort":"urine and urination",
         "rash":"skin conditions","nausea":"nausea and vomiting","vomiting":"nausea and vomiting",
         "painful swallowing":"swallowing disorders","sore throat":"sore throat","toothache":"tooth disorders",
         "abdominal pain":"abdominal pain","headache":"headache","fever":"fever","cough":"cough",
         "back pain":"back pain","dizziness":"dizziness and vertigo","eye irritation":"eye diseases"}

SYSTEMS = {
    "injury": "poison exposure|major injury",
    "warning": "non blanching rash|dehydration|vomiting blood|floppiness|not feeding",
    "context": "child context|young infant|postpartum|immune suppression|chemotherapy",
    "cardiovascular": "chest pain|heart attack|palpitations",
    "respiratory": "breathing difficulty|rapid breathing|low oxygen|blue lips|cough|wheezing",
    "digestive": "abdominal pain|right lower abdominal pain|severe abdominal pain|vomiting|nausea|diarrhea|blood in stool|constipation|bloating|heartburn|unable to keep fluids",
    "neurologic": "headache|severe headache|sudden severe headache|seizure|stroke|facial droop|one sided weakness|speech difficulty|loss of consciousness|dizziness|confusion|sudden confusion|fainting",
    "ENT": "ear pain|ear discharge|hearing loss|sudden hearing loss|sinus pressure|nasal congestion|runny nose|sore throat|painful swallowing|sneezing",
    "eye": "eye pain|vision loss|red eyes|eye discharge|itchy eyes|eye irritation",
    "skin": "rash|itching|hives", "musculoskeletal": "joint pain|joint stiffness|back pain|neck pain|neck stiffness|limb pain|body aches",
    "oral": "toothache|dry mouth", "urinary": "urinary discomfort|painful urination|frequent urination|blood in urine|reduced urination|flank pain",
    "reproductive": "period cramps", "pregnancy": "pregnancy|reduced fetal movement",
    "metabolic": "excessive thirst|hot flashes", "mental health": "low mood|sadness|anxiety|self harm thoughts|immediate self harm danger",
    "allergy and airway": "tongue swelling|throat tightness|facial swelling",
    "feeding": "poor feeding", "systemic": "chills|night sweats|fever|fatigue|weakness|pallor|bleeding|severe bleeding|heat exposure|severe pain|swelling",
}
SYSTEM = {term:group for group,names in SYSTEMS.items() for term in names.split("|")}


def extend(aliases):
    for table in (MEDLINE,SPELLINGS,COMMON):
        for key, words in table.items():
            aliases[key] = tuple(dict.fromkeys(aliases.get(key,()) + words))
    for key in (*SITES, "swelling"):
        aliases.setdefault(key, ())


def anatomical_matches(clause):
    for match in CHEST.finditer(clause):
        yield "chest pain",match
    for pattern in PATTERNS:
        for match in pattern.finditer(clause):
            key = SITE_CONCEPT[match["site"]]
            if match["kind"] in ("swollen","swelling"):
                key = "swelling"
            yield key, match
