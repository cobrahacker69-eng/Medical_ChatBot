from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import os
import sys

from app import app
from chat import Chats
from database.connection import engine, DatabaseUnavailable
from demo_sessions import MemorySessions
from medical_reports.extraction import execute
from medical_reports.probe import local_only
from medical_reports.store import IntakeError
from operations import validate, record, snapshot, shutdown
from tests import form_client


class Runtime(TestCase):
    def test_config(self):
        for env in ({"VERCEL":"1"}, {"FLASK_DEBUG":"1"}, {"WEB_CONCURRENCY":"2"},
                    {"MIGRATION_DATABASE_URL":"invalid"}, {"MEDINSIGHT_AUTH_ENABLED":"1"}):
            with self.assertRaises(RuntimeError):
                validate(app, env)

    def test_fail_closed_tls(self):
        with patch.dict(os.environ, dict(MEDINSIGHT_DATABASE_ENABLED="1", DATABASE_URL=
                "postgresql://" + "medinsight_runtime:synthetic@invalid.invalid/db", PGSSLROOTCERT=__file__,
                PGSSLMODE="require")), patch("database.connection.create_engine") as make:
            with self.assertRaises(DatabaseUnavailable):
                engine()
            make.assert_not_called()

    def test_probe(self):
        c = app.test_client()
        with patch.dict(app.extensions, places=object()):
            for path in ("/livez", "/readyz"):
                r = c.get(path)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(len(r.json), 1)
                self.assertIn("no-store", r.headers["Cache-Control"])
                self.assertNotIn("Set-Cookie", r.headers)
                self.assertEqual(c.get(path,headers={"X-Forwarded-For":"127.0.0.1"}).status_code,403)
        self.assertEqual(c.get("/readyz", environ_overrides={"wsgi.multiprocess":True}).status_code,503)
        self.assertEqual(c.get("/care", environ_overrides={"wsgi.multiprocess":True}).status_code,503)

    def test_bounded_events(self):
        with self.assertRaises(ValueError):
            record("synthetic sensitive string")
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(record, ["rate_limit"]*160))
        log = snapshot()
        self.assertEqual(len(log["events"]),128)
        self.assertNotIn("sensitive",str(log))

    def test_shutdown(self):
        chats = Chats()
        chats.create("demo")
        fixture = SimpleNamespace(session_interface=MemorySessions(),extensions=dict(
            draining=Event(), chats=chats, documents=SimpleNamespace(records={})))
        shutdown(fixture)
        shutdown(fixture)
        self.assertFalse(chats.entries)
        self.assertTrue(fixture.extensions["draining"].is_set())

    def test_revoked_during_turn(self):
        chats = Chats()
        owner = "synthetic"
        cid = chats.create(owner)
        other = chats.create("separate")
        active = chats.acquire((owner,cid),False)
        try:
            chats.revoke(owner)
            chats.save(active)
        finally:
            active.lock.release()
        self.assertEqual(chats.list_owned(owner),[])
        self.assertEqual(chats.list_owned("separate")[0]["id"],other)

    def test_session_rotation(self):
        with patch.dict(app.extensions, chats=Chats()):
            c = form_client(app)
            self.assertTrue(c.post("/api/new",json={}).json["id"])
            with c.session_transaction() as session:
                sid=session.sid
                owner=session["csrf"]
            with app.session_interface.lock:
                app.session_interface.discard(app,sid)
            self.assertEqual(app.extensions["chats"].list_owned(owner),[])

    def test_exception_log_is_constant(self):
        with self.assertLogs(app.logger, "ERROR") as messages:
            app.log_exception((ValueError, ValueError("sensitive synthetic body"), None))
        self.assertNotIn("sensitive", str(messages.output))

    def test_retrieval_failure_even_with_fallback(self):
        from providers import Unavailable
        from chat import Conversation, respond
        from evidence import LocalReferences
        references = LocalReferences()
        before = snapshot()["counts"].get("retrieval_failure", 0)
        with app.app_context(), patch.dict(app.extensions, ai=None, references=references, drugs=None), \
                patch.object(references, "select", side_effect=Unavailable()):
            reply = respond(Conversation(), "I have a cough")
        self.assertTrue(reply["action"])
        self.assertGreater(snapshot()["counts"]["retrieval_failure"], before)

    def test_worker_policy(self):
        for event,args in [("import",("PIL.ImageMath",)),("open",("file","wb",os.O_WRONLY)),
                           ("socket.connect",()),("subprocess.Popen",()),("os.remove",())]:
            with self.assertRaises(PermissionError):
                local_only(event,args)
        local_only("open",("file","rb",os.O_RDONLY))

    def test_task_workspace(self):
        code = "import os;print(os.getcwd());print('DATABASE_URL' in os.environ)"
        with patch.dict(os.environ, DATABASE_URL="synthetic"):
            paths = []
            for _ in range(2):
                raw = execute([sys.executable,"-I","-S","-c",code],b"",Event(),5,1024)
                path,leaked = raw.decode().splitlines()
                self.assertEqual(leaked,"False")
                self.assertFalse(Path(path).exists())
                paths.append(path)
            self.assertNotEqual(*paths)

    def test_bounded_worker(self):
        with self.assertRaises(IntakeError):
            execute([sys.executable,"-I","-S","-c","print('a'*50000)"],b"",Event(),5,16)
