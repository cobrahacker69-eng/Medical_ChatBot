"""Explicit single synthetic chat check. No keys, headers or provider bodies printed."""
from time import monotonic
from app import app
from chat import respond, Conversation
from groq_ai import configuration_issue


def main():
    issue = configuration_issue(app.config)
    if issue:
        raise SystemExit("Live chain unverified. Diagnostic: " + issue)
    if not app.extensions["references"]:
        raise SystemExit("Live chain unverified. Diagnostic: medline_disabled")
    start = monotonic()
    try:
        with app.app_context():
            result = respond(Conversation(), "Explain migraine")
    except Exception:
        raise SystemExit("Live chain unverified. Diagnostic: internal_exception") from None
    print("Elapsed seconds", round(monotonic()-start, 2))
    print("Mode", result["mode"])
    print("Sources", [s["origin"] for s in result["sources"]])
    if result["mode"] != "ai" or not any(s["origin"] == "Live MedlinePlus search" for s in result["sources"]):
        code = result.get("diagnostic", "live_evidence_unavailable")
        raise SystemExit("Live chain unverified. Diagnostic: " + code)
    print("Live Groq and MedlinePlus response validated")


if __name__ == "__main__":
    main()
