"""Read-only account setup diagnostics. No user rows, tokens or URLs printed."""
import os
import ssl
import re
import sys
from sqlalchemy.engine import make_url

from sqlalchemy import text

from auth_provider import Supabase
from database.connection import engine


def validate_runtime_uri(value, project):
    try:
        url = make_url(value)
        ref = re.fullmatch(r"https://([a-z0-9]+)\.supabase\.co/?", project)
        if (ref and url.drivername in ("postgresql", "postgres", "postgresql+psycopg")
                and url.username == "medinsight_runtime." + ref[1]
                and re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", url.host or "")
                and (url.port is None or url.port == 5432)
                and url.password and url.database == "postgres" and not url.query
                and not re.search(r"\s|%(?![0-9A-Fa-f]{2})", value)):
            return
    except Exception:
        pass
    raise SystemExit("Invalid restricted URI. Use medinsight_runtime.PROJECT_REF, the matching session pooler host, port 5432, /postgres and a URL-encoded password.")


def main():
    if os.getenv("MIGRATION_DATABASE_URL"):
        raise SystemExit("Use a separate runtime shell without migration credentials.")
    missing = [key for key in ("DATABASE_URL", "PGSSLROOTCERT", "SUPABASE_URL",
                               "SUPABASE_PUBLISHABLE_KEY") if not os.getenv(key)]
    if missing:
        raise SystemExit("Missing settings: " + ", ".join(missing))
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co/?", os.environ["SUPABASE_URL"]):
        raise SystemExit("Use the HTTPS project URL from Supabase Connect, without /auth/v1.")
    if not os.environ["SUPABASE_PUBLISHABLE_KEY"].startswith("sb_publishable_"):
        raise SystemExit("Use the project publishable key from Settings > API Keys.")
    validate_runtime_uri(os.environ["DATABASE_URL"], os.environ["SUPABASE_URL"])
    try:
        ssl.create_default_context(cafile=os.environ["PGSSLROOTCERT"])
    except Exception:
        raise SystemExit("Invalid CA certificate. Check PGSSLROOTCERT and use the downloaded PEM file.") from None
    if os.getenv("MEDINSIGHT_AUTH_ENABLED") != "1":
        raise SystemExit("Enable MEDINSIGHT_AUTH_ENABLED first.")
    try:
        db = engine()
        try:
            with db.connect() as conn:
                conn.exec_driver_sql("SET TRANSACTION READ ONLY")
                ready = conn.scalar(text("""
                    SELECT current_user='medinsight_runtime' AND session_user=current_user
                    AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb)
                    AND has_table_privilege('medinsight.profiles','SELECT')
                    AND has_column_privilege('medinsight.profiles','display_name','UPDATE')
                    AND has_column_privilege('medinsight.profiles','id','INSERT')
                    AND has_table_privilege('medinsight.consents','SELECT')
                    AND has_column_privilege('medinsight.consents','granted','INSERT')
                    AND NOT has_table_privilege('medinsight.consents','DELETE')
                    AND NOT has_table_privilege('medinsight.profiles','DELETE')
                    AND row_security_active('medinsight.profiles')
                    AND row_security_active('medinsight.consents')
                    FROM pg_roles WHERE rolname=current_user
                """))
        finally:
            db.dispose()
    except Exception:
        raise SystemExit("Runtime database check failed. Check TLS and restricted credentials.") from None
    if not ready:
        raise SystemExit("Unexpected account grants or RLS. Check revision 002_accounts.")
    print("Restricted account grants and RLS present.")
    try:
        provider = Supabase(os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_PUBLISHABLE_KEY"])
        settings = provider.call("settings", method="GET")
        email = settings["external"]["email"] and not settings["disable_signup"]
        confirm = not settings["mailer_autoconfirm"]
        google = settings["external"].get("google", False)
    except Exception:
        raise SystemExit("Auth settings unavailable. Check project URL and publishable key.") from None
    print("Email signup enabled:", bool(email))
    print("Confirmation required:", bool(confirm))
    print("Google provider enabled:", bool(google))
    print("Local Google switch enabled:", os.getenv("MEDINSIGHT_GOOGLE_ENABLED") == "1")
    if not google:
        print("Check Authentication > Providers > Google in the matching Supabase project.")
    if os.getenv("MEDINSIGHT_GOOGLE_ENABLED") != "1":
        print("Run start-local.ps1 with -Google to enable the local switch.")
    print("Expected local redirect URL: http://127.0.0.1:5000/auth/callback")
    if not email or not confirm:
        raise SystemExit("Check Supabase email and confirmation settings before registration.")
    print("Configuration checks only. Test actual delivery and sign-in separately.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--uri-only"]:
        validate_runtime_uri(os.getenv("DATABASE_URL", ""), os.getenv("SUPABASE_URL", ""))
    else:
        main()
