from alembic import context
from database.connection import engine

# Keep Alembic bookkeeping out of public. Use one transaction for bootstrap and DDL.
bootstrap = "CREATE SCHEMA IF NOT EXISTS medinsight_meta"
if context.is_offline_mode():
    context.configure(url="postgresql+psycopg://", version_table_schema="medinsight_meta")
    with context.begin_transaction():
        context.execute(bootstrap)
        context.run_migrations()
else:
    db = engine(migration=True)
    try:
        with db.begin() as conn:
            if conn.exec_driver_sql("SELECT current_user").scalar() != "postgres":
                raise PermissionError()
            conn.exec_driver_sql("SET LOCAL lock_timeout='5s'")
            conn.exec_driver_sql(bootstrap)
            context.configure(connection=conn, version_table_schema="medinsight_meta")
            context.run_migrations()
    except Exception:
        raise RuntimeError("Migration failed. Check TLS, privileges and revision state.") from None
    finally:
        db.dispose()
