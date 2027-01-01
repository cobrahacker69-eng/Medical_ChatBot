"""Bounded process telemetry. No raw request, user or exception fields."""
from collections import Counter, deque
from threading import Lock, Event
from time import monotonic
import os

from flask import g, request, abort

EVENTS = frozenset("http_error slow_request auth_error database_failure database_timeout provider_failure "
                   "provider_timeout retrieval_failure retrieval_gap worker_failure rate_limit resource_limit cleanup shutdown".split())
_guard = Lock()
_recent = deque(maxlen=128)
_totals = Counter()


def record(event):
    if event not in EVENTS:
        raise ValueError("Unknown operational event")
    with _guard:
        _totals[event] = min(_totals[event] + 1, 2**31-1)
        _recent.append((event, int(monotonic())))


def snapshot():
    """Local operator/debugger only. Never expose over HTTP."""
    with _guard:
        return dict(counts=dict(_totals), events=[dict(event=k, second=t) for k, t in _recent])


def validate(app, env):
    if env.get("WEB_CONCURRENCY", "1") != "1" or env.get("VERCEL"):
        raise RuntimeError("Process-local storage requires one local process.")
    if env.get("FLASK_DEBUG", "").lower() in ("1", "true", "yes"):
        raise RuntimeError("Debug mode is not supported.")
    if env.get("MIGRATION_DATABASE_URL"):
        raise RuntimeError("Migration credentials must be isolated.")
    if env.get("MEDINSIGHT_AUTH_ENABLED") == "1":
        if app.extensions.get("auth") is None or app.extensions.get("account_db") is None:
            raise RuntimeError("Requested account services are unavailable.")
        if env.get("PGSSLMODE") != "verify-full":
            raise RuntimeError("Verified database transport required.")
    if app.config.get("GOOGLE_ENABLED") and app.extensions.get("auth") is None:
        raise RuntimeError("Google sign-in requires configured accounts.")


def install(app):
    draining = app.extensions["draining"] = Event()

    # Flask's default exception line includes the raw path and traceback.
    def redacted_exception(_exc_info):
        app.logger.error("Unhandled application error. Request details withheld.")

    app.log_exception = redacted_exception

    @app.before_request
    def admission():
        g.operation_start = monotonic()
        if (draining.is_set() or request.is_multiprocess) and request.endpoint not in ("livez", "readyz", "emergency", "static"):
            abort(503)

    @app.after_request
    def measure(response):
        status = response.status_code
        if status >= 500:
            record("http_error")
        if status == 429:
            record("rate_limit")
        if status == 413:
            record("resource_limit")
        if request.blueprint == "accounts" and status >= 400:
            record("auth_error")
        if request.blueprint == "documents" and status >= 500:
            record("worker_failure")
        if monotonic() - getattr(g, "operation_start", monotonic()) >= 2:
            record("slow_request")
        return response

    @app.get("/livez")
    def livez():
        return {"live": True}

    @app.get("/readyz")
    def readyz():
        try:
            validate(app, os.environ)
            ok = not draining.is_set() and not request.is_multiprocess and app.extensions.get("places") is not None
        except RuntimeError:
            ok = False
        return {"ready": ok}, 200 if ok else 503


def shutdown(app):
    """Best-effort local drain after the listener stops."""
    app.extensions["draining"].set()
    sessions = app.session_interface
    with sessions.lock:
        for sid in list(sessions.entries):
            sessions.discard(app, sid)
        store = app.extensions["documents"]
        for row in list(store.records.values()):
            store.revoke(row.owner[0])
    chats = app.extensions["chats"]
    with chats.lock:
        chats.entries.clear()
    db = app.extensions.get("account_db")
    if db is not None:
        db.dispose()
    record("shutdown")
