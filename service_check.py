"""Local console checks. No public endpoint, no user rows or credential output."""
from sqlalchemy import text
from app import app
from chat import respond
from conversation import Conversation


def report(name, check):
    try:
        result = check()
    except Exception:
        result = "unavailable"
    print(name, result)


def account():
    provider = app.extensions["auth"]
    if not provider:
        return "disabled or unconfigured"
    info = provider.call("settings", method="GET")
    flags = info.get("external", {})
    return (f"available, Google={flags.get('google') is True}, email={flags.get('email') is True}, "
            f"registration={info.get('disable_signup') is False}, "
            f"confirmation required={info.get('mailer_autoconfirm') is False}")


def postgres():
    db = app.extensions["account_db"]
    if db is None:
        return "disabled or unconfigured"
    from database.connection import transaction
    from uuid import uuid4
    from time import perf_counter
    from statistics import median
    elapsed = []
    backend_states = set()
    pooled = (db.url.host or "").endswith(".pooler.supabase.com")
    print("Managed pooler endpoint", pooled)
    for attempt in range(6):
        start = perf_counter()
        with transaction(db, uuid4()) as s:
            ready, upstream_tls, optional = s.execute(text("""
                SELECT row_security_active('medinsight.profiles') AND
                       row_security_active('medinsight.consents') AND
                       has_table_privilege('medinsight.consents','SELECT') AND
                       has_column_privilege('medinsight.profiles','display_name','UPDATE') ,
                       (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),
                       EXISTS(SELECT FROM pg_attribute WHERE attrelid='medinsight.health_profiles'::regclass
                              AND attname='preference' AND NOT attisdropped)
            """)).one()
            connection = s.connection().connection.driver_connection
            if not ready or not connection.pgconn.ssl_in_use:
                return "account checks failed"
            if attempt == 0:
                print("Client TLS active, verification required by engine")
            # A missing statistics row is distinct from an explicit false.
            backend_states.add({True:"on", False:"off", None:"unknown"}[upstream_tls])
        elapsed.append(round(1000 * (perf_counter() - start), 1))
    print("Restricted transaction ms", elapsed, "warm median", median(elapsed[1:]))
    return ("client TLS, RLS and pool OK, backend session TLS " + "/".join(sorted(backend_states))
            + ", optional preference column " + ("present" if optional else "absent"))


def fallback():
    with app.test_request_context("/", headers={"X-Disable-AI":"1"}):
        answer = respond(Conversation(), "I have a cough")
        return "available" if answer.get("level") and answer.get("action") else "incomplete"


if __name__ == "__main__":
    print("Flask routes", len(list(app.url_map.iter_rules())))
    report("Supabase Auth", account)
    report("PostgreSQL", postgres)
    report("Knowledge", lambda: "available" if app.extensions["references"].search("cough") else "no result")
    report("Regional directory", lambda: len(app.extensions["places"].rows))
    print("External AI", "configured" if app.extensions.get("ai") else "disabled")
    report("Local response", fallback)
