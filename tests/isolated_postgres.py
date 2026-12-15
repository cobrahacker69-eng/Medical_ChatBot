"""Run as python -m tests.isolated_postgres. Never inherit hosted DB settings."""
import os
import secrets
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from database.provision import enable


def run():
    for name in list(os.environ):
        if name.startswith("PG") or name.endswith("DATABASE_URL"):
            del os.environ[name]
    binaries = Path(os.getenv("TEST_PG_BIN", ".venv/pgtest/node_modules/@embedded-postgres/windows-x64/native/bin")).resolve()
    openssl = os.getenv("TEST_OPENSSL", r"C:\Program Files\Git\usr\bin\openssl.exe")
    with tempfile.TemporaryDirectory(dir=".venv", ignore_cleanup_errors=True) as folder:
        root = Path(folder).resolve()
        data = root / "data"
        password, runtime = secrets.token_hex(24), secrets.token_hex(24)
        secret = root / "pw"
        secret.write_text(password, encoding="ascii")
        subprocess.run([binaries / "initdb", "-D", data, "-U", "postgres", "-A", "scram-sha-256",
                        "--pwfile", secret, "--locale=C", "-E", "UTF8"], check=True)
        secret.unlink()
        cert = data / "server.crt"
        subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", data / "server.key", "-out", cert], check=True, stderr=subprocess.DEVNULL)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        address = f"127.0.0.1:{port}/postgres"
        os.environ.update(MIGRATION_DATABASE_URL=f"postgresql://postgres:{password}@{address}",
                          DATABASE_URL=f"postgresql://medinsight_runtime:{runtime}@{address}",
                          MEDINSIGHT_DATABASE_ENABLED="1", MEDINSIGHT_POOL_SIZE="1",
                          PGSSLROOTCERT=str(cert), PGSSLMODE="verify-full")
        ctl = [binaries / "pg_ctl", "-D", data, "-w"]
        subprocess.run(ctl + ["-l", root / "local.log", "-o",
                              f"-h 127.0.0.1 -p {port} -c ssl=on", "start"], check=True)
        try:
            with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"], autocommit=True) as admin:
                admin.execute("CREATE SCHEMA auth; CREATE TABLE auth.users(id uuid PRIMARY KEY); "
                              "CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role")
                command.upgrade(Config("alembic.ini"), "head")
                enable(runtime)
                print("Local migration OK", admin.info.server_version, flush=True)
                if "--migration-only" not in sys.argv:
                    from tests.postgres_cases import verify
                    verify(admin)
        finally:
            subprocess.run(ctl + ["stop", "-m", "fast"], check=True)


if __name__ == "__main__":
    run()
