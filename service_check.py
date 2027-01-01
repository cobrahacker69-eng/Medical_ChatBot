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
    print("Managed pooler endpoint", pooled, "port", db.url.port or 5432)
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
                if connection.info.get_parameters().get("sslmode") != "verify-full":
                    return "invalid TLS policy"
                print("Client TLS active, verify-full")
            # A missing statistics row is distinct from an explicit false.
            backend_states.add({True:"on", False:"off", None:"unknown"}[upstream_tls])
        elapsed.append(round(1000 * (perf_counter() - start), 1))
    print("Restricted transaction ms", elapsed, "warm median", median(elapsed[1:]))
    return ("client TLS, RLS and pool OK, backend session TLS " + "/".join(sorted(backend_states))
            + ", optional preference column " + ("present" if optional else "absent"))


def certificate():
    """Separate SSLRequest to the configured managed endpoint. Never sends credentials."""
    import os
    import ssl
    import socket
    import struct
    url = app.extensions["account_db"].url
    if not url.host.endswith(".pooler.supabase.com") or url.port not in (5432, 6543):
        return "not a recognized managed endpoint"
    context = ssl.create_default_context(cafile=os.environ["PGSSLROOTCERT"])
    with socket.create_connection((url.host, url.port), timeout=6) as sock:
        sock.sendall(struct.pack("!II", 8, 80877103))
        if sock.recv(1) != b"S":
            return "TLS negotiation rejected"
        with context.wrap_socket(sock, server_hostname=url.host) as secure:
            return f"chain and hostname verified, {secure.version()}, leaf expires {secure.getpeercert()['notAfter']}"


def privileges():
    from database.verify import main
    main()
    return "role restrictions, forced RLS and identity-free denial verified"


def fallback():
    with app.test_request_context("/", headers={"X-Disable-AI":"1"}):
        answer = respond(Conversation(), "I have a cough")
        return "available" if answer.get("level") and answer.get("action") else "incomplete"


if __name__ == "__main__":
    print("Flask routes", len(list(app.url_map.iter_rules())))
    report("Supabase Auth", account)
    report("Pooler certificate", certificate)
    report("PostgreSQL", postgres)
    report("Runtime grants", privileges)
    report("Knowledge", lambda: "available" if app.extensions["references"].search("cough") else "no result")
    report("Regional directory", lambda: len(app.extensions["places"].rows))
    print("External AI", "configured" if app.extensions.get("ai") else "disabled")
    report("Local response", fallback)
