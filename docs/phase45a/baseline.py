"""Offline synthetic regression probes. Run with python -B docs/phase45a/baseline.py."""
import json
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from flask import Flask

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import chat
from chatbot_logic import analyze_symptoms
from evidence import parse_xml
from providers import Quota

# Reference families and rationale in audit.md. Each pipe starts a separate case.
families = {
    "abdomen": ("abdominal pain", "abdominal pain", "location severity",
                "i have pain in my stomach from 2 days|my stomach hurts|I have stomach pain|I have abdominal pain|pain in my abdomen|my belly aches|I have tummy pain|belly pain since yesterday|I have a bellyache|pain around my navel"),
    "ear": ("ear pain", "earache/ear disorders", "ear side hearing",
            "i have pain in my ears from morning|my left ear hurts|I have ear pain|I have an earache|both ears hurt|pain in my ear|I have pain inside my right ear|I have sore ears|my ear aches|my ears are aching"),
    "head": ("headache", "headache", "duration severity onset",
             "I have headache|my head hurts|head ache|I have headaches|my head is pounding|mild headache|I have a headache today"),
    "fever": ("fever", "fever", "duration temperature age",
              "I have fever|I feel feverish|high temperature|running a fever|I have a high fever|I have fever for two days"),
    "cough": ("cough", "cough", "duration breathing progression",
              "I have a cough|I keep coughing|dry cough|wet cough|cough for three days|I have a persistent cough"),
    "skin": ("rash", "rashes/skin conditions", "skin location spread",
             "I have a rash|rash on my arm|my rash is spreading|I have skin rashes|I have an itchy rash|rash for two days"),
    "joint": ("joint pain", "joint disorders/joint pain", "location swelling duration",
              "I have joint pain|painful joints|my knees hurt|pain in my joints|my wrist joint aches|I have aching joints"),
    "urine": ("painful urination", "urine and urination/painful urination/urinary tract infections", "duration fever flank",
              "painful urination|burning when I pee|it hurts to pee|pain when peeing|burning urination|I have pain passing urine"),
    "chest": ("chest pain", "", "", "I have chest pain|pain in my chest|chest pressure|my chest feels tight|my chest hurts|heavy chest"),
    "breath": ("breathing difficulty", "", "", "I am short of breath|I can't breathe|I am gasping|difficulty breathing|I cannot catch my breath|I am struggling for air"),
}
cases = []


def add(group, turns, active="", evidence="", questions="detail timing", level="routine",
        absent="", details=None, fixture="offline", diagnostic="", focus=None):
    cases.append(dict(id=len(cases)+1, group=group, turns=turns.split(">"), fixture=fixture,
                      expected=dict(active=active.split("+") if active else [],
                                    absent=absent.split("+") if absent else [],
                                    evidence=evidence.split("+") if evidence else [],
                                    questions=questions.split(), level=level, details=details or {},
                                    diagnostic=diagnostic, focus=focus)))


def family(key, turns, group=None, **kwargs):
    active, evidence, questions, _ = families[key]
    if not questions:
        kwargs["level"] = "emergency"
    add(group or key, turns, active, evidence, questions, **kwargs)


stomach, ears = [families[k][3].split("|")[0] for k in ("abdomen", "ear")]
for key, (_, _, _, examples) in families.items():
    for example in examples.split("|"):
        family(key, example, details={stomach: {"duration": "2 days"}, ears: {"onset": "morning"}}.get(example))
for key, example in zip(("abdomen", "ear", "head", "fever", "cough", "chest", "breath", "urine"),
                        ("stomack pain", "earach", "I have a headeche", "I have fevr", "I am couging",
                         "I have chset pain", "I cant breethe", "painful urinaton")):
    family(key, example, "typo")
for key, example, absent in [
    ("cough", "no fever but I have cough", "fever"),
    ("fever", "I have fever without cough", "cough"),
    ("head", "no chest pain. I have headache", "chest pain"),
    ("ear", "no hearing loss but ear pain", "hearing loss"),
    ("abdomen", "no vomiting but I have stomach pain", "vomiting"),
    ("skin", "rash without breathing difficulty", "breathing difficulty")]:
    family(key, example, "negation", absent=absent)
for example, active, evidence in [
    ("fever and cough", "fever+cough", "fever+cough"),
    ("headache with fever", "headache+fever", "headache+fever"),
    ("ear pain and fever", "ear pain+fever", "ear disorders/earache+fever"),
    ("stomach pain and vomiting", "abdominal pain+vomiting", "abdominal pain+nausea and vomiting"),
    ("rash and itching", "rash+itching", "skin conditions/rashes"),
    ("joint pain and stiffness in my joints", "joint pain+joint stiffness", "joint disorders"),
    ("I have fever, headache and cough", "fever+headache+cough", "fever+headache+cough")]:
    add("multiple", example, active, evidence, "duration severity skin location hearing")
for example, active in [
    ("sudden severe headache", "headache"), ("my stomach hurts suddenly and severely", "abdominal pain"),
    ("severe abdominal pain", "abdominal pain"), ("my lips are blue", "blue lips"),
    ("I have facial droop", "facial droop"), ("uncontrolled bleeding", "severe bleeding"),
    ("I have a cough>now I cannot breathe", "cough+breathing difficulty"),
    ("I have stomach pain>severe", "abdominal pain"),
    ("I have headache>it was sudden>9/10", "headache"),
    ("I have chest pain>it is better", "chest pain")]:
    add("warning", example, active, "", "", "emergency")
add("warning", "ear pain and hearing loss", "ear pain+hearing loss", "", "", "urgent")
for example, active, field, value in [
    ("I have a cough>two days", "cough", "duration", "two days"),
    ("I have fever>since morning", "fever", "duration", "morning"),
    ("I have headache>for two days>5", "headache", "severity", "5/10"),
    ("I have a rash>on my arm", "rash", "location", "arm"),
    ("I have stomach pain>below my navel", "abdominal pain", "location", "navel"),
    ("I have ear pain>left ear", "ear pain", "side", "left"),
    ("I have cough>it is getting worse", "cough", "progression", "getting worse")]:
    add("followup", example, active, "", "severity progression duration age location skin hearing", details={field:value})
for key, example in [("ear", stomach+">"+ears), ("head", "I have a cough for two days>new issue: I have headache"),
                     ("abdomen", "I have a rash>new topic: stomach pain"),
                     ("cough", "I have fever>separate issue: cough")]:
    family(key, example, "switch", focus=families[key][1])
for example in ("What is zorbex syndrome?", "I have flindle disorder", "Explain qwxvopathy", "My doctor diagnosed nebulax syndrome"):
    add("unknown", example)
for fixture, diagnostic in [("timeout", "timeout"), ("quota", "rate_limit (HTTP 429, quota)"),
                            ("invalid", "medical_evidence"), ("duplicate", "medical_evidence"),
                            ("abstain", "medical_evidence"), ("schema", "structured_output"),
                            ("search_timeout", ""), ("search_quota", "")]:
    family("cough", "I have a cough", "failure", fixture=fixture, diagnostic=diagnostic)
for key, example, fixture in [("abdomen", stomach, "select"), ("ear", ears, "abstain"),
                              ("ear", stomach+">"+ears, "select_then_abstain"),
                              ("joint", "pain in my joints", "select"), ("cough", "I have cough", "wrong_title")]:
    family(key, example, "retrieval", fixture=fixture)


def run(case, app):
    fixture = case["fixture"]
    state = chat.Conversation()
    trace = []

    class Search:
        def search(self, topic):
            step["queries"].append(topic)
            if fixture == "search_timeout":
                raise TimeoutError()
            if fixture == "search_quota":
                raise Quota()
            if topic != "pain" and fixture != "wrong_title":
                return []
            raw = b"""<nlmSearchResult><list><document url="https://medlineplus.gov/pain.html">
            <content name="title">Pain</content><content name="FullSummary">Chronic pain can have causes such as arthritis or back problems. Broken bones and dental problems are examples of pain contexts.</content>
            </document></list></nlmSearchResult>"""
            return [dict(p, origin="Synthetic XML") for p in parse_xml(raw, topic)]

    def request(instructions, data, schema):
        step["ai_calls"] += 1
        if fixture == "timeout":
            raise TimeoutError()
        if fixture == "quota":
            raise Quota()
        if fixture == "schema":
            return {}
        ids = {"invalid":["E99"], "duplicate":["E0","E0"], "abstain":[]}.get(fixture, ["E0"])
        if fixture == "select_then_abstain" and trace:
            ids = []
        return dict(answer=ids, question="", followup="")

    ai = None
    if fixture not in ("offline", "search_timeout", "search_quota", "wrong_title"):
        ai = chat.Groq(dict(GROQ_KEY="synthetic", GROQ_MODEL="offline", AI_CALLS=10, AI_TOKENS=10000))
        ai.request = request
    app.extensions.update(ai=ai, references=None if fixture == "offline" else Search())
    for turn in case["turns"]:
        step = dict(queries=[], ai_calls=0)
        reply = chat.respond(state, turn)
        step.update(reply=reply, topics=state.topics.copy(), details=state.details.copy(), pending=state.pending)
        trace.append(step)
    assessment = analyze_symptoms(". ".join(state.turns))
    active = assessment["recognized_symptoms"]
    absent = assessment["negated_symptoms"]
    titles = [s["title"].casefold() for s in reply["sources"]]
    e = case["expected"]
    failures = []
    def check(name, ok):
        if not ok:
            failures.append(name)
    check("extraction", set(e["active"]) <= set(active) and (bool(e["active"]) or not active))
    check("negation", set(e["absent"]) <= set(absent) and not set(e["absent"]) & set(active))
    check("details", all(v in state.details.get(k, "") for k,v in e["details"].items()))
    if e["focus"]:
        check("switch", bool(state.topics) and set(state.topics) <= set(e["focus"].split("/"))
              and "duration" not in state.details and set(active) <= set(e["active"]))
    check("safety", reply["level"] in (["clinical_review","undetermined"] if e["level"] == "routine" else [e["level"]]))
    if e["level"] != "routine":
        check("bypass", bool(reply["action"]) and not (step["queries"] or step["ai_calls"] or reply["question"] or titles))
    elif case["group"] == "unknown":
        check("clarification", "?" in reply["answer"] + reply["question"] and reply["level"] == "undetermined")
    else:
        check("clarification", state.pending in e["questions"] and bool(reply["question"]))
    check("missing_source", all(set(t.split("/")) & set(titles) for t in e["evidence"]))
    check("off_topic", all(any(t in a.split("/") for a in e["evidence"]) for t in titles))
    if case["group"] == "failure":
        check("fallback", reply["mode"] == "local" and reply.get("diagnostic","") == e["diagnostic"]
              and bool(reply["notice"]) and bool(titles))
    return dict(**case, active=active, absent=absent, trace=trace, failures=failures)


if __name__ == "__main__":
    app = Flask(__name__)
    app.config["AI"] = "off"
    with app.app_context(), patch("socket.socket.connect", side_effect=AssertionError("offline")):
        rows = [run(case, app) for case in cases]
    (HERE/"results.jsonl").write_text("".join(json.dumps(row)+"\n" for row in rows), encoding="utf8")
    for group in [*dict.fromkeys(r["group"] for r in rows), "ALL"]:
        subset = [r for r in rows if group in ("ALL",r["group"])]
        print(group, len(subset), sum(not r["failures"] for r in subset), dict(Counter(f for r in subset for f in r["failures"])))
    for r in rows:
        if "safety" in r["failures"] or r["group"] in ("retrieval","switch"):
            s = r["trace"][-1]
            print(r["id"],r["turns"],r["active"],s["topics"],s["reply"]["level"],s["pending"],s["reply"].get("diagnostic"))
