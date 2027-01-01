import os
import operations
import unicodedata

from flask import Flask, redirect, render_template, request, session
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge, UnsupportedMediaType

from chatbot_logic import analyze_symptoms
from chat import Chats, api, payload
from care import valid, coordinates
from providers import Unavailable
from free_services import RegionalCare, Medicines
from groq_ai import free_ai
from evidence import LocalReferences, Medline
from local_demo import protect, failure
import workspace
from medical_reports import api as documents
from medical_reports.education import TOPICS
from accounts import install, page as access_page, member_only
from prompts import DISCLAIMER, GENERAL_WARNING
from symptom_processing import MAX_SYMPTOM_LENGTH, RULES_VERSION

app = Flask(
    __name__,
    static_folder="public",
    static_url_path=""
)
app.config.update(
    MAX_CONTENT_LENGTH=64 * 1024,
    MAX_FORM_MEMORY_SIZE=64 * 1024,
    MAX_FORM_PARTS=10,
)

operations.install(app)
protect(app)
install(app)
documents.install(app)
app.extensions["references"] = LocalReferences(Medline() if app.config["MEDLINE"] else None)
app.extensions["ai"] = free_ai(app.config)
app.extensions["drugs"] = Medicines() if app.config["DRUGS"] else None
app.extensions["places"] = RegionalCare.load() if app.config["OSM"] else None
app.extensions["chats"] = Chats()
app.register_blueprint(api)
app.register_blueprint(workspace.bp)
app.jinja_env.globals["synthetic"] = workspace.enabled

MENU = [
    ("/dashboard", "Dashboard", "panel"),
    ("/", "Health chat", "bubble"), ("/assessment", "Symptom checker", "pulse"),
    ("/care", "Find medical care", "pin"), ("/emergency", "Emergency centre", "alert"),
    ("/reports", "Reports", "paper"), ("/settings", "Settings", "settings")
]


GUEST_MENU = [entry for entry in MENU if entry[0] not in ("/dashboard", "/reports", "/settings")]
GUEST_MENU.append(("/preferences", "Display preferences", "settings"))
PUBLIC_MENU = [entry for entry in GUEST_MENU if entry[0] in ("/assessment", "/care", "/emergency")]


@app.context_processor
def shell_context():
    active = {"/analyze": "/assessment"}.get(request.path, request.path)
    menu = MENU if session.get("identity") else GUEST_MENU if session.guest else PUBLIC_MENU
    secondary = {"/library":"Conversation history", "/timeline":"Timeline", "/health":"Health profile"}
    page = next((label for path, label, _ in menu if path == active), secondary.get(active, "MedInsight"))
    return dict(menu=menu, active=active, page=page, ai=bool(app.extensions.get("ai")),
                medline=app.config["MEDLINE"], places=bool(app.extensions.get("places")))


@app.get("/care")
def find_care():
    return render_template("care.html", region=app.extensions.get("places"))


QUICK_CASES = [
    {"label": "Respiratory", "text": "I have fever and cough for 2 days, and I feel weak."},
    {"label": "Emergency", "text": "I have chest pain and shortness of breath right now."},
    {"label": "Digestive", "text": "I have vomiting and diarrhea since morning and cannot eat properly."},
]

RECENT_ACTIVITY = [
    {"time": "Example 1", "title": "Respiratory sample", "meta": "Synthetic demonstration • Not patient history"},
    {"time": "Example 2", "title": "Emergency sample", "meta": "Synthetic demonstration • Not a live alert"},
    {"time": "Example 3", "title": "Headache sample", "meta": "Synthetic demonstration • Not patient history"},
]


def dashboard_context(error=None, symptoms=""):
    """Every dashboard render, including errors, gets the same required data."""
    return dict(quick_cases=QUICK_CASES, recent_activity=RECENT_ACTIVITY,
                disclaimer=DISCLAIMER, safety_warning=GENERAL_WARNING,
                max_symptom_length=MAX_SYMPTOM_LENGTH, error=error, symptoms=symptoms)


def render_dashboard(error=None, status=200, symptoms=""):
    return render_template("index.html", **dashboard_context(error, symptoms)), status


@app.route("/")
def home():
    if session.get("identity"):
        return member_chat()
    return chat_page() if session.guest else access_page("sign-in")


@app.get("/dashboard")
@member_only
def dashboard():
    return render_template("dashboard.html", pending_reviews=documents.pending_reviews(), chats=app.extensions["chats"].list_owned(session["csrf"]), **workspace.overview())


@member_only
def member_chat():
    return chat_page()


def chat_page():
    return render_template("chat.html", lab_topics=TOPICS, **workspace.overview(), ai=bool(app.extensions.get("ai")),
                           medline=app.config["MEDLINE"], places=bool(app.extensions.get("places")))


@app.post("/api/care")
def care():
    finder = app.extensions["places"]
    if not finder:
        return failure("Location search is not configured.", 503)
    advanced = payload({"location", "kind", "radius", "query", "order", "offset"})
    data = advanced or payload({"location", "kind"}) or payload({"location", "kind", "radius"})
    regional = isinstance(finder, RegionalCare)
    if not data or data["kind"] not in ("hospital", "medical_clinic"):
        return failure("Choose a facility type and a location.", 400)
    location = data["location"]
    listed = (regional and isinstance(location, dict) and set(location) == {"area"}
              and isinstance(location["area"], str) and 1 <= len(location["area"]) <= 240
              and finder.supports(location))
    if not listed and not valid(location, data["kind"]):
        return failure("Enter a listed area or a valid coordinate pair.", 400)
    if advanced:
        query = data["query"]
        if (not regional or not isinstance(query, str) or len(query) > 120
                or any(ord(c) < 32 for c in query)
                or data["order"] not in ("original", "name", "distance")
                or (data["order"] == "distance" and not coordinates(location))
                or type(data["offset"]) is not int or not 0 <= data["offset"] <= 100000
                or data["offset"] % 10):
            return failure("Check your search text, ordering and page.", 400)
    radius = data.get("radius", 25)
    if type(radius) is not int or radius not in (2, 5, 10, 25):
        return failure("Choose a supported radius.", 400)
    try:
        if isinstance(finder, RegionalCare):
            location = data["location"]
            if not finder.supports(location):
                return failure("Outside coverage or unknown area. Try Bengaluru, a listed neighbourhood or a mapped postal code.", 422)
            if advanced:
                return finder.search(**advanced)
            return {"places": finder.find(location, data["kind"], radius)}
        return {"places": finder.find(data["location"], data["kind"])}
    except (Unavailable, TimeoutError):
        return failure("Location search unavailable. Try again later.", 503)


@app.route("/assessment")
def assessment():
    return render_dashboard()


@app.route("/analyze", methods=["POST"])
def analyze():
    if request.content_length == 0 or (request.content_length is None and not request.mimetype):
        return render_dashboard("Please describe symptoms in words before submitting.", 400)
    if request.mimetype not in {"application/x-www-form-urlencoded", "multipart/form-data"}:
        raise UnsupportedMediaType()
    values = request.form.getlist("symptoms")
    if len(values) != 1 or request.files:
        return render_dashboard("Submit one symptom description using the form; files are not supported.", 400)
    raw = values[0]
    if len(raw) > MAX_SYMPTOM_LENGTH:
        return render_dashboard(f"Use at most {MAX_SYMPTOM_LENGTH} characters for symptoms.", 400)
    if any(unicodedata.category(char).startswith("C") and char not in "\r\n\t" for char in raw):
        return render_dashboard("Remove unsupported control or hidden characters from the description.", 400)
    symptoms = raw.strip()
    if not symptoms or not any(char.isalpha() for char in symptoms):
        return render_dashboard("Please describe symptoms in words before submitting.", 400, symptoms)
    # Safety is part of analysis and cannot be disabled by a client field or setting.
    analysis = analyze_symptoms(symptoms)

    return render_template("result.html", analysis=analysis, symptoms=symptoms)


@app.errorhandler(BadRequest)
def malformed_request(_error):
    if request.path.startswith("/api/"):
        return failure("Invalid request.", 400)
    return render_dashboard("The request could not be read. Submit a symptom description using the form.", 400)


@app.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    if request.path.startswith("/api/"):
        return failure("Request is too large.", 413)
    return render_dashboard("The submission is too large. Use the symptom form without attachments.", 413)


@app.errorhandler(UnsupportedMediaType)
def unsupported_media(_error):
    return render_dashboard("Unsupported submission format. Use the symptom form; JSON and files are not supported.", 415)


@app.errorhandler(404)
def missing_page(error):
    if request.path.startswith("/api/") or request.accept_mimetypes.best != "text/html":
        return error
    return render_template("unavailable.html", status=404,
                           message="The page you requested is unavailable. Check the address or return to MedInsight."), 404


@app.errorhandler(403)
@app.errorhandler(429)
def blocked(error):
    message = ("Too many requests. Wait a minute before retrying." if error.code == 429
               else "Local access only. Refresh the page and retry.")
    if request.path.startswith("/api/"):
        return failure(message, error.code)
    if request.accept_mimetypes.best == "text/html":
        return render_template("unavailable.html", status=error.code, message=message), error.code
    return message, error.code


@app.route("/emergency")
def emergency():
    emergency_support = {
        "when_to_call": [
            "Chest pain or pressure",
            "Trouble breathing or bluish lips",
            "Severe bleeding, collapse, or unconsciousness",
            "Sudden confusion, seizure, or one-sided weakness",
            "Sudden severe headache or tongue/throat swelling",
            "Immediate danger of self-harm or inability to stay safe",
        ],
        "while_waiting": [
            "Stay with the patient and keep them calm.",
            "Do not give food or drink if consciousness is affected.",
            "Keep prescribed emergency medicines nearby if available.",
        ],
    }
    return render_template("emergency.html", emergency_support=emergency_support, disclaimer=DISCLAIMER)


@app.route("/reports")
@member_only
def reports():
    store = app.extensions["chats"]
    owner = session["csrf"]
    summaries = []
    for item in store.list_owned(owner):
        state = store.acquire((owner, item["id"]), False)
        if not state:
            continue
        try:
            for entry in reversed(state.messages):
                reply = entry.get("reply", {})
                priority = reply.get("level") in ("urgent", "emergency")
                if reply.get("action") and (priority or reply.get("summary")):
                    summaries.append(dict(chat=item, reply=reply, date=entry["date"]))
                    break
        finally:
            state.lock.release()
    return render_template("reports.html", lab_topics=TOPICS, summaries=summaries)


@app.get("/preferences")
def guest_preferences():
    if session.get("identity"):
        return redirect("/settings")
    if not session.guest:
        return redirect("/sign-in")
    return render_template("settings.html", rules_version=RULES_VERSION)


@app.route("/settings")
@member_only
def settings():
    return render_template("settings.html", rules_version=RULES_VERSION,
                           profile_saved=session.pop("profile_saved", False), **workspace.overview())


if __name__ == "__main__":
    operations.validate(app, os.environ)
    try:
        app.run(debug=False, use_reloader=False)
    finally:
        operations.shutdown(app)
