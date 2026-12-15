"""Local chat transport. Session data lives in server memory."""
from threading import Lock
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
    if (not isinstance(ids, list) or len(ids) > 3 or (passages and not ids)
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
    return "Local educational fallback"


def respond(state, message):
    reply = compose_reply(state, message)
    reply["status"] = response_status(reply)
    return reply


def compose_reply(state, message):
    reply, work = advance(state, message)
    if not work:
        return reply
    context, options = work
    services = current_app.extensions
    if services["ai"] and has_request_context() and not allow_ai():
        services = dict(services, ai=None)
    if (isinstance(services["ai"], Groq) and not context["topics"] and context["intent"] == "education"
            and not context["symptoms"] and not context["negated"] and not context["past"]):
        try:
            term = services["ai"].interpret(message)
            if term in TOPICS and term not in DRUGS.values():
                context["topics"] = context["search_topics"] = state.topics = [term]
                reply["answer"] = f"Groq interpreted your question as {term}. Please correct this if needed."
                options = ["focus"]
        except Exception as exc:
            reply["diagnostic"] = diagnostic(exc)
            reply["answer"] = "Groq terminology lookup unavailable."
    cards = reply["medications"] = []
    passages, notices = retrieve(context, services["references"], services.get("drugs"), cards)
    generated = ""
    educational = context["intent"] in ("education", "diagnosed")
    if not educational and context["focus"] == "overview":
        passages = [p for p in passages if p["text"] not in state.shared]
    elif educational:
        # Keep the focused result available, but prefer fresh evidence on "tell me more".
        if context["focus"] == "overview" and len(state.turns) > 1:
            passages.sort(key=lambda p: p["text"] in state.shared)
        context["already_shown"] = [f"E{i}" for i, p in enumerate(passages) if p["text"] in state.shared]
    if not educational and not passages and context["focus"] != "overview":
        notices.append("I couldn’t find a matching reference for this question.")
    if educational and not passages and not cards:
        if reply["level"] == "information":
            reply.update(level="undetermined", label=LABELS["undetermined"])
        reply["answer"] = (reply["answer"] + " I couldn't verify an explanation for that question. Try a different term or ask a healthcare professional.").strip()
        options = []
    if set(context["topics"]) & {*DRUGS.values(), "medicines"}:
        notices.append("Check the exact product with a pharmacist or prescriber before changing treatment.")
    # Deterministic fallback uses the same evidence and only unanswered fields.
    ids = [0] if passages else []
    if len(passages) > 1 and context["focus"] == "overview" and educational:
        ids.append(1)
    if len(context["topics"]) == 2 and passages:
        other = next((i for i, p in enumerate(passages) if p["url"] != passages[0]["url"]), None)
        if other is not None:
            ids = [0, other]
    state.pending = options[0] if options else ""
    if services["ai"] and (passages or options):
        try:
            texts = [p["text"] for p in passages]
            if isinstance(services["ai"], Groq):
                plan, generated = services["ai"].compose(context, texts, options, message)
            else:
                plan = services["ai"].generate(context, texts, options)
            ids, state.pending = validate_plan(plan, passages, options)
            if ids or plan["question"]:
                reply["mode"] = "ai"
        except Exception as exc:
            # This boundary covers optional generation only. Never catch safety failures here.
            generated = ""
            reply["diagnostic"] = diagnostic(exc)
            notices.append("AI unavailable (" + reply["diagnostic"] + "). Using local selection.")
    elif current_app.config["AI"] != "off" and not services["ai"]:
        reply["diagnostic"] = configuration_issue(current_app.config)
        notices.append("AI is not configured (" + reply["diagnostic"] + "). Using local selection.")
    cited = set()
    for i in ids:
        passage = passages[i]
        state.shared.add(passage["text"])
        reply["answer"] = (reply["answer"] + " " + passage["text"]).strip()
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
    if not session.guest and "identity" not in session and request.endpoint != "chat.conversations":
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
        return {"id": cid, "messages": list(state.messages), "turn": len(state.turns)}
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
def chat():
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
    chats = current_app.extensions["chats"]
    state = chats.acquire(key, data["turn"] == 0 and not request.headers.get("X-Restore-Required"))
    if not state:
        return failure("Chat expired, busy or unavailable. Retry or start a new chat.", 409)
    try:
        if data["id"] == state.last_id and data["turn"] == len(state.turns) - 1:
            if state.last_input == message:
                return state.last_reply
            return failure("This message ID was already used.", 409)
        if data["turn"] != len(state.turns):
            return failure("Chat out of sync. Please start a new chat.", 409)
        if len(state.turns) >= MAX_TURNS or sum(map(len, state.turns)) + len(message) > 3800:
            return failure("This demo chat is full. Start a new chat and restate important details.", 409)
        reply = respond(state, message.strip())
        if not state.messages and state.title == "New chat":
            state.title = "Conversation " + state.created.strftime("%H:%M:%S UTC")
        state.messages.extend([dict(role="user", text=message), dict(role="assistant", reply=reply)])
        chats.save(state)
        state.last_id, state.last_input, state.last_reply = data["id"], message, reply
        return reply
    finally:
        state.lock.release()
