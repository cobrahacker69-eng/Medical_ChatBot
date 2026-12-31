"""Process-local configuration, request protection and usage ceilings."""
from collections import deque
import os
import secrets
from threading import Lock
from time import monotonic

from flask import abort, jsonify, request, session, g, has_request_context
from medical_reports.config import LIMITS


def signup_trace(event):
    if has_request_context() and hasattr(g, "registration"):
        print(f"[auth {g.registration}] operation={g.operation} elapsed_ms={round(1000*(monotonic()-g.started))} stage={event}", flush=True)


class Window:
    def __init__(self, capacity, seconds=60):
        self.capacity, self.seconds = capacity, seconds
        self.calls = deque()
        self.lock = Lock()

    def take(self):
        with self.lock:
            now = monotonic()
            while self.calls and self.calls[0] <= now - self.seconds:
                self.calls.popleft()
            if len(self.calls) >= self.capacity:
                return False
            self.calls.append(now)
            return True


def config():
    env = os.environ
    return dict(
        SECRET_KEY=env.get("MEDINSIGHT_SECRET") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_SECURE=env.get("MEDINSIGHT_SECURE_COOKIE") == "1",
        SESSION_COOKIE_NAME="medinsight_demo",
        TRUSTED_HOSTS=["localhost", "127.0.0.1", "[::1]"],
        MEDLINE=env.get("MEDINSIGHT_MEDLINE") == "1",
        AI=env.get("MEDINSIGHT_AI", "off"),
        GROQ_KEY=env.get("GROQ_API_KEY", ""),
        GROQ_MODEL=env.get("MEDINSIGHT_GROQ_MODEL", "openai/gpt-oss-20b"),
        GROQ_TIMEOUT=min(20,max(2,int(env.get("MEDINSIGHT_GROQ_TIMEOUT") or 12))),
        GROQ_OUTPUT=min(900,max(128,int(env.get("MEDINSIGHT_GROQ_OUTPUT") or 700))),
        FREE_CONFIRMED=env.get("MEDINSIGHT_GROQ_FREE") == "1",
        DRUGS=env.get("MEDINSIGHT_DRUGS") == "1",
        OSM=env.get("MEDINSIGHT_OSM", "1") == "1",
        MODEL=env.get("MEDINSIGHT_MODEL", "gpt-5.4-mini"),
        AI_KEY=env.get("OPENAI_API_KEY", ""),
        AI_CALLS=min(100, max(0, int(env.get("MEDINSIGHT_AI_CALLS") or 20))),
        AI_TOKENS=min(500000, max(0, int(env.get("MEDINSIGHT_AI_TOKENS") or 100000))),
        PLACES=env.get("MEDINSIGHT_PLACES") == "1",
        PLACES_KEY=env.get("GOOGLE_PLACES_API_KEY", ""),
    )


def csrf_token():
    return session.setdefault("csrf", secrets.token_urlsafe(32))


def protect(app):
    app.config.update(config())
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.extensions["requests"] = Window(40)

    @app.before_request
    def local_request():
        if request.blueprint == "accounts" and os.getenv("MEDINSIGHT_TRACE_AUTH",os.getenv("MEDINSIGHT_TRACE_SIGNUP")) == "1":
            g.started = monotonic()
            g.operation = (request.view_args or {}).get("view", request.endpoint)
            g.registration = secrets.token_hex(4)
            signup_trace("form POST received" if request.method == "POST" else "page requested")
        if request.endpoint == "static":
            return
        # No reverse proxy trust or hosted operation in this single-process demo.
        if (os.getenv("VERCEL") or request.remote_addr not in {"127.0.0.1", "::1"}
                or any(h in request.headers for h in ("Forwarded", "X-Forwarded-For", "X-Real-IP"))):
            abort(403)
        if request.method != "POST":
            return
        if request.endpoint == "documents.content":
            request.max_content_length = LIMITS.max_bytes
        if request.content_length and request.content_length > request.max_content_length:
            abort(413)
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            signup_trace("origin rejected")
            abort(403)
        token = request.headers.get("X-CSRF-Token", "")
        if (request.endpoint == "analyze" or request.blueprint in ("accounts", "workspace")) and not token:
            token = request.form.get("csrf_token", "")
        if not token or not token.isascii() or not secrets.compare_digest(token, session.get("csrf", "")):
            signup_trace("CSRF rejected")
            abort(403)
        signup_trace("CSRF passed")
        if not app.extensions["requests"].take():
            abort(429)

    @app.after_request
    def headers(response):
        signup_trace(f"Flask HTTP {response.status_code}")
        response.headers.update({
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            # Browser form POSTs need a same-origin Origin header. Suppress external referrers.
            "Referrer-Policy": "no-referrer" if request.path == "/auth/callback" and request.method == "GET" else "same-origin",
            "Permissions-Policy": "geolocation=(self), microphone=(), camera=()",
            "Cache-Control": ("public, max-age=900" if request.endpoint == "static"
                              and request.path in ("/access.js", "/access.css", "/mark.svg")
                              and response.status_code == 200 else "no-store"),
        })
        # Revalidate only bundled UI assets. Never cache HTML, API results or uploaded content.
        if (request.endpoint == "static" and request.path.endswith((".css", ".js"))
                and response.status_code in (200, 304) and response.get_etag()[0]
                and request.path not in ("/access.js", "/access.css")):
            response.headers["Cache-Control"] = ("private, max-age=300" if request.args.get("v") == "8"
                                                 else "private, no-cache")
        if request.endpoint == "find_care":
            response.headers["Content-Security-Policy"] += "; img-src 'self' https://tile.openstreetmap.org"
        return response


def failure(message, status):
    return jsonify(error=message), status
