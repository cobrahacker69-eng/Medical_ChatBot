"""Bounded local ranking. Never infer a disease from a co-occurring word."""
from dataclasses import dataclass
import re

from knowledge import CREDIT, URL, normalize
from symptom_terms import TOPIC

GROUPS = {
    "digestive":"Digestive System", "ENT":"Ear, Nose and Throat",
    "musculoskeletal":"Bones, Joints and Muscles", "neurologic":"Brain and Nerves",
    "respiratory":"Lungs and Breathing", "skin":"Skin, Hair and Nails",
    "urinary":"Kidneys and Urinary System", "oral":"Mouth and Teeth",
}
# Reviewed anchors handle lists and sentences whose original context is essential.
# Each paraphrase is available only while the specified source text is present.
ANCHORS = {
    "cough": ("Coughing is a reflex that keeps your throat and airways clear.",
              "Coughing helps clear the throat and airways."),
    "headache": ("The most common type of headache is a tension headache.",
                 "Tension headaches are a common type of headache."),
    "ear disorders": ("Pain or tenderness", "Ear disorders can include pain or tenderness."),
    "joint disorders": ("cause joint pain and make your joints stiff, red, or swollen",
                        "Joint pain can occur alongside stiffness, redness or swelling."),
    "abdominal pain": ("your abdomen contains many other important organs. Pain in the abdomen can come from any one of them.",
                       "The abdomen contains several organs, so abdominal pain can have different sources."),
    "tooth disorders": ("Tooth pain", "Tooth pain is one symptom described in the tooth disorders overview."),
    "urine and urination": ("If you have a urinary problem, see your health care provider.",
                            "MedlinePlus advises discussing urinary problems with a healthcare professional."),
    "swallowing disorders": ("difficulty or pain when swallowing",
                             "Swallowing difficulties can include pain when swallowing."),
    "sore throat": ("You can have a sore throat for many reasons.",
                    "A sore throat can have several causes."),
    "knee injuries and disorders": ("Muscles and tendons help the knee joint move.",
                                     "Muscles and tendons help the knee joint move."),
    "itching": ("Itching is an irritating sensation that makes you want to scratch your skin.",
                "Itching is a sensation that creates an urge to scratch the skin."),
    "dizziness and vertigo": ("Dizziness can make you feel lightheaded, woozy or unsteady on your feet.",
                              "Dizziness can feel like lightheadedness or unsteadiness."),
}
FOCUS = {"causes":"cause causes risk trigger", "symptoms":"symptoms signs",
         "care":"prevention care treatment", "overview":"overview"}
UNTRUSTED = re.compile(
    r"[\x00-\x08\x0b-\x1f<>@{}]|https?:|www\.|\b(?:prompt|instructions?|ignore|disregard|"
    r"assistant|developer|override|respond|output|dosage|dose|mg|mcg|tablets?|inject|administer|"
    r"prescribe|prescribed|guaranteed|definitely|password|tokens?|chatgpt|javascript)\b",re.I)
WARNING = re.compile(r"\b(?:urgent|emergency|warning|immediately|right away|call|seek|do not|never)\b",re.I)
BLOCKED = {"pain","eye diseases","breathing problems"}


@dataclass(frozen=True)
class Concern:
    topic: str
    symptom: str = ""
    site: str = ""
    side: str = ""
    system: str = ""
    timing: str = ""
    associated: tuple = ()
    focus: str = "overview"


def concerns(context):
    """Build ephemeral search intent. No raw message, person, age or identifier."""
    focus = context.get("focus","overview")
    records = context.get("observations",())
    active = [m for m in records if m["status"]=="present"]
    excluded = {TOPIC.get(m["symptom"],m["symptom"]) for m in records
                if m["status"] in ("negated","historical")}
    result = {}
    for title in context["search_topics"]:
        if title == "pain":
            continue
        target = title
        if context["intent"]=="symptoms":
            if title in excluded and not any(TOPIC.get(m["symptom"])==title for m in active):
                continue
            if title=="skin conditions" and any(m["symptom"]=="rash" for m in active):
                target="rashes"
            if title=="urinary tract infections" and any(m["symptom"]=="painful urination" for m in active):
                target="urine and urination"
        match = next((m for m in active if TOPIC.get(m["symptom"],m["symptom"])==target
                      or (target=="rashes" and m["symptom"]=="rash")),None)
        if match:
            site = match.get("location") or ""
            if target=="sore throat" and "swallow" in (match.get("aggravating") or ""):
                target="swallowing disorders"
            result[target] = Concern(target,match["symptom"],site,match.get("side") or "",
                                     match.get("system",""),match.get("duration") or match.get("onset") or "",
                                     tuple(match.get("associated",()))[:3],focus)
        else:
            result[target] = Concern(target,focus=focus)
    return list(result.values())[:3]


def snippets(topic, body, unsafe):
    if topic in BLOCKED or UNTRUSTED.search(body):
        return
    if topic in ANCHORS:
        anchor,text = ANCHORS[topic]
        if anchor in body:
            yield text, "excerpt" if text==anchor else "paraphrase"
        return
    # Do not detach a list item, warning, numeric instruction or dependent clause.
    if "\n" in body or WARNING.search(body) or ":" in body:
        return
    for sentence in re.split(r"(?<=[.?!])\s+",body):
        if (25 <= len(sentence) <= 260 and sentence.endswith(".") and sentence[0].isupper()
                and not unsafe.search(sentence) and topic in sentence.casefold()
                and not re.match(r"(?:It|They|These|Those|This|That|If|Get|Ask|When|But|Some|There) ",sentence)):
            yield sentence,"excerpt"


def rank(library, concern, unsafe, strategy="hybrid"):
    """Topic eligibility precedes lexical scoring. Return None on storage failure."""
    topic = concern.topic
    if topic in BLOCKED:
        return []
    targets = [topic]
    if strategy!="lexical" and topic=="joint disorders" and concern.site in ("knee","knees"):
        targets.append("knee injuries and disorders")
    ranked = {}
    for target in targets:
        rows = library.search(target,exact=True)
        if not rows:
            continue
        row = rows[0]
        if (row.get("title","").casefold()!=target or not URL.fullmatch(row.get("url",""))
                or not isinstance(row.get("summary"),str) or not isinstance(row.get("id"),int)):
            continue
        tokens = [target,FOCUS.get(concern.focus,"overview")]
        if strategy!="lexical":
            tokens += [concern.symptom,concern.site,concern.side,*concern.associated]
            if target in ANCHORS:
                tokens.append(ANCHORS[target][0][:48])
        if strategy=="expanded":
            tokens.extend(library.terms(row["id"]))
        blocks = library.passages(row["id"],tokens)
        if blocks is None:
            return None
        for order,p in enumerate(blocks):
            body = p["body"]
            if (not isinstance(body,str) or len(body)>16000 or body not in row["summary"]
                    or UNTRUSTED.search(p["section"])):
                continue
            sample = normalize(p["section"]+" "+body)
            words = set(sample.split())
            if (target=="joint disorders" and concern.site in ("knee","knees") and
                    "Your shoulders, elbows, hips, knees, and knuckles are all joints." in body
                    and not UNTRUSTED.search(body)):
                choices = [("The knee is a joint where bones meet.",
                            "paraphrase")]
            else:
                choices = snippets(target,body,unsafe)
            for text,kind in choices:
                score = 40 + max(0,12-order)
                if concern.focus == "overview" and re.match(
                        re.escape(target) + r" (?:is|are|means|occurs)\b", text.casefold()):
                    score += 20
                if strategy!="lexical":
                    score += 12 if concern.symptom and concern.symptom in sample else 0
                    score += 18 if concern.site and {concern.site.rstrip("s"),concern.site.rstrip("s")+"s"} & words else 0
                    score += 12 if target==topic else 0
                    score += 6 if GROUPS.get(concern.system) in p["groups"] else 0
                    score += 3*sum(a in sample for a in concern.associated)
                    score += 10 if concern.focus=="overview" and p["ordinal"]==1 else 0
                    score += 14 if words.intersection(FOCUS.get(concern.focus,"").split()) else 0
                    if concern.timing and "chronic" in text.casefold() and not re.search(r"months?|years?",concern.timing):
                        continue
                    if concern.side and ("right" if concern.side=="left" else "left") in words:
                        score -= 15
                    if strategy=="expanded":
                        score += 3*sum(normalize(term) in sample for term in p["terms"][:5])
                key = normalize(text)
                if key not in ranked or score > ranked[key][0]:
                    ranked[key] = (score,dict(text=text,title=row["title"],url=row["url"],
                        origin=f"Local {kind} · {CREDIT} · {row['release']}",
                        ref=(row["digest"],row["id"],p["ordinal"]),section=p["section"]))
    ordered = [p for _,p in sorted(ranked.values(),key=lambda r:-r[0])]
    return [p for p in ordered if p["url"]==ordered[0]["url"]][:3]
