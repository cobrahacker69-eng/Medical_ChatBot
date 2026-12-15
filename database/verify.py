"""Read-only, no medical rows returned. Run with python -m database.verify."""
from sqlalchemy import text
from .connection import engine


def main():
    db = engine()
    try:
        with db.connect() as c:
            c.exec_driver_sql("SET TRANSACTION READ ONLY")
            checks = c.execute(text("""
                SELECT current_user = 'medinsight_runtime' AND session_user = current_user,
                       NOT (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole OR rolreplication),
                       NOT EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid),
                       NOT has_schema_privilege('medinsight','CREATE'),
                       NOT has_table_privilege('medinsight.health_profiles','SELECT'),
                       NOT has_table_privilege('medinsight.messages','UPDATE'),
                       has_table_privilege('medinsight.messages','INSERT'),
                       (SELECT count(*)=14 FROM pg_class WHERE relnamespace='medinsight'::regnamespace
                         AND relkind='r' AND relrowsecurity AND relforcerowsecurity AND relowner<>r.oid),
                       NOT EXISTS (SELECT FROM medinsight.conversations),
                       NOT EXISTS (SELECT FROM medinsight.messages),
                       NOT EXISTS (SELECT FROM medinsight.conversation_context)
                FROM pg_roles r WHERE rolname=current_user
            """)).one()
            if not all(checks):
                raise PermissionError()
    finally:
        db.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("Runtime verification failed. Check role, TLS, grants and RLS.") from None
    print("Runtime login, role restrictions and identity-free denial passed.")
