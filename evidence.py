"""MedlinePlus educational evidence, independent of symptom urgency."""
from html.parser import HTMLParser
import re
from threading import Lock
from time import monotonic
from xml.etree import ElementTree as ET

from conversation import TOPICS
from local_demo import Window
from providers import MEDLINE, Quota, Unavailable, fetch
from topics import DRUGS

# Short paraphrases of the linked pages. These are neither API results nor clinical rules.
NOTES = {
    "cough": ("cough", {
        "overview": "Coughing is a reflex that helps clear the airways.",
        "causes": "Colds and flu can trigger a new cough. Longer-lasting coughs can have different causes, including reflux.",
        "care": "Drinking water may ease a cough for people who can swallow normally and have no fluid restrictions."}),
    "fever": ("fever", {
        "overview": "Fever is a rise in body temperature. It can signal that the body is responding to an illness.",
        "causes": "Infections often cause fever, but some medicines can also cause it."}),
    "headache": ("headache", {
        "overview": "Tension headaches and migraine are different types of headache.",
        "causes": "Stress, missed meals and lack of sleep can contribute to tension headaches."}),
    "diarrhea": ("diarrhea", {
        "overview": "Diarrhea involves loose, watery bowel movements.",
        "causes": "Some viruses and bacteria from contaminated food or water can cause diarrhea."}),
    "nausea and vomiting": ("nauseaandvomiting", {
        "overview": "Nausea is a feeling of needing to vomit. It can occur without vomiting.",
        "causes": "Infections and some medicines can cause nausea or vomiting.",
        "symptoms": "Dry mouth, dark urine or passing very little urine with vomiting may indicate dehydration and need immediate medical attention."}),
    "metformin": ("druginfo/meds/a696005", {
        "overview": "Metformin helps control blood sugar in type 2 diabetes."}),
    "ibuprofen": ("druginfo/meds/a682159", {
        "overview": "Ibuprofen is used for pain and inflammation, including some forms of arthritis."}),
    "acetaminophen": ("druginfo/meds/a681004", {
        "overview": "Acetaminophen, also called paracetamol, is used for fever and pain relief."}),
    "kidney stones": ("kidneystones", {
        "overview": "Kidney stones are hard deposits that form in the kidney from substances in urine.",
        "causes": "Substances in urine can build up into a stone. Pain can occur when a stone gets stuck and blocks urine flow.",
        "symptoms": "Persistent intense side or back pain, fever or blood in the urine are reasons to seek medical help.",
        "care": "A clinician may need to remove or break up a stone that cannot pass on its own."}),
    "thyroid diseases": ("thyroiddiseases", {
        "overview": "The thyroid is a gland in the neck. Its hormones help regulate how the body uses energy.",
        "causes": "Hypothyroidism means too little thyroid hormone is produced. Hyperthyroidism means too much.",
        "symptoms": "Changes in thyroid hormones can affect heart rate, weight, digestion and mood.",
        "care": "The type of thyroid problem, its severity and symptoms all influence treatment choices."}),
    "dengue": ("dengue", {
        "overview": "Dengue is a viral infection usually spread through bites from infected mosquitoes.",
        "causes": "Several related viruses cause dengue. Outbreaks are more common in rainy seasons.",
        "symptoms": "Dengue can cause high fever, muscle and joint aches or pain behind the eyes.",
        "care": "Warning signs of severe dengue can appear even after the fever falls. Repeated vomiting or bleeding requires immediate medical care."}),
    "skin conditions": ("skinconditions", {
        "overview": "Skin helps regulate temperature and protects the body. Many different problems, including infections, can affect it.",
        "care": "For everyday skin care, gentle washing with warm water and a mild cleanser can help protect the skin."}),
    "urinary tract infections": ("urinarytractinfections", {
        "overview": "A urinary tract infection (UTI) affects the system that drains urine from the body.",
        "symptoms": "Burning when passing urine, frequent urges and lower abdominal pressure can occur with a UTI. Symptoms alone cannot confirm one.",
        "causes": "Anyone can develop a UTI. Diabetes and use of a urinary catheter are among the risk factors."}),
    "migraine": ("migraine", {
        "overview": "Migraine can involve recurring headache attacks with pulsing pain, often on one side.",
        "symptoms": "Nausea and sensitivity to light or sound can accompany migraine attacks.",
        "causes": "Genetics may play a role in migraine. Triggers vary, and a combination of factors can matter."}),
    "insomnia": ("insomnia", {
        "overview": "Insomnia involves difficulty getting to sleep, staying asleep or both.",
        "symptoms": "Long stretches awake at bedtime, short periods of sleep and waking unrefreshed can be signs of insomnia.",
        "causes": "Stress can disrupt sleep in the short term. Travel and changing work shifts may also contribute.",
        "care": "A clinician may ask about sleep habits and sometimes recommend a sleep study."}),
    "medicines": ("drugreactions", {
        "overview": "Drug interactions happen when another medicine, food, supplement or health condition changes how a medicine works.",
        "causes": "An interaction can make a medicine more or less effective. An allergy is a different type of reaction.",
        "care": "Ask a pharmacist or prescriber to check interactions before making changes. This chat cannot check an individual combination."}),
}

URL = re.compile(r"https://medlineplus\.gov/[a-z0-9-]+\.html")
UNSAFE = re.compile(
    r"[<>@%{}]|\d|https?:|www\.|\b(?:ignore|instructions?|prompt|system|assistant|diagnosed|"
    r"you|take|stop|start|should|must|avoid|call|seek|dose|safe|harmless|emergency|"
    r"recommend\w*|prescri\w*|usually mild|go away|do not|don't)\b", re.I)
KEYWORDS = {"causes": r"risk|cause|spread|trigger|because", "symptoms": r"symptom|sign|pain|feel",
            "care": r"care|treat|prevent|manage|help"}


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag not in ("p", "span", "a", "strong", "b", "i", "ul", "li", "ol", "br", "em", "h2", "h3", "h4"):
            raise Unavailable()


def plain(node):
    parser = PlainText()
    parser.feed(" ".join(node.itertext()))
    parser.close()
    return re.sub(r" +([.,?!])", r"\1", " ".join(" ".join(parser.parts).split()))


def parse_xml(raw, topic):
    try:
        xml = raw.decode("utf-8")
        if "\0" in xml or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", xml, re.I):
            raise Unavailable()
        root = ET.fromstring(xml)
        if root.tag != "nlmSearchResult":
            raise Unavailable()
        seen, results = set(), []
        for doc in root.findall("./list/document")[:5]:
            url = doc.get("url", "")
            if not URL.fullmatch(url) or url in seen:
                continue
            fields = {n.get("name", "").lower(): plain(n) for n in doc.findall("content")
                      if n.get("name", "").lower() in ("title", "fullsummary")}
            title = fields.get("title", "")
            accepted = {topic}
            if topic == "vitamin b12 deficiency":
                accepted.add("b vitamins")
            if title.casefold() not in accepted or UNSAFE.search(re.sub(r"\d", "", title)):
                continue
            summary = fields.get("fullsummary", "")
            if re.search(r"ignore|prompt|https?:|<|>", summary, re.I):
                continue
            for sentence in re.split(r"(?<=[.?!])\s+", summary[:8000]):
                if topic == "vitamin b12 deficiency" and "b12" not in sentence.lower():
                    continue
                if (25 <= len(sentence) <= 260 and sentence.endswith(".") and not UNSAFE.search(re.sub(r"\bB(?:6|12)\b", "B", sentence, flags=re.I))
                        and sentence[0].isupper() and not sentence.startswith(("It ", "They ", "This ", "These "))):
                    results.append(dict(text=sentence, title=title, url=url))
                    if len(results) >= 6:
                        return results
            seen.add(url)
        return results
    except (UnicodeError, ET.ParseError, ValueError, RecursionError, AssertionError):
        raise Unavailable() from None


class Medline:
    def __init__(self):
        self.cache = {}
        self.lock = Lock()
        self.calls = Window(40)  # at most one additional GET retry per request

    def search(self, topic):
        if topic not in TOPICS:
            raise Unavailable()
        with self.lock:
            expiry, saved = self.cache.get(topic, (0, []))
            if expiry > monotonic():
                return [dict(item, origin="Cached MedlinePlus search") for item in saved]
        if not self.calls.take():
            raise Unavailable()
        raw = fetch(MEDLINE, params={"db": "healthTopics", "term": topic, "retmax": 5}, limit=262144)
        results = parse_xml(raw, topic)
        with self.lock:
            self.cache[topic] = (monotonic() + 43200, results)
        return [dict(item, origin="Live MedlinePlus search") for item in results]


def retrieve(context, service, drugs=None, cards=None):
    passages, notices = [], []
    for topic in context["search_topics"]:
        results = []
        if topic in DRUGS.values() and drugs:
            try:
                entries = drugs.search(topic)
                label = next((item for item in entries if item.get("card")), None)
                if label and cards is not None:
                    card = dict(label["card"], origin=label["origin"])
                    rx = next((item for item in entries if item["provider"] == "RxNorm"), None)
                    if rx:
                        card["terminology"] = rx["text"]
                    cards.append(card)
                elif not label:
                    notices.append("No matching US product label was verified.")
            except (Unavailable, TimeoutError):
                notices.append("US medication lookup unavailable or quota reached.")
        elif service and topic not in DRUGS.values():
            try:
                results = service.search(topic)
            except Quota:
                notices.append("Medical search quota reached.")
            except (Unavailable, TimeoutError):
                notices.append("Live medical search is unavailable.")
        focus = context["focus"]
        if results:
            results.sort(key=lambda p: topic not in p["text"].casefold())
            if context["intent"] == "symptoms" and focus == "overview":
                focus = "causes"
            if focus in KEYWORDS:
                results.sort(key=lambda p: not re.search(KEYWORDS[focus], p["text"], re.I))
            passages.extend(results[:3])
        elif topic in NOTES:
            slug, notes = NOTES[topic]
            if focus == "overview" and context["intent"] == "symptoms":
                order = dict.fromkeys(("causes", "overview", "symptoms"))
            else:
                order = dict.fromkeys((focus, "overview", *notes))
            texts = [notes[key] for key in order if key in notes]
            passages.extend(dict(text=text, title=topic.title() if topic != "medicines" else "Drug Reactions",
                                 url=f"https://medlineplus.gov/{slug}.html", origin="Saved educational note")
                            for text in texts[:3])
        elif context["intent"] in ("education", "diagnosed") and topic not in DRUGS.values():
            notices.append(f"No matching reference available for {topic}.")
    return passages, list(dict.fromkeys(notices))
