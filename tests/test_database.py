import os
import unittest
from io import StringIO
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy.exc import OperationalError
from database.connection import DatabaseUnavailable, engine, transaction
from database.models import Base
from database.history import memory
from conversation import Conversation


class Foundation(unittest.TestCase):
    def test_schema(self):
        tables = [t for t in Base.metadata.sorted_tables if t.schema == "medinsight"]
        self.assertEqual(len(tables), 14)
        output = StringIO()
        command.upgrade(Config("alembic.ini", output_buffer=output), "head", sql=True)
        sql = output.getvalue()
        for table in tables:
            self.assertIn("CREATE TABLE " + table.fullname + " (", sql)
            self.assertIn("ALTER TABLE " + table.fullname + " FORCE ROW LEVEL SECURITY", sql)
        self.assertNotIn("CREATE TABLE auth.", sql)

    def test_no_implicit_enable_or_admin(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(DatabaseUnavailable):
                engine()
            os.environ.update(MEDINSIGHT_DATABASE_ENABLED="1", PGSSLMODE="verify-full",
                              PGSSLROOTCERT=__file__)
            for role in ("postgres", "service_role", "other"):
                os.environ["DATABASE_URL"] = f"postgresql://{role}:fake@localhost/db"
                with self.assertRaises(DatabaseUnavailable):
                    engine()

    def test_tls_cannot_be_overridden(self):
        with patch.dict(os.environ, dict(MEDINSIGHT_DATABASE_ENABLED="1", PGSSLROOTCERT=__file__,
                                         PGSSLMODE="verify-full"), clear=True):
            os.environ["DATABASE_URL"] = "postgresql://medinsight_runtime:fake@localhost/db?sslmode=disable"
            with self.assertRaises(DatabaseUnavailable):
                engine()
            os.environ["DATABASE_URL"] = os.environ["DATABASE_URL"].split("?")[0]
            os.environ["PGSSLMODE"] = "require"
            with self.assertRaises(DatabaseUnavailable):
                engine()

    def test_outage_is_sanitized(self):
        with patch("database.connection.Session", side_effect=OperationalError("sensitive", {}, Exception())):
            with self.assertRaises(DatabaseUnavailable) as caught, transaction(None, uuid4()):
                self.fail()
            self.assertNotIn("sensitive", str(caught.exception))
            from app import app
            self.assertEqual(app.test_client().get("/emergency").status_code, 200)

    def test_identity_required(self):
        with self.assertRaises(PermissionError), transaction(None, "browser-id"):
            self.fail()

    def test_context_allowlist(self):
        self.assertEqual(set(memory(Conversation())), {"asked","pending","topics","mode","shared","details"})
