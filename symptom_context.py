"""Local, span-based observations. No external or persistent storage."""
import re
from dataclasses import dataclass, replace
from symptom_terms import LOCATION, SYSTEM

NUMBER = r"(?:\d+(?:\.\d+)?|an?|one|two|three|four|five|six|seven|eight|nine|ten|several)"
PERIOD = re.compile(r"\b(?:(?:for|from|since) )?"+NUMBER+r" (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b(?! (?:ago|old))")
ONSET = re.compile(r"\b(?:suddenly|sudden|gradually|(?:from |since )?(?:yesterday night|this morning|yesterday|last night|today|morning|\d+(?::\d+)?(?:am|pm)))\b")
FREQUENCY = re.compile(r"\b(?:every (?:morning|night|day|evening)|daily|on and off|off and on|comes and goes|coming and going|constantly|constant|intermittent)\b")
CHARACTER = re.compile(r"\b(?:pounding|throbbing|burning|burns|sharp|dull|stabbing|aching|itchy|dry|wet|tight)\b")
CHANGE = re.compile(r"\b(?:getting (?:worse|better)|improving|worsening|spreading|unchanged|stable)\b")
TRIGGER = re.compile(r"\b(?:when (?:i )?|while |after |worse with |on )(?:walk(?:ing)?|swallow(?:ing)?|eat(?:ing)?|exercise|running|breath(?:e|ing)|standing|meals?)\b")
RELIEF = re.compile(r"\b(?:better (?:with|after)|relieved by|improves with) (?:rest|sitting|sleep|water|lying down)\b")
SUBJECT = re.compile(r"\b(?:my (?:brother|sister|mother|father|baby|son|daughter|child|wife|husband|friend|dad|mom)|he|she|they|i|my|his|her|their)\b")
RESOLVED = re.compile(r"\b(?:gone now|recently resolved|resolved|went away|stopped|no longer)\b")
SPLIT = re.compile(r"\b(?:and|but|however|also|while|with|plus)\b|[,;!?]|(?<!\d)\.(?!\d)")


@dataclass(frozen=True)
class Observation:
    symptom: str
    phrase: str
    status: str
    context: str
    remote_history: bool
    span: tuple
    original: str
    system: str
    location: str | None
    side: str | None
    onset: str | None
    duration: str | None
    frequency: str | None
    severity: str | None
    character: str | None
    progression: str | None
    aggravating: str | None
    relieving: str | None
    person: str | None
    resolved: bool
    associated: tuple = ()


def get(regex,text):
    m = regex.search(text)
    return m[0] if m else None


def anatomy(text):
    match = LOCATION.search(text)
    if not match:
        return None,None
    site = match[0]
    side = get(re.compile(r"\b(?:left|right|both)\b"),site)
    return re.sub(r"\b(?:left|right|both) ","",site),side


def observations(text, normalized, mentions, normalize, severity):
    if not mentions:
        return []
    # Map normalized tokens to original character ranges, including contractions.
    tokens = re.finditer(r"\bcan\s+not\b|[\w'’]+",text,re.I)
    offsets = []
    for token in tokens:
        parts = [token[0]] if token[0].isascii() and token[0].isalnum() else re.findall(r"\w+",normalize(token[0]))
        offsets.extend([token.span()]*len(parts))
    words = list(re.finditer(r"\w+",normalized))
    index = {m.start():i for i,m in enumerate(words)}
    found = []
    for mention,start,end in sorted(mentions,key=lambda x:(x[1],-x[2])):
        if start not in index:
            continue
        first = index[start]
        last = first + len(re.findall(r"\w+",normalized[start:end]))-1
        if last >= len(offsets):
            continue
        lo,hi = offsets[first][0],offsets[last][1]
        if found and found[-1][1:] == (lo,hi) and found[-1][0].symptom == mention.symptom:
            continue
        found.append((mention,lo,hi))
    records = []
    boundaries = [0]
    for (_,_,prev),(_,next_start,_) in zip(found,found[1:]):
        gap = text[prev:next_start]
        breaks = list(SPLIT.finditer(gap))
        if breaks:
            boundaries.append(prev+breaks[-1].end())
        else:
            boundaries.append(next_start)
    boundaries.append(len(text))
    person = None
    for i,(m,lo,hi) in enumerate(found):
        segment = normalize(text[min(lo,boundaries[i]):max(hi,boundaries[i+1])])
        who = get(SUBJECT,segment)
        if who:
            person = "self" if who in ("my","i") else who
        site,side = anatomy(segment)
        freq = get(FREQUENCY,segment)
        onset = get(ONSET,segment.replace(freq,"") if freq else segment)
        records.append(Observation(m.symptom,m.phrase,m.status,m.context,m.remote_history,(lo,hi),
            text[lo:hi],SYSTEM.get(m.symptom,"general"),site,side,onset,get(PERIOD,segment),
            freq,get(severity,segment),get(CHARACTER,segment),get(CHANGE,segment),get(TRIGGER,segment),
            get(RELIEF,segment),person,bool(RESOLVED.search(segment) and m.status=="historical")))
    # Associate only explicitly coordinated present mentions of the same person.
    for i in range(len(records)-1):
        a,b = records[i:i+2]
        gap = text[a.span[1]:b.span[0]]
        if (a.person == b.person and a.status == b.status == "present" and a.symptom != b.symptom
                and re.fullmatch(r"\s*(?:,|and|with|plus)\s*(?:my |a |i feel )?", gap,re.I)):
            records[i] = replace(a,associated=a.associated+(b.symptom,))
            records[i+1] = replace(b,associated=b.associated+(a.symptom,))
    return records
