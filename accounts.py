"""Local account flow. The browser never supplies a database identity."""
import math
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
PAGES = {"change-password": "Change password", "sign-in": "Sign in", "register": "Create account", "verify": "Verify your email",
         "forgot": "Forgot password?", "reset": "Reset password", "account": "My account",
         "recovered": "Password updated", "notice": "Terms & privacy", "resend": "Resend code"}
MESSAGES = {504: "Provider timed out. Check your inbox before trying again.", 502: "Email service unavailable. Wait before requesting another code.", 400: "Check your details and try again. For a new account, verify your email first.",
            422: "Choose a stronger password that you haven’t used for this account before.",
            429: "Too many attempts. Please wait before trying again.",
            503: "Account service unavailable. You can still use guest chat and emergency help."}


class RedactRequestSecrets(logging.Filter):
    def filter(self, record):
        message = record.getMessage()
        if record.args or "/auth/callback" in message or "?" in message:
            # Never echo query strings, including misdirected verification links.
            record.msg, record.args = "Request URL withheld", ()
        return True


def install(app):
    logging.getLogger("werkzeug").addFilter(RedactRequestSecrets())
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


def member_only(view):
    """Require an existing identity and revalidate it before serving private pages."""
    @wraps(view)
    def guarded():
        with session.guard:
            if "identity" not in session:
                return redirect("/sign-in")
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
        return session.guest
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
    local, domain = value.split("@")
    if (len(local)>64 or local.startswith(".") or local.endswith(".") or ".." in local
            or not all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                       for label in domain.split("."))):
        raise ValueError("Check the address and domain spelling.")
    return local + "@" + domain.lower()


def pending(view):
    item = session.get("pending")
    if item and item["expires"] <= time.monotonic():
        session.pop("pending", None)
        return None
    return item if item and item["view"] == view else None


def password(new=False):
    value = request.form.get("password", "")
    if not value or len(value) > 128 or (new and (len(value) < 12 or not value.strip())):
        raise ValueError("Use a password of 12–128 characters.")
    if new and value != request.form.get("confirm"):
        raise ValueError("The passwords must match.")
    return value


def page(view, error="", status=200, **extra):
    item = pending(view)
    masked = ""
    remaining = 0
    if item:
        local, domain = item["email"].split("@")
        masked = local[0] + "***@" + domain
        remaining = max(0, math.ceil(item["retry"] - time.monotonic()))
    return render_template("access.html", masked=masked, remaining=remaining, page=PAGES[view], view=view, error=error,
                           google=google_ready(),
                           canonical_login=canonical_login(),
                           enabled=bool(current_app.extensions["auth"]), **extra), status


def end(auth, user, scope):
    try:
        auth.call("logout?scope=" + scope, token=user["access_token"])
        return True
    except Exception:
        return False


@bp.route("/<any('change-password','sign-in','register','verify','forgot','reset','account','logout','recovered','notice','resend'):view>",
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
            if exc.reason == "over_email_send_rate_limit":
                msg = "Email sending limit reached. Wait before trying again. The one-minute countdown cannot reset the provider limit."
            elif exc.reason == "email_address_not_authorized":
                msg = "The email provider restricts recipients. Ask the project operator to check SMTP settings."
            elif exc.reason == "email_provider_disabled":
                msg = "Email authentication is disabled at the provider. Contact the project operator."
            elif exc.status == 400 and (request.form.get("action") == "resend" or view == "forgot"):
                msg = "The provider rejected the email request. Check the address and try again later."
            elif view in ("reset", "verify") and exc.status == 400:
                msg = "Code invalid or expired. Request a new code and try again."
            return page(view, msg, exc.status)
        except Exception:
            return page(view, MESSAGES[503], 503)


def dispatch(view):
    auth = current_app.extensions["auth"]
    db = current_app.extensions["account_db"]
    post = request.method == "POST"
    form = request.form
    if view == "resend":
        return redirect("/verify")
    if post and view in ("verify", "reset") and form.get("action") == "cancel":
        session.pop("pending", None)
        return redirect("/register" if view == "verify" else "/forgot")
    if view == "logout":
        user = session.get("identity")
        rotate()
        if user and not end(auth, user, "local"):
            return page("sign-in", "Signed out here. Provider revocation could not be confirmed.", 503)
        return redirect("/sign-in")
    if view in ("account", "change-password") and "identity" not in session:
        return redirect("/sign-in")
    if "identity" in session and view not in ("account", "notice", "forgot", "reset", "change-password"):
        signup_trace("already signed in")
        return redirect("/account")
    if not post and view not in ("account", "change-password"):
        return page(view)
    if not auth:
        signup_trace("provider disabled")
        raise AuthError()
    if post:
        if not current_app.extensions["auth_limit"].take():
            raise AuthError(429)
        if any(len(form.getlist(k)) != 1 for k in form) or set(form) & {"id","user_id","owner","uid"}:
            return page(view, "Invalid form submission.", 400)
    if view == "change-password":
        try:
            user = checked()
        except AuthError as exc:
            if exc.status != 400:
                raise
            rotate()
            return redirect("/sign-in")
        if user["provider"] != "Email":
            return redirect("/settings#account")
        return change_password(auth, user)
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
        if "name" in updates:
            session["profile_saved"] = True
            return redirect("/settings#account", code=303)
        return page(view, account=account, saved=post)
    if view in ("notice", "recovered"):
        return redirect("/sign-in")
    try:
        action = form.get("action", "")
        if view in ("verify", "reset"):
            item = pending(view)
            if action == "resume" and not item:
                address = email()
                now = time.monotonic()
                session["pending"] = dict(email=address, view=view, requested=now, retry=now+60, expires=now+600)
                return redirect("/"+view)
            if not item or "email" in form:
                return page(view, "Restart with your email to continue.", 400)
            address = item["email"]
            if action == "resend":
                now = time.monotonic()
                if now < item["retry"]:
                    return page(view, "Wait for the countdown before requesting another code.", 429)
                item["retry"] = now + 60
                if view == "verify":
                    auth.call("resend", dict(email=address, type="signup"))
                else:
                    auth.call("recover", dict(email=address))
                item.update(requested=now, expires=now+600)
                return page(view, requested=True)
        else:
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
    if view in ("register", "forgot"):
        target = "verify" if view == "register" else "reset"
        previous = pending(target)
        now = time.monotonic()
        if previous and previous["email"] == address and now < previous["retry"]:
            return redirect("/"+target)
        session.pop("pending", None)
        path, payload = {"register": "signup", "forgot": "recover", "resend": "resend"}[view], {"email": address}
        if view == "register":
            payload.update(password=secret, data={"display_name": name, "notice": POLICY})
        try:
            signup_trace("validation passed; calling Auth")
            result = auth.call(path, payload)
            if result.get("access_token"):
                end(auth, result, "local")
                raise AuthError()
        except AuthError as exc:
            if view != "register" or exc.status != 400 or not exc.duplicate:
                raise
        now = time.monotonic()
        session["pending"] = dict(email=address, view=target, requested=now, retry=now+60, expires=now+600)
        return redirect("/"+target)
    if view in ("verify", "reset"):
        code = form.get("code", "").strip()
        if not re.fullmatch("[0-9]{6}", code):
            raise AuthError(400)
        tokens = auth.call("verify", dict(email=address, token=code,
                                         type="email" if view == "verify" else "recovery"))
    else:
        tokens = auth.call("token?grant_type=password", dict(email=address, password=secret))
    user = auth.verified(tokens)
    if view == "reset":
        return replace_password(auth, user, secret)
    return establish(user, view)


def replace_password(auth, user, secret):
    failure = None
    try:
        auth.call("user", {"password": secret}, token=user["access_token"], method="PUT")
    except AuthError as exc:
        message = MESSAGES[422] if exc.status == 422 else "Password update could not be confirmed."
        failure = (message, exc.status)
    finally:
        current_app.session_interface.revoke(user["uid"])
        rotate()
        revoked = end(auth, user, "global")
    if failure:
        return page("sign-in", failure[0] + " Sign in again or request a fresh reset.", failure[1])
    if not revoked:
        return page("sign-in", "Password changed. Remote session revocation could not be confirmed.", 503)
    return redirect("/recovered")


def change_password(auth, user):
    """Only the verified session address can receive this recovery challenge."""
    view = "change-password"
    now = time.monotonic()
    item = pending(view)
    form = request.form
    action = form.get("action")
    if item and (item["uid"] != user["uid"] or item["email"] != user["email"]):
        session.pop("pending", None)
        item = None
    if request.method == "GET":
        return page(view, verified=bool(item and item.get("verified")))
    if action == "cancel":
        session.pop("pending", None)
        return redirect("/settings#account", code=303)
    if "email" in form:
        return page(view, "Use your signed-in account.", 400)
    if action in ("send", "resend"):
        if now < session.get("change_retry", 0):
            return page(view, "Wait one minute before requesting another code.", 429)
        session["change_retry"] = now + 60
        session["pending"] = dict(view=view, uid=user["uid"], email=user["email"],
                                  retry=now+60, expires=now+600)
        auth.call("recover", {"email": user["email"]})
        return redirect("/change-password", code=303)
    if not item:
        return page(view, "Verification expired. Request another code.", 400)
    if action == "verify" and not item.get("verified"):
        code = form.get("code", "").strip()
        invalid = "Code invalid, expired or already used. Check the latest email."
        if not re.fullmatch("[0-9]{6}", code):
            return page(view, invalid, 400)
        try:
            tokens = auth.call("verify", dict(type="recovery", token=code, email=user["email"]))
        except AuthError as exc:
            if exc.status != 400:
                raise
            return page(view, invalid, 400)
        try:
            verified = auth.verified(tokens)
            if verified["uid"] != user["uid"] or verified["email"] != user["email"]:
                session.pop("pending", None)
                return page(view, "Account verification failed.", 403)
        finally:
            # Only the original signed-in session may use the short-lived proof.
            if not end(auth, tokens, "local"):
                session.pop("pending", None)
                raise AuthError()
        item.update(verified=True, expires=time.monotonic()+300)
        session["csrf"] = secrets.token_urlsafe(32)
        return redirect("/change-password", code=303)
    if action != "update" or not item.get("verified"):
        return page(view, "Verify your identity before changing your password.", 403)
    try:
        secret = password(new=True)
    except ValueError as exc:
        return page(view, str(exc), 400, verified=True)
    session.pop("pending", None)
    return replace_password(auth, user, secret)


def establish(user, view):
    user["provider"] = "Google" if view == "google" else "Email"
    auth, db = current_app.extensions["auth"], current_app.extensions["account_db"]
    try:
        try:
            initial = display(user["metadata"].get("display_name") or user["metadata"].get("full_name"))
        except ValueError:
            initial = "Member"
        signup_trace("profile provisioning")
        account = profile(db, user["uid"], initial=initial,
                          notice=view == "verify" and user["metadata"].get("notice") == POLICY)
    except Exception:
        end(auth, user, "local")
        raise AuthError() from None
    rotate()
    signup_trace("session establishment")
    session.update(identity=user, label=account["name"])
    current_app.logger.info("Provider identity verified and account profile ready")
    # Fetch follows redirects automatically. Let the callback navigate exactly once.
    if view == "google":
        return {"authenticated": True}
    return redirect("/dashboard" if request.form.get("landing") == "dashboard" else "/")


def canonical_login():
    base = current_app.config["BASE_URL"]
    if (current_app.config["GOOGLE_ENABLED"] and current_app.extensions["auth"]
            and re.fullmatch(r"http://(?:127\.0\.0\.1|localhost):[0-9]{1,5}", base)
            and request.host_url.rstrip("/") != base):
        return base + "/sign-in"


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
