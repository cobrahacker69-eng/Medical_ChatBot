"""Local chat transport. Session data lives in server memory."""
from threading import Lock
from copy import deepcopy
from time import monotonic
import json
import re
import unicodedata
from datetime import datetime, timezone
from uuid import uuid4
from typing import Protocol

from flask import Blueprint, current_app, request, session, has_request_context
from accounts import allow_ai

from conversation import Conversation, LABELS, QUESTIONS, TOPICS, advance
from evidence import retrieve
from chat_review import background, navigation, project
from local_demo import failure
from providers import ProviderFailure
from groq_ai import Groq, configuration_issue, diagnostic, followup
from topics import DRUGS

api = Blueprint("chat", __name__, url_prefix="/api")
ID = re.compile("[0-9a-f-]{36}")
MAX_TURNS = 16
TTL = 1200


class ConversationRepository(Protocol):
    def create(self, owner): ...
    def list_owned(self, owner): ...
    def acquire(self, key, first): ...
    def save(self, state): ...
    def rename(self, key, title): ...
    def delete(self, key): ...


class Chats:
    """Session-scoped memory repository. Release each acquired state in finally."""
    def __init__(self):
        self.entries = {}
        self.lock = Lock()

    def prune(self):
        for k, value in list(self.entries.items()):
            if monotonic() - value.touched >= TTL and not value.lock.locked():
                del self.entries[k]

    def create(self, owner):
        cid = str(uuid4())
        state = self.acquire((owner, cid), True)
        if state:
            state.lock.release()
            return cid

    def list_owned(self, owner):
        with self.lock:
            self.prune()
            return sorted([dict(id=cid, title=s.title, created=s.created.isoformat(),
                                updated=s.updated.isoformat(), count=len(s.messages))
                           for (user, cid), s in self.entries.items() if owner == user],
                          key=lambda row: row["updated"], reverse=True)

    def save(self, state):
        state.touched = monotonic()
        state.updated = datetime.now(timezone.utc)

    def rename(self, key, title):
        state = self.acquire(key, False)
        if not state:
            return False
        try:
            state.title = title
            self.save(state)
            return True
        finally:
            state.lock.release()

    def delete(self, key):
        with self.lock:
            if key in self.entries and self.entries[key].lock.locked():
                return False
            self.entries.pop(key, None)
            return True

    def revoke(self, owner):
        # Detach even a busy state. A staged turn cannot republish a removed object.
        if owner:
            with self.lock:
                for key in list(self.entries):
                    if key[0] == owner:
                        del self.entries[key]

    def acquire(self, key, first):
        with self.lock:
            self.prune()
            if key not in self.entries:
                if not first or len(self.entries) >= 64:
                    return None
                self.entries[key] = Conversation()
            state = self.entries[key]
            if state.lock.acquire(blocking=False):
                return state
            return None


def validate_plan(plan, passages, options):
    """No generated prose, HTML, URLs, scores, urgency or other provider fields."""
    if not isinstance(plan, dict) or set(plan) != {"passages", "question"}:
        raise ProviderFailure("structured_output")
    ids, question = plan["passages"], plan["question"]
    if (not isinstance(ids, list) or len(ids) > 3
            or any(type(i) is not int or not 0 <= i < len(passages) for i in ids)
            or len(set(ids)) != len(ids) or question not in (options or [""])):
        raise ProviderFailure("medical_evidence")
    return ids, question


def response_status(reply):
    if reply["level"] == "emergency":
        return "Independent emergency response"
    if reply["level"] == "urgent":
        return "Independent safety assessment"
    if reply["mode"] == "ai":
        return "Groq-assisted · cited evidence" if reply["sources"] else "Groq-assisted follow-up"
    origins = [item["origin"] for item in reply["sources"] + reply.get("medications", [])]
    if any(o.startswith("Live") for o in origins):
        return "Live medical information"
    if any(o.startswith("Cached") for o in origins):
        return "Cached medical information"
    if any(o.startswith("Local ") for o in origins):
        return "Local MedlinePlus information"
    return "Local educational fallback"


ANSWERS = {
    **{key: ["Yes", "No"] for key in ("loss", "hearing", "fever", "spread", "swelling", "flank")},
    "severity": ["Mild", "Moderate", "Severe"],
    "duration": ["1 day", "2 days", "1 week"],
    "side": ["Left", "Right", "Both"],
    "progression": ["Improving", "Getting worse"],
    "focus": ["Symptoms", "Causes", "Care"],
}


def respond(state, message):
    previous_concern = state.active_id
    reply = compose_reply(state, message)
    if previous_concern != state.active_id:
        state.review_note = ""
        state.note_revision += 1
    if reply["level"] not in ("emergency", "urgent") and not reply["sources"]:
        site = background(state)
        if site:
            reply["reading"] = site
    if state.assessments:
        # Evidence abstention can turn a general information request into an incomplete assessment.
        state.assessment.update(level=reply["level"],action=reply["action"])
    if reply.get("evidence_state") in ("database_unavailable", "provider_unavailable", "insufficient", "partial"):
        from operations import record
        record("retrieval_gap")
    reply["status"] = response_status(reply)
    if has_request_context():
        if reply.get("question") and reply["level"] not in ("urgent", "emergency"):
            reply["choices"] = ANSWERS.get(state.pending, [])
        reply.pop("diagnostic",None)
        reply.pop("evidence_state",None)
    return reply


def compose_reply(state, message):
    reply, work = advance(state, message)
    reply.setdefault("medications", [])
    # A disclosure is not a medication question. Never send it to the drug
    # adapter or a composer. Keep existing urgent and emergency actions intact.
    if re.fullmatch(r"(?:i am|i'm|im) allergic to [a-z -]+[.!]?", message, re.I) and work:
        if reply["level"] in ("information", "undetermined"):
            text = "You mentioned an allergy. Is this past history or are symptoms happening now?"
            reply.update(answer=text, guidance=text, question="", education=[])
        return reply
    destination = navigation(message)
    if destination and reply["level"] in ("undetermined", "information") and not state.safety:
        kind, text = destination
        reply.update(navigation=kind, answer=text, guidance=text, question="", education=[],
                     level="information", label=LABELS["information"], reasons=[], action="")
        state.pending = ""
        return reply
    if not work:
        if reply["level"] in ("emergency","urgent"):
            reply["evidence_state"] = "safety"
        return reply
    context, options = work
    # These server-owned fields are context only. A plan cannot replace them.
    context.update(urgency=reply["level"],change=state.turn_kind)
    services = current_app.extensions
    consent_blocked = bool(services["ai"] and has_request_context() and
                           (request.headers.get("X-Disable-AI")=="1" or not allow_ai()))
    if consent_blocked:
        services = dict(services, ai=None)
    # Only explicitly labelled abbreviations are eligible for interpretation.
    # A short unknown name in "Explain ..." must not become a provider prompt.
    term_request = re.fullmatch(r"(?:explain|define|what is) the term ([a-z]{2,4})\??",message,re.I|re.ASCII)
    if (term_request and isinstance(services["ai"], Groq) and not context["topics"] and context["intent"] == "education"
            and not context["symptoms"] and not context["negated"] and not context["past"]):
        try:
            term = services["ai"].interpret(term_request[1])
            if term in TOPICS and term not in DRUGS.values():
                context["topics"] = context["search_topics"] = state.topics = [term]
                reply["answer"] = f"Groq interpreted your question as {term}. Please correct this if needed."
                options = ["focus"]
        except Exception as exc:
            reply["diagnostic"] = diagnostic(exc)
            reply["answer"] = "Groq terminology lookup unavailable."
    cards = reply["medications"] = []
    lookup = dict(context, direct_definition=bool(re.fullmatch(
        r"(?:explain|define|what (?:is|are)) (?:a |an )?(?:aspirin|seizures?)[.?!]?", message, re.I)))
    passages, notices = retrieve(lookup, services["references"], services.get("drugs"), cards)
    observations = context.pop("observations",[])
    generated = ""
    educational = context["intent"] in ("education", "diagnosed")
    if not educational and context["focus"] == "overview":
        passages = [p for p in passages if p["text"] not in state.shared]
    elif educational:
        # Keep the focused result available, but prefer fresh evidence on "tell me more".
        if context["focus"] == "overview" and len(state.transcript) > 1:
            passages.sort(key=lambda p: p["text"] in state.shared)
        context["already_shown"] = [f"E{i}" for i, p in enumerate(passages) if p["text"] in state.shared]
    if not educational and not passages and context["focus"] != "overview":
        notices.append("I couldn’t find a matching reference for this question.")
    if educational and not passages and not cards:
        if reply["level"] == "information":
            reply.update(level="undetermined", label=LABELS["undetermined"])
        reply["answer"] = (reply["answer"] + " I couldn't verify an explanation for that question. Try a different term or ask a healthcare professional.").strip()
        options = [key for key in options if key in ("location","detail")]
        if not context["topics"] and not options:
            reply["answer"] += " Could you check the spelling or describe the symptoms?"
    if set(context["topics"]) & {*DRUGS.values(), "medicines"}:
        notices.append("Check the exact product with a pharmacist or prescriber before changing treatment.")
    # Deterministic fallback uses the same evidence and only unanswered fields.
    ids = [0] if passages else []
    if len(passages) > 1 and context["focus"] == "overview" and educational:
        ids.append(1)
    if len(context["search_topics"]) >= 2 and passages:
        first = {}
        for i,p in enumerate(passages):
            first.setdefault(p["url"],i)
        ids = list(first.values())[:3]
    state.pending = options[0] if options else ""
    # No evidence to order on routine short answers. Keep the local clarification.
    local_only = isinstance(services["ai"],Groq) and not passages and (
        not context["search_topics"] or bool(set(context["topics"]) & set(DRUGS.values())))
    if services["ai"] and (passages or options) and not local_only:
        try:
            texts = [p["text"] for p in passages]
            if isinstance(services["ai"], Groq):
                context["evidence_topics"] = {f"E{i}":p["title"] for i,p in enumerate(passages)}
                plan, generated = services["ai"].compose(context, texts, options, message)
            else:
                plan = services["ai"].generate(context, texts, options)
            # Explicit abstention can leave the question empty. The local
            # controller retains the next safe field instead of forcing an ID.
            choices = [*options,""] if context.get("abstained") else options
            selected, question = validate_plan(plan,passages,choices)
            if not selected and passages:
                # Keep the internal legacy signal without revealing it in HTTP responses.
                if not context.get("abstained") and (not isinstance(services["ai"],Groq) or not question):
                    reply["diagnostic"] = "medical_evidence"
                ids = []
                state.pending = question or state.pending
                if (not context.get("abstained") and not question and not educational and len(context["search_topics"])==1
                        and passages[0]["origin"]=="Saved educational note"
                        and passages[0]["title"].casefold() in context["symptoms"]):
                    # Only an independently matched, current-symptom overview may survive
                    # an empty legacy plan. No retrieved passage is forced into an answer.
                    ids = [0]
                    notices.append("Only a saved symptom overview is available.")
                else:
                    notices.append("I couldn't verify a relevant passage for this question.")
            else:
                ids, state.pending = selected,question
                if ids or plan["question"]:
                    reply["mode"] = "ai"
                if ids and context.get("validated_lead") and not reply["answer"].startswith("Groq interpreted"):
                    if (educational and not reply["answer"]) or reply["answer"].startswith("I can help sort through"):
                        reply["answer"]=context["validated_lead"]
        except Exception as exc:
            # This boundary covers optional generation only. Never catch safety failures here.
            generated = ""
            reply["diagnostic"] = diagnostic(exc)
            if reply["diagnostic"] == "medical_evidence" and any(
                    p["origin"] != "Saved educational note" for p in passages):
                ids = []
                notices.append("I couldn't verify a relevant passage for this question.")
            else:
                notices.append("The AI quota is unavailable. Using local information." if
                               "quota" in reply["diagnostic"] else "AI is unavailable. Using local information.")
    elif consent_blocked:
        notices.append("External AI is off for this chat. Using local information.")
    elif current_app.config["AI"] != "off" and not services["ai"]:
        reply["diagnostic"] = configuration_issue(current_app.config)
        notices.append("AI is not configured or enabled for this chat. Using local information.")
    if isinstance(services["ai"],Groq) and not local_only and (passages or options):
        event = "accepted" if reply["mode"]=="ai" else reply.get("diagnostic","fallback")
        services["ai"].outcome("abstained" if context.get("abstained") else event)
    if ids:
        state.evidence_refs = [passages[i]["ref"] for i in ids if "ref" in passages[i]]
    reply["guidance"] = reply["answer"]
    reply["education"] = []
    cited = set()
    for i in ids:
        passage = passages[i]
        if passage.get("self_care"):
            state.assessment["self_care"]="conditional education only"
        state.shared.add(passage["text"])
        reply["answer"] = (reply["answer"] + " " + passage["text"]).strip()
        reply["education"].append(passage["text"])
        if passage["url"] not in cited:
            reply["sources"].append({k: passage[k] for k in ("url", "title", "origin", "provider") if k in passage})
            cited.add(passage["url"])
    for card in cards:
        if card["daily"]:
            reply["sources"].append(dict(title=card["generic"].title() + " · full US label",
                                         provider="DailyMed", url=card["daily"], origin=card["origin"]))
    if state.pending:
        state.asked.add(state.pending)
        reply["question"] = followup(state.pending, generated) if reply["mode"] == "ai" else QUESTIONS[state.pending]
        if state.events[-1].get("question")==state.pending and not state.events[-1].get("changes"):
            reply["question"] = "If you can, give an approximate answer or say skip. " + reply["question"]
    requested = set(context["search_topics"]) - set(DRUGS.values())
    current = {m["symptom"] for m in observations if m["status"]=="present"}
    partial = bool(cited and (len(cited)<len(requested) or
                   (not educational and len(current)>len(cited))))
    if partial:
        notices.append("I found references for only part of your question.")
    if not cited and not cards and not notices and current and not state.evidence_refs:
        notices.append("I couldn't verify a matching reference for that description.")
    reply["evidence_state"] = ("partial" if partial else
                               "found" if cited else "clarify" if state.pending else "insufficient")
    if not cited and any("library is unavailable" in n for n in notices):
        reply["evidence_state"] = "database_unavailable"
    elif not cited and any("search quota" in n or "search is unavailable" in n for n in notices):
        reply["evidence_state"] = "provider_unavailable"
    reply["notice"] = " ".join(notices)
    return reply


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return result


def payload(fields):
    if request.mimetype != "application/json":
        return None
    try:
        data = json.loads(request.get_data().decode("utf-8"), object_pairs_hook=unique_fields)
    except (ValueError, RecursionError):
        return None
    if isinstance(data, dict) and set(data) == fields:
        return data
    return None


def chat_key(data):
    value = data.get("conversation") if data else None
    if isinstance(value, str) and ID.fullmatch(value):
        return session["csrf"], value


@api.get("/conversations")
def conversations():
    return {"items": current_app.extensions["chats"].list_owned(session.get("csrf"))}


@api.before_request
def require_workspace():
    if not session.guest and "identity" not in session:
        return failure("Open MedInsight and choose sign-in or guest access.", 403)


@api.post("/new")
def new_conversation():
    cid = current_app.extensions["chats"].create(session["csrf"])
    return {"id": cid} if cid else failure("Temporary chat storage is full. Delete a chat or wait for expiry.", 409)


@api.get("/restore")
def restore():
    cid = request.headers.get("X-Conversation", "")
    if not ID.fullmatch(cid) or "csrf" not in session:
        return failure("Invalid chat session.", 403)
    chats = current_app.extensions["chats"]
    key = session["csrf"], cid
    state = chats.acquire(key, False)
    if not state:
        if any(item["id"] == cid for item in chats.list_owned(key[0])):
            return failure("A reply is being prepared. Retry shortly.", 409)
        return failure("This temporary chat expired or is unavailable. Start a new chat and restate important details.", 410)
    try:
        state.touched = monotonic()
        return {"id": cid, "messages": list(state.messages), "turn": len(state.transcript)}
    finally:
        state.lock.release()


@api.post("/summary")
def summary():
    data = payload({"conversation"}) or payload({"conversation", "turn", "revision", "correction"})
    key = chat_key(data)
    if not key:
        return failure("Invalid conversation.", 400)
    state = current_app.extensions["chats"].acquire(key, False)
    if not state:
        return failure("Temporary chat unavailable. Reopen the conversation.", 409)
    try:
        if "correction" in data:
            note = data["correction"]
            if not isinstance(note, str) or len(note) > 400 or (note and not note.isprintable()):
                return failure("Use up to 400 printable characters.", 400)
            if (type(data["turn"]) is not int or data["turn"] != len(state.transcript)
                    or type(data["revision"]) is not int or data["revision"] != state.note_revision):
                return failure("The summary changed. Reopen it before editing.", 409)
            state.review_note = note.strip()
            state.note_revision += 1
        return project(state)
    finally:
        state.lock.release()


@api.post("/rename")
def rename():
    data = payload({"conversation", "title"})
    key = chat_key(data)
    title = data.get("title") if data else None
    if (not key or not isinstance(title, str) or not title.strip() or len(title) > 60
            or not title.isprintable()):
        return failure("Use a short title without personal details.", 400)
    if not current_app.extensions["chats"].rename(key, title.strip()):
        return failure("Chat unavailable.", 409)
    return {"renamed": True}


@api.post("/reset")
def reset():
    key = chat_key(payload({"conversation"}))
    if not key:
        return failure("Invalid chat identifier.", 400)
    chats = current_app.extensions["chats"]
    if not chats.delete(key):
        return failure("Please wait for the reply before resetting.", 409)
    return {"cleared": True}


@api.post("/chat")
def chat(save=None):
    data = payload({"conversation", "id", "turn", "message"})
    key = chat_key(data)
    if (not key or type(data["turn"]) is not int or data["turn"] < 0
            or not isinstance(data["id"], str) or not ID.fullmatch(data["id"])):
        return failure("Invalid chat request. Refresh and start a new chat.", 400)
    message = data["message"]
    if (not isinstance(message, str) or not 1 <= len(message) <= 1000
            or not any(c.isalnum() for c in message)
            or any(unicodedata.category(c).startswith("C") and c not in "\r\n\t" for c in message)):
        return failure("Enter 1–1,000 characters, including a letter or number. Remove hidden characters.", 400)
    if save:
        return save(data, message)
    chats = current_app.extensions["chats"]
    state = chats.acquire(key, data["turn"] == 0 and not request.headers.get("X-Restore-Required"))
    if not state:
        return failure("Chat expired, busy or unavailable. Retry or start a new chat.", 409)
    try:
        if data["id"] == state.last_id and data["turn"] == len(state.transcript) - 1:
            if state.last_input == message:
                return state.last_reply
            return failure("This message ID was already used.", 409)
        if data["turn"] != len(state.transcript):
            return failure("Chat out of sync. Please start a new chat.", 409)
        if len(state.transcript) >= MAX_TURNS or sum(map(len, state.transcript)) + len(message) > 3800:
            return failure("This demo chat is full. Start a new chat and restate important details.", 409)
        # Commit a turn only after composition succeeds. A retry sees the last
        # complete transcript even if a local adapter unexpectedly raised.
        staged = deepcopy(state, {id(state.lock):state.lock})
        reply = respond(staged, message.strip())
        vars(state).update(vars(staged))
        if not state.messages and state.title == "New chat":
            state.title = "Conversation " + state.created.strftime("%H:%M:%S UTC")
        state.messages.extend([dict(role="user", text=message), dict(role="assistant", reply=reply, date=datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC"))])
        chats.save(state)
        state.last_id, state.last_input, state.last_reply = data["id"], message, reply
        return reply
    finally:
        state.lock.release()
