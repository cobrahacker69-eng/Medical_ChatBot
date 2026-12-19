"""Loopback-only synthetic UI fixture. Run separately from the real launcher."""
if __name__ == "__main__":
    import os
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    for key in list(os.environ):
        if key.startswith(("MEDINSIGHT_", "SUPABASE_", "GROQ_", "DATABASE_URL")):
            del os.environ[key]
    import accounts
    from tests.test_accounts import Fixture, Window, app
    from groq_ai import Groq

    record = dict(name="Demo", created="Demo", choices={"external_ai": True, "privacy_notice": True})

    def profile(db, uid, **updates):
        if "choices" in updates:
            updates["choices"]["privacy_notice"] = bool(updates.get("notice"))
        record.update(updates)
        return record

    accounts.profile = profile
    app.extensions.update(auth=Fixture(), requests=Window(1000), auth_limit=Window(200),
                          ai=Groq(dict(app.config, AI_CALLS=0, GROQ_KEY="synthetic")))
    app.run(host="127.0.0.1", port=5001, debug=False)
