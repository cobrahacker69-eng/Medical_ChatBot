"""Optional one-time administrator action, separate from the schema revision."""
from getpass import getpass
from warnings import simplefilter
from getpass import GetPassWarning
from .connection import engine


def enable(password):
    if len(password) < 24:
        raise ValueError()
    db = engine(migration=True)
    try:
        with db.begin() as conn:
            if not conn.exec_driver_sql("""
                SELECT NOT (rolcanlogin OR rolsuper OR rolbypassrls OR rolcreaterole
                            OR rolcreatedb OR rolreplication OR rolinherit)
                       AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=r.oid)
                       AND has_table_privilege(r.oid,'medinsight.messages','INSERT')
                       AND NOT has_schema_privilege(r.oid,'medinsight','CREATE')
                FROM pg_roles r WHERE rolname='medinsight_runtime'
            """).scalar():
                raise PermissionError()
            conn.exec_driver_sql("SET LOCAL password_encryption = 'scram-sha-256'")
            conn.connection.driver_connection.pgconn.change_password(b"medinsight_runtime", password.encode())
            conn.exec_driver_sql("ALTER ROLE medinsight_runtime LOGIN")
    finally:
        db.dispose()


if __name__ == "__main__":
    simplefilter("error", GetPassWarning)
    try:
        pw = getpass("New random runtime password (24+ characters): ")
        if pw != getpass("Confirm runtime password: "):
            raise ValueError()
        enable(pw)
    except Exception:
        raise SystemExit("Login setup failed. Check password confirmation, role and administrative privileges.") from None
    print("Restricted login enabled.")
