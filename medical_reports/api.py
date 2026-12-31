"""Local account-only transport. Payloads never enter chat, multipart or a database."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import subprocess
import sys
import sysconfig
from threading import Timer
from time import monotonic
from uuid import uuid4

from flask import Blueprint, current_app, request, session
from werkzeug.exceptions import HTTPException

from accounts import checked, rotate
from auth_provider import AuthError
from chat import payload
from local_demo import failure
from .config import LIMITS
from . import extraction
from .lifecycle import State
from .store import IntakeError, Store, now

bp = Blueprint("documents", __name__, url_prefix="/api/documents")
MIME = {"pdf": "application/pdf", "png": "image/png", "jpeg": "image/jpeg"}


def install(app):
    app.extensions["documents"] = Store(app.session_interface)
    app.register_blueprint(bp)


def validate(kind, data):
    # Skip the Windows virtualenv launcher so timeout and peak counters target the parser.
    args = [getattr(sys, "_base_executable", sys.executable), "-I", "-S", "-B",
            str(Path(__file__).with_name("probe.py")), sysconfig.get_path("platlib"), kind,
            str(LIMITS.max_bytes), str(LIMITS.max_pages), str(LIMITS.max_side), str(LIMITS.max_pixels)]
    env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}}
    try:
        with subprocess.Popen(args, stdin=subprocess.PIPE, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as child:
            # On Windows communicate() may block writing a full pipe before its timeout.
            watchdog = Timer(LIMITS.timeout_seconds, child.kill)
            watchdog.start()
            try:
                output, _ = child.communicate(data, timeout=LIMITS.timeout_seconds)
            finally:
                watchdog.cancel()
                if child.poll() is None:
                    child.kill()
    except subprocess.TimeoutExpired:
        raise IntakeError(503, "Validation timed out. Try a smaller file.") from None
    if child.returncode or not output.strip().isdigit():
        raise IntakeError(503, "Validation unavailable. Try again later.")
    pages = int(output)
    if not 1 <= pages <= LIMITS.max_pages:
        raise IntakeError(422, "Validation failed. Check format, corruption, protection and size limits.")
    return pages


def format_for(data):
    if not data or data["acknowledged"] is not True:
        raise IntakeError(400, "Acknowledge temporary use and choose one file.")
    size, name = data["size"], data["name"]
    if type(size) is not int or size < 1:
        raise IntakeError(400, "Choose a nonempty file.")
    if size > LIMITS.max_bytes:
        raise IntakeError(413, "Use a file up to 5 MiB.")
    if (type(name) is not str or len(name) > 120 or not re.fullmatch(r"[\w][\w ()-]*\.[a-zA-Z]+", name)
            or re.match(r"(?i)(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]) *\.", name)):
        raise IntakeError(400, "Use a simple filename with one extension.")
    kind = name.rsplit(".", 1)[1].lower()
    kind = "jpeg" if kind == "jpg" else kind
    if kind not in LIMITS.formats or MIME[kind] != data["mime"]:
        raise IntakeError(415, "Choose a matching PDF, PNG or JPEG file.")
    return kind


@bp.errorhandler(IntakeError)
def rejected(exc):
    return failure(str(exc), exc.status)


@bp.errorhandler(Exception)
def unavailable(exc):
    if isinstance(exc, HTTPException):
        return failure("Upload request incomplete or invalid.", exc.code)
    return failure("Document service unavailable. Refresh and retry.", 503)


@bp.before_request
def authorize():
    if (request.query_string or len(request.headers) > 60
            or sum(len(k)+len(v) for k, v in request.headers) > 16384):
        raise IntakeError(400, "Invalid document request.")
    with session.guard:
        if not session.get("identity"):
            raise IntakeError(401, "Sign in to use temporary documents.")
        try:
            uid = checked()["uid"]
        except AuthError as exc:
            if exc.status == 400:
                rotate()
                raise IntakeError(401, "Session expired. Sign in again.") from None
            raise IntakeError(503, "Account verification unavailable.") from None
        request.document_owner = (session.sid, uid, session.setdefault("document_binding", uuid4()))


@contextmanager
def registry():
    store = current_app.extensions["documents"]
    with store.sessions.lock:
        if not store.live(request.document_owner):
            raise IntakeError(401, "Session expired. Sign in again.")
        yield store


def key():
    return request.headers.get("X-Document", "")


@bp.get("")
def listing():
    with registry() as store:
        store.prune()
        return {"items": [extraction.snapshot(r) for r in store.records.values()
                          if r.owner == request.document_owner and r.body is not None]}


@bp.get("/comparison")
def comparison():
    """One read under the same owner lock as revision changes and removal."""
    with registry() as store:
        store.prune()
        items = []
        ttl = 60
        for record in store.records.values():
            if record.owner != request.document_owner or record.body is None:
                continue
            for item in (record.labs or {}).values():
                if item.state != "user_confirmed" or item.acknowledged_revision is None:
                    continue
                data = item.public()
                fields = data["current"]
                if (data["state"] != "user_confirmed" or not fields["unit"]
                        or not re.fullmatch(r"[+−-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", fields["value"])
                        or len(fields["value"]) > 14):
                    continue
                ttl = min(ttl, record.deadline-monotonic())
                items.append(dict(report=str(record.meta.document_id), page=item.page,
                                  method=item.method, corrected=data["corrected"],
                                  **{k: fields[k] for k in ("name","unit","value","interval","lower","upper","flag")}))
        return {"items": items, "seconds": max(0, int(ttl))}, 200, {"Cache-Control":"no-store"}


@bp.get("/metadata")
def metadata():
    with registry() as store:
        return extraction.snapshot(store.owned(request.document_owner, key()))


@bp.post("/extract")
def extract():
    return extraction.start(current_app.extensions["documents"], request.document_owner, key())


@bp.route("/labs", methods=["GET","POST"])
def laboratory():
    from .lab_review import apply, snapshot
    data=None
    if request.method=="POST":
        if request.headers.get("X-Result") is not None:
            raise IntakeError(400,"Select one result in the request body.")
        if not request.content_length or request.content_length>4096:
            raise IntakeError(400,"Invalid review size.")
        data=payload({"action","revision","id","fields"})
        if not data:
            raise IntakeError(400,"Invalid review request.")
    with registry() as store:
        row=store.owned(request.document_owner,key())
        if not row.acknowledged or row.meta.state is not State.REVIEW:
            raise IntakeError(409,"Extract the document first.")
        if data:
            apply(row,data)
        return snapshot(row,request.headers.get("X-Result"))


@bp.post("/cancel")
def cancel():
    with registry() as store:
        row = store.owned(request.document_owner, key())
        if not row.acknowledged or not row.job or row.outcome != "extracting":
            raise IntakeError(409, "No active extraction.")
        row.job.set()
        return {"cancelling": True}, 202


@bp.get("/preview")
def preview():
    from threading import Event
    from flask import Response
    point=request.headers.get("X-Point","")
    if point and not re.fullmatch(r"[0-9]{1,4}-[0-9]{1,4}",point):
        raise IntakeError(400,"Invalid position.")
    mode=request.headers.get("X-View")
    index=request.headers.get("X-Page","")
    if mode not in ("source","processed") or not re.fullmatch("[1-9][0-9]?",index):
        raise IntakeError(400,"Select a page and view.")
    owner=request.document_owner
    document=key()
    with registry() as store:
        row=store.owned(owner,document)
        if (not row.acknowledged or row.meta.state is not State.REVIEW
                or not row.body or int(index)>len(row.results)):
            raise IntakeError(409,"Page unavailable.")
        pos=int(index)-1
        info=row.results[pos].capture
        if mode=="processed" and not info:
            raise IntakeError(409,"No processed image for this page.")
        angle=info["rotation"] if info else 0
        data=row.body
        if not store.slot.acquire(False):
            raise IntakeError(409,"Document worker busy. Retry shortly.")
    try:
        pixels=extraction.run(data,f"preview-{row.kind}-{mode}-{angle}"+("-"+point if point else ""),pos,Event())
        with registry() as store:
            if store.owned(owner,document) is not row:
                raise IntakeError(404,"Page unavailable.")
            return Response(pixels,mimetype="image/png",headers={"Cache-Control":"no-store",
                "X-Content-Type-Options":"nosniff"})
    finally:
        store.slot.release()


@bp.get("/page")
def page():
    with registry() as store:
        row = store.owned(request.document_owner, key())
        if not row.acknowledged or row.meta.state is not State.REVIEW:
            raise IntakeError(409, "Extracted pages unavailable.")
        index = request.headers.get("X-Page", "")
        if not re.fullmatch("[1-9][0-9]?", index) or int(index) > len(row.results):
            raise IntakeError(400, "Invalid page number.")
        result = row.results[int(index)-1]
        from .reliability import review
        reading = result.alternate or result.content
        return {"review": review(reading.text if reading else "", result.detail), **result.public(), "text": result.content.text if result.content else "",
                "alternate_ocr": result.alternate.text if result.alternate else None}


@bp.post("")
def reserve():
    data = payload({"name", "mime", "size", "acknowledged"})
    kind = format_for(data)
    with registry() as store:
        return {"id": store.reserve(request.document_owner, data["size"], kind,
                                    acknowledged=data["acknowledged"])}, 201


@bp.post("/delete")
def delete():
    with registry() as store:
        row = store.owned(request.document_owner, key())
        if row.body is None:
            row.meta = row.meta.transition(State.CANCELLED, now())
        store.drop(key(), State.DELETED)
        return {"deleted": True}


def receive(size):
    if request.content_length != size or request.headers.get("Transfer-Encoding"):
        raise IntakeError(400, "Incomplete upload. Select the file again.")
    socket = request.environ.get("werkzeug.socket")
    timeout = socket.gettimeout() if socket else None
    end = monotonic()+30
    data = bytearray()
    try:
        # The local HTTP server exposes a buffered socket. One raw read per iteration
        # keeps a slow sender from resetting the deadline inside a buffered read.
        reader = request.environ["wsgi.input"]
        read = reader.read1 if socket and hasattr(reader, "read1") else request.stream.read
        while len(data) < size:
            remaining = end-monotonic()
            if remaining <= 0:
                raise IntakeError(408, "Upload timed out.")
            if socket:
                socket.settimeout(remaining)
            block = read(min(65536, size-len(data)))
            if not block:
                raise IntakeError(400, "Upload interrupted.")
            data.extend(block)
        if monotonic() > end:
            raise IntakeError(408, "Upload timed out.")
        if len(data) != size:
            raise IntakeError(400, "Unexpected upload length.")
        return bytes(data)
    except TimeoutError:
        raise IntakeError(408, "Upload timed out.") from None
    finally:
        if socket:
            socket.settimeout(timeout)


@bp.post("/content")
def content():
    owner, doc = request.document_owner, key()
    with registry() as store:
        row = store.owned(owner, doc)
        if row.claimed:
            raise IntakeError(409, "Upload already submitted.")
        if not store.slot.acquire(False):
            store.drop(doc, State.CANCELLED)
            raise IntakeError(409, "Validation busy. Try again shortly.")
        row.claimed = True
    accepted = False
    try:
        if request.content_type != MIME[row.kind] or request.headers.get("Content-Encoding"):
            raise IntakeError(415, "File type does not match selection.")
        data = receive(row.meta.size)
        with registry():
            store.owned(owner, doc)
            row.meta = row.meta.transition(State.VALIDATING, now())
        pages = validate(row.kind, data)
        with registry():
            store.owned(owner, doc)
            response = store.publish(row, data, pages)
            accepted = True
            return response, 201
    finally:
        store.slot.release()
        if not accepted:
            with store.sessions.lock:
                if store.records.get(doc) is row:
                    store.drop(doc, State.FAILED)


def pending_reviews():
    """Counts only, using the existing session binding. Never open a new document session."""
    binding = session.get("document_binding")
    if not binding or not session.get("identity"):
        return 0
    owner = (session.sid, session["identity"]["uid"], binding)
    store = current_app.extensions["documents"]
    with store.sessions.lock:
        store.prune()
        return sum(item.state not in ("user_confirmed", "rejected")
                   for r in store.records.values() if r.owner == owner and r.body is not None
                   for item in (r.labs or {}).values())
