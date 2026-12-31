"""Local synthetic exercise only. No environment switch enables persistence."""
from datetime import datetime, timezone
from uuid import UUID

from flask import (Blueprint, current_app, g, request, session, redirect,
                   render_template, Response)

from accounts import checked, AuthError
from chat import chat, respond, MAX_TURNS
from database.connection import DatabaseUnavailable
from database.workspace import Workspace, SAVE, MEM
from local_demo import failure

bp = Blueprint("workspace", __name__)


def enabled():
    app = current_app
    db = app.extensions.get("account_db")
    return bool(app.testing and db is not None and db is app.extensions.get("synthetic_db")
                and db.url.host == "127.0.0.1" and session.get("identity"))


@bp.before_request
def identify():
    if not enabled():
        return failure("Sign in to the synthetic workspace.", 403)
    with session.guard:
        try:
            user = checked()
        except AuthError:
            return failure("Session unavailable. Sign in again.", 401)
        g.repo = Workspace(current_app.extensions["account_db"], user["uid"])


@bp.errorhandler(ValueError)
@bp.errorhandler(LookupError)
@bp.errorhandler(PermissionError)
@bp.errorhandler(DatabaseUnavailable)
def unavailable(exc):
    status = 503 if isinstance(exc, DatabaseUnavailable) else 409
    message = ("Database unavailable. Changes unconfirmed. Retry before sending again."
               if status == 503 else "Record unavailable or changed. Refresh and check consent.")
    if request.path.startswith("/api/"):
        return failure(message, status)
    return render_template("library.html", problem=message), status


def cid(value):
    if not isinstance(value, str):
        raise ValueError()
    return UUID(value)


@bp.post("/api/saved/new")
def new():
    return {"id": str(g.repo.create())}


@bp.get("/api/saved/restore")
def restore():
    revision, state = g.repo.restore(cid(request.headers.get("X-Conversation")))
    return dict(turn=revision, messages=state.messages, title=state.title)


@bp.post("/api/saved/chat")
def saved():
    return chat(store_turn)


def store_turn(data, message):
    repo = g.repo
    key = cid(data["conversation"])
    revision, state = repo.restore(key)
    if state.last_id == data["id"] and revision == data["turn"] + 1 and state.last_input == message:
        return state.last_reply
    if revision != data["turn"] or data["id"] in state.request_ids:
        raise ValueError()
    if revision >= MAX_TURNS or sum(map(len, state.transcript)) + len(message) > 3800:
        return failure("Chat full. Start a new conversation.", 409)
    reply = respond(state, message.strip())
    state.last_input = message
    try:
        with session.guard:
            if not enabled() or checked()["uid"] != repo.owner:
                raise PermissionError()
            repo.append(key, revision, data["id"], state, reply)
    except (AuthError, PermissionError, ValueError, LookupError, DatabaseUnavailable) as exc:
        # Never hide an urgent response if the commit failed.
        if reply["level"] in ("urgent", "emergency"):
            return dict(reply, unconfirmed=True)
        if isinstance(exc, AuthError):
            return failure('Sign in again. Save unconfirmed.', 401)
        raise
    return reply


def groups(rows):
    today = datetime.now(timezone.utc).date()
    for row in rows:
        age = (today - row.updated_at.astimezone(timezone.utc).date()).days
        yield ("Today" if age == 0 else "Yesterday" if age == 1 else
               "Previous seven days" if age <= 8 else "Older conversations"), row


@bp.route("/library", methods=["GET", "POST"])
def library():
    query = request.form.get("query", "").strip()
    offset = int(request.form.get("offset", "0"))
    if len(query) > 60 or not 0 <= offset <= 10000 or "\x00" in query:
        raise ValueError()
    with g.repo.access() as (_, grants):
        allowed = bool(grants[SAVE])
    rows = g.repo.page(query, offset) if allowed else []
    return render_template("library.html", allowed=allowed, groups=groups(rows[:10]),
                           query=query, more=len(rows)>10, offset=offset)


@bp.post("/manage")
def manage():
    data = request.form
    action = data.get("action")
    if action == "rename":
        title = data.get("title", "").strip()
        if not title.isprintable() or not 1 <= len(title) <= 60:
            raise ValueError()
        g.repo.rename(cid(data.get("id")), title)
    elif data.get("confirm") != "yes":
        raise ValueError()
    elif action == "delete":
        g.repo.delete(cid(data.get("id")))
    elif action == "purge":
        g.repo.purge()
        return redirect("/settings#manage")
    elif action == "export":
        output = bytearray()
        for kind, row in g.repo.export():
            output.extend((current_app.json.dumps({kind: row}) + "\n").encode())
            if len(output) > 16000000:
                raise ValueError()
        response = Response(bytes(output), mimetype="application/x-ndjson")
        response.headers["Content-Disposition"] = "attachment; filename=workspace.ndjson"
        return response
    elif action == "forget":
        g.repo.forget()
        return redirect("/health")
    elif action == "remove":
        g.repo.change(data.get("purpose"), {}, data.get("id"), True)
        return redirect("/health")
    elif action == "clear":
        g.repo.clear()
    elif action in ("grant", "withdraw"):
        g.repo.decide(data.get("purpose"), action == "grant")
        return redirect("/settings#data")
    else:
        raise ValueError()
    return redirect("/library")

def overview():
    if not enabled():
        return {}
    from database.accounts import POLICY
    from database.models import HealthProfile, Consent
    from sqlalchemy import select
    repo = Workspace(current_app.extensions["account_db"], session["identity"]["uid"])
    try:
        with repo.access() as (s, grants):
            configured = bool(grants[MEM] and s.get(HealthProfile, repo.owner))
            sharing = s.scalar(select(Consent.granted).filter_by(
                user_id=repo.owner, purpose="external_ai", policy_version=POLICY)
                .order_by(Consent.recorded_at.desc(), Consent.id).limit(1))
            recent = repo.recent(s, "", 0, 4) if grants[SAVE] else []
        return dict(grants=grants, configured=configured, sharing=sharing, recent=recent)
    except (PermissionError, DatabaseUnavailable, LookupError):
        return dict(offline=True)

GROUPS = ("allergies", "conditions", "medications")
STATUSES = ("Uncertain", "User reported", "Needs professional verification")
AGES = ("", "Under 18", "18-39", "40-64", "65+")


def field(key):
    value = request.form.get(key, "").strip()
    if len(value) > 160 or not value.isprintable():
        raise ValueError()
    return value


@bp.route("/health", methods=["GET", "POST"])
def health():
    if request.method == "POST":
        group = field("group")
        if group == "personal":
            values = dict(age=field("age"), preference=field("preference"))
            if values["age"] not in AGES:
                raise ValueError()
        else:
            values = dict(name=field("name"), status=field("status"), notes=field("notes"))
            if not values["name"] or values["status"] not in STATUSES:
                raise ValueError()
            if group == "medications":
                values.update(dose=field("dose"), frequency=field("frequency"))
        g.repo.change(group, values, field("id"))
        return redirect("/health")
    with g.repo.access() as (_, grants):
        allowed = bool(grants[MEM])
    return render_template("health.html", allowed=allowed, groups=GROUPS, statuses=STATUSES,
                           ages=AGES, record=g.repo.health() if allowed else None)

@bp.route("/timeline", methods=["GET", "POST"])
def timeline():
    chat_id = field("chat")
    day = field("day")
    start = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc) if day else None
    offset = int(request.form.get("offset", "0"))
    if not 0 <= offset <= 10000 or (start and start.year == 9999):
        raise ValueError()
    with g.repo.access() as (_, grants):
        allowed = bool(grants[SAVE])
    rows = g.repo.timeline(start, cid(chat_id) if chat_id else None, offset) if allowed else []
    return render_template("timeline.html", rows=rows[:10], more=len(rows)>10, offset=offset,
                           day=day, chat=chat_id, allowed=allowed)

@bp.post("/api/saved/review")
def review():
    """Local, transient prompts for the author's own current complaint only."""
    from chat import payload
    data = payload({"conversation", "turn"})
    if not data or type(data["turn"]) is not int:
        raise ValueError()
    revision, state = g.repo.restore(cid(data["conversation"]))
    if revision != data["turn"] or state.person != "self" or state.last_reply.get("level") in (
            "urgent", "emergency") or any(v["person"] != "self" for v in state.archived.values()):
        raise ValueError()
    record = g.repo.health()
    # Avoid asserting that free-text entries are current or resolving contradictions.
    matches = []
    if record:
        import re
        text = " ".join(state.turns).casefold()
        for group in GROUPS:
            for item in getattr(record, group) or []:
                name = item["name"]
                if len(name) >= 3 and re.search(r"(?<!\w)" + re.escape(name.casefold()) + r"(?!\w)", text):
                    matches.append(dict(group=group, name=name, status=item["status"],
                                        date=item["updated"][:10]))
    return {"matches": matches}
