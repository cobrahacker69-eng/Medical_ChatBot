"""Local account flow. The browser never supplies a database identity."""
import os
import re
import time
import logging
import secrets
import hashlib
import base64
from urllib.parse import urlencode
from functools import wraps
from flask import Blueprint, current_app, redirect, render_template, request, session
from werkzeug.exceptions import HTTPException

from auth_provider import Supabase, AuthError
from database.connection import engine
from database.accounts import profile, POLICY, OPTIONS
from demo_sessions import MemorySessions
from local_demo import Window, csrf_token, signup_trace

bp = Blueprint("accounts", __name__)
PAGES = {"sign-in": "Sign in", "register": "Create account", "verify": "Verify your email",
         "forgot": "Forgot password?", "reset": "Reset password", "account": "My account",
         "recovered": "Password updated", "notice": "Terms & privacy", "resend": "Resend code"}
MESSAGES = {400: "Check your details and try again. For a new account, verify your email first.",
            422: "Choose a stronger password that you haven’t used for this account before.",
            429: "Too many attempts. Please wait before trying again.",
            503: "Account service unavailable. You can still use guest chat and emergency help."}


class RedactCallback(logging.Filter):
    def filter(self, record):
        if "/auth/callback" in record.getMessage():
            record.msg, record.args = "OAuth callback received", ()
        return True


def install(app):
    logging.getLogger("werkzeug").addFilter(RedactCallback())
    app.config.update(GOOGLE_ENABLED=os.getenv("MEDINSIGHT_GOOGLE_ENABLED") == "1",
                      BASE_URL=os.getenv("MEDINSIGHT_BASE_URL", "http://127.0.0.1:5000").rstrip("/"))
    app.session_interface = MemorySessions()
    app.register_blueprint(bp)
    app.extensions.update(auth=None, account_db=None, auth_limit=Window(12, 300))
    if os.getenv("MEDINSIGHT_AUTH_ENABLED") == "1":
        try:
            app.extensions["account_db"] = engine()
            app.extensions["auth"] = Supabase(os.getenv("SUPABASE_URL", "").rstrip("/"),
                                               os.getenv("SUPABASE_PUBLISHABLE_KEY", ""))
        except Exception:
            app.logger.warning("Account setup incomplete. Guest mode remains available.")


def rotate():
    current_app.session_interface.rotate(session._get_current_object())


def workspace(view):
    @wraps(view)
    def guarded():
        if "identity" in session:
            with session.guard:
                try:
                    checked()
                except AuthError as exc:
                    if exc.status == 400:
                        rotate()
                        return redirect("/sign-in")
                    return page("sign-in", MESSAGES[exc.status], exc.status)
        return view()
    return guarded


@bp.post("/guest")
def guest():
    with session.guard:
        if "identity" not in session and not session.guest:
            rotate()
            session.guest = True
    return redirect("/")


def checked():
    auth = current_app.extensions["auth"]
    previous = session["identity"]
    tokens = previous
    if previous["exp"] < time.time() + 90:
        tokens = auth.call("token?grant_type=refresh_token", {"refresh_token": previous["refresh_token"]})
    identity = auth.verified(tokens)
    if identity["uid"] != previous["uid"]:
        raise AuthError(400)
    identity["provider"] = previous.get("provider", "Email")
    session["identity"] = identity
    return identity


def allow_ai():
    if "identity" not in session:
        return True
    try:
        with session.guard:
            user = checked()
            return profile(current_app.extensions["account_db"], user["uid"])["choices"].get("external_ai", False)
    except Exception:
        return False


def display(value):
    text = " ".join(value.split()) if isinstance(value, str) else ""
    if not 1 <= len(text) <= 64 or not all(c.isalpha() or c in " .-'’" for c in text) or not any(c.isalpha() for c in text):
        raise ValueError("Use 1–64 characters for your name, with letters, spaces, periods, apostrophes or hyphens.")
    return text


def email():
    value = request.form.get("email", "").strip()
    if len(value) > 254 or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", value):
        raise ValueError("Enter a valid email address.")
    return value


def password(new=False):
    value = request.form.get("password", "")
    if not value or len(value) > 128 or (new and (len(value) < 12 or not value.strip())):
        raise ValueError("Use a password of 12–128 characters.")
    if new and value != request.form.get("confirm"):
        raise ValueError("The passwords must match.")
    return value


def page(view, error="", status=200, **extra):
    return render_template("access.html", page=PAGES[view], view=view, error=error,
                           google=google_ready(),
                           enabled=bool(current_app.extensions["auth"]), **extra), status


def end(auth, user, scope):
    try:
        auth.call("logout?scope=" + scope, token=user["access_token"])
        return True
    except Exception:
        return False


@bp.route("/<any('sign-in','register','verify','forgot','reset','account','logout','recovered','notice','resend'):view>",
          methods=["GET", "POST"])
def access(view):
    if view == "logout" and request.method != "POST":
        return redirect("/")
    with session.guard:
        try:
            return dispatch(view)
        except HTTPException:
            raise
        except AuthError as exc:
            if view == "account" and exc.status == 400:
                rotate()
                return redirect("/sign-in")
            msg = MESSAGES[exc.status]
            if view in ("reset", "verify") and exc.status == 400:
                msg = "Code invalid or expired. Request a new code and try again."
            return page(view, msg, exc.status)
        except Exception:
            return page(view, MESSAGES[503], 503)


def dispatch(view):
    auth = current_app.extensions["auth"]
    db = current_app.extensions["account_db"]
    post = request.method == "POST"
    form = request.form
    if view == "logout":
        user = session.get("identity")
        rotate()
        if user and not end(auth, user, "local"):
            return page("sign-in", "Signed out here. Provider revocation could not be confirmed.", 503)
        return redirect("/sign-in")
    if view == "account" and "identity" not in session:
        return redirect("/sign-in")
    if "identity" in session and view not in ("account", "notice", "forgot", "reset"):
        signup_trace("already signed in")
        return redirect("/account")
    if not post and view != "account":
        return page(view)
    if not auth:
        signup_trace("provider disabled")
        raise AuthError()
    if post:
        if not current_app.extensions["auth_limit"].take():
            raise AuthError(429)
        if any(len(form.getlist(k)) != 1 for k in form) or set(form) & {"id","user_id","owner","uid"}:
            return page(view, "Invalid form submission.", 400)
    if view == "account":
        user = checked()
        updates = {}
        if post:
            if form.get("action") == "profile":
                try:
                    updates["name"] = display(form.get("name"))
                except ValueError as exc:
                    return page(view, str(exc), 400, account=profile(db, user["uid"]))
            elif form.get("action") == "consent" and form.get("notice") == "yes":
                updates.update(choices={k: form.get(k) == "yes" for k in OPTIONS}, notice=True)
            else:
                return page(view, "Review the privacy notice first.", 400, account=profile(db, user["uid"]))
        account = profile(db, user["uid"], **updates)
        session["label"] = account["name"]
        return page(view, account=account, saved=post)
    if view in ("notice", "recovered"):
        return redirect("/sign-in")
    try:
        address = email()
        if view in ("sign-in", "register", "reset"):
            secret = password(view != "sign-in")
        if view == "register":
            name = display(form.get("name"))
            if form.get("notice") != "yes":
                raise ValueError("Review and acknowledge the terms and privacy notice.")
    except ValueError as exc:
        signup_trace("form validation rejected")
        return page(view, str(exc), 400)
    if view in ("register", "forgot", "resend"):
        path, payload = {"register": "signup", "forgot": "recover", "resend": "resend"}[view], {"email": address}
        if view == "register":
            payload.update(password=secret, data={"display_name": name, "notice": POLICY})
        elif view == "resend":
            payload.update(type="signup")
        try:
            signup_trace("validation passed; calling Auth")
            result = auth.call(path, payload)
            if result.get("access_token"):
                end(auth, result, "local")
                raise AuthError()
        except AuthError as exc:
            if exc.status != 400 or (view == "register" and not exc.duplicate):
                raise
        return redirect("/reset" if view == "forgot" else "/verify")
    if view in ("verify", "reset"):
        code = form.get("code", "").strip()
        if not re.fullmatch("[0-9]{6,10}", code):
            raise AuthError(400)
        tokens = auth.call("verify", dict(email=address, token=code,
                                         type="signup" if view == "verify" else "recovery"))
    else:
        tokens = auth.call("token?grant_type=password", dict(email=address, password=secret))
    user = auth.verified(tokens)
    if view == "reset":
        try:
            auth.call("user", {"password": secret}, token=user["access_token"], method="PUT")
        finally:
            current_app.session_interface.revoke(user["uid"])
            rotate()
            revoked = end(auth, user, "global")
        if not revoked:
            return page("sign-in", "Password changed. Remote session revocation could not be confirmed.", 503)
        return redirect("/recovered")
    return establish(user, view)


def establish(user, view):
    user["provider"] = "Google" if view == "google" else "Email"
    auth, db = current_app.extensions["auth"], current_app.extensions["account_db"]
    try:
        try:
            initial = display(user["metadata"].get("display_name") or user["metadata"].get("full_name"))
        except ValueError:
            initial = "Member"
        account = profile(db, user["uid"], initial=initial,
                          notice=view == "verify" and user["metadata"].get("notice") == POLICY)
    except Exception:
        end(auth, user, "local")
        raise AuthError() from None
    rotate()
    session.update(identity=user, label=account["name"])
    # Fetch follows redirects automatically. Let the callback navigate exactly once.
    return {"authenticated": True} if view == "google" else redirect("/")


def google_ready():
    base = current_app.config["BASE_URL"]
    return bool(current_app.extensions["auth"] and current_app.config["GOOGLE_ENABLED"]
                and re.fullmatch(r"https?://(?:127\.0\.0\.1|localhost):[0-9]{1,5}", base)
                and request.host_url.rstrip("/") == base)


@bp.post("/auth/google")
def google_start():
    if not google_ready() or "identity" in session:
        return {"error": "Google sign-in is unavailable on this site."}, 503
    if not current_app.extensions["auth_limit"].take():
        return {"error": MESSAGES[429]}, 429
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(32)
    with session.guard:
        session["oauth"] = (state, verifier, time.monotonic()+300)
    query = urlencode(dict(provider="google", prompt="select_account",
                           redirect_to=current_app.config["BASE_URL"]+"/auth/callback",
                           code_challenge=challenge, code_challenge_method="s256"))
    host = current_app.extensions["auth"].host
    return {"url": f"https://{host}/auth/v1/authorize?{query}", "state": state}


@bp.get("/auth/callback")
def google_landing():
    # Cross-site GET may lack the Strict cookie. Never replace it here.
    return render_template("callback.html"), 200, {"Referrer-Policy": "no-referrer"}


@bp.get("/auth/return-token")
def return_token():
    # The callback page requests CSRF from the original, same-origin session.
    if not session.get("oauth"):
        return {}, 403
    return {"csrf": csrf_token()}


@bp.post("/auth/callback")
def google_finish():
    with session.guard:
        pending = session.pop("oauth", None)
        state = request.form.get("state", "")
        code = request.form.get("code", "")
        if (not google_ready() or not pending or "identity" in session
                or time.monotonic() >= pending[2] or not state.isascii()
                or not secrets.compare_digest(pending[0], state)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{20,256}", code)):
            return page("sign-in", "Google sign-in cancelled or expired. Start again.", 400)
        auth = current_app.extensions["auth"]
        try:
            tokens = auth.call("token?grant_type=pkce", {"auth_code": code, "code_verifier": pending[1]})
            return establish(auth.verified(tokens), "google")
        except AuthError as exc:
            return page("sign-in", "Google sign-in could not finish. Try again or use email.", exc.status)
