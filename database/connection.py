import os
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


class DatabaseUnavailable(RuntimeError):
    pass


def engine(*, migration=False):
    try:
        if not migration and os.getenv("MEDINSIGHT_DATABASE_ENABLED") != "1":
            raise ValueError()
        url = make_url(os.environ["MIGRATION_DATABASE_URL" if migration else "DATABASE_URL"])
        cert = os.environ["PGSSLROOTCERT"]
        role = (url.username or "").split(".")[0]
        if (url.drivername not in ("postgres", "postgresql", "postgresql+psycopg")
                or not url.host or not url.password or not url.database or url.query
                or role != ("postgres" if migration else "medinsight_runtime")
                or os.environ.get("PGSSLMODE") != "verify-full" or not Path(cert).is_file()):
            raise ValueError()
        timeout = int(os.getenv("MEDINSIGHT_DB_TIMEOUT", "5"))
        size = int(os.getenv("MEDINSIGHT_POOL_SIZE", "2"))
        if not 1 <= timeout <= 15 or not 1 <= size <= 4:
            raise ValueError()
        return create_engine(url.set(drivername="postgresql+psycopg"),
                             pool_size=1 if migration else size, max_overflow=0,
                             pool_pre_ping=True, pool_timeout=timeout, hide_parameters=True,
                             connect_args=dict(sslmode="verify-full", sslrootcert=cert,
                                               connect_timeout=timeout, prepare_threshold=None))
    except Exception:
        pass
    raise DatabaseUnavailable("Check database role, TLS and configuration.")


@contextmanager
def transaction(db, owner):
    """Only call with a UUID from a trusted server-side identity verifier."""
    if not isinstance(owner, UUID):
        raise PermissionError()
    try:
        with Session(db, expire_on_commit=False) as session, session.begin():
            valid = session.scalar(text("""
                SELECT current_user = 'medinsight_runtime' AND session_user = current_user
                AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication)
                FROM pg_roles WHERE rolname=current_user"""))
            if not valid:
                raise PermissionError()
            session.execute(text("SELECT set_config('medinsight.owner', :id, true), "
                                 "set_config('statement_timeout','5000',true), "
                                 "set_config('lock_timeout','2500',true)"), {"id": str(owner)})
            yield session
        return
    except (PermissionError, LookupError, ValueError):
        raise
    except Exception as exc:
        from operations import record
        from sqlalchemy.exc import TimeoutError as PoolTimeout
        code = getattr(getattr(exc, "orig", None), "sqlstate", None)
        record("database_timeout" if isinstance(exc, (PoolTimeout, TimeoutError))
               or code in ("57014", "55P03") else "database_failure")
    raise DatabaseUnavailable("Database operation failed. Save unconfirmed.")
