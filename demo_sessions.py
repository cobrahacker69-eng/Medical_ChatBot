"""Opaque cookies and bounded process-local sessions for the loopback demo only."""
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from flask import current_app
from flask.sessions import SessionInterface, SessionMixin


class LocalSession(dict, SessionMixin):
    def __init__(self):
        super().__init__()
        self.sid = token_urlsafe(32)
        self.born = self.last = monotonic()
        self.guard = Lock()
        self.new = True
        self.guest = False


class MemorySessions(SessionInterface):
    def discard(self, app, sid):
        removed = self.entries.pop(sid, None)
        if removed is not None:
            from operations import record
            record("cleanup")
            chats = app.extensions.get("chats")
            if chats is not None:
                chats.revoke(removed.get("csrf"))
        documents = app.extensions.get("documents")
        if documents is not None:
            documents.revoke(sid)

    def __init__(self):
        self.lock = Lock()
        self.entries = {}

    def open_session(self, app, request):
        sid = request.cookies.get(self.get_cookie_name(app))
        now = monotonic()
        with self.lock:
            for key, item in list(self.entries.items()):
                if now-item.last > 1200 or now-item.born > 28800:
                    self.discard(app, key)
            item = self.entries.get(sid)
            if item is None:
                return LocalSession()
            if request.path not in ("/emergency", "/livez", "/readyz") and "." not in request.path:
                item.last = now
            return item

    def save_session(self, app, session, response):
        if not session or not session.new:
            return
        with self.lock:
            if len(self.entries) >= 256:
                self.discard(app, min(self.entries, key=lambda k: self.entries[k].last))
            self.entries[session.sid] = session
            session.new = False
        response.set_cookie(self.get_cookie_name(app), session.sid, httponly=True,
                            secure=self.get_cookie_secure(app), samesite="Strict")

    def rotate(self, session):
        with self.lock:
            self.discard(current_app, session.sid)
            session.clear()
            session.guest = False
            session.sid = token_urlsafe(32)
            session.born = session.last = monotonic()
            session.new = True
            session["csrf"] = token_urlsafe(32)

    def revoke(self, uid):
        with self.lock:
            for key, item in list(self.entries.items()):
                if any(item.get(k, {}).get("uid") == uid for k in ("identity", "recovery")):
                    self.discard(current_app, key)
                    item.clear()
