"""Run only through the disposable TLS cluster launcher."""
import os
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from tests.isolated_postgres import run
from database.connection import engine
from database.accounts import profile
from database.workspace import Workspace, SAVE, MEM

check = TestCase()


def verify(admin):
    os.environ.update(MEDINSIGHT_AI="off", MEDINSIGHT_MEDLINE="0", MEDINSIGHT_DRUGS="0",
                      MEDINSIGHT_AUTH_ENABLED="0")
    from app import app
    from chat import respond
    from database.synthetic_health import SQL
    admin.execute(SQL)
    db = engine()
    a, b = [Workspace(db, uuid4()) for _ in range(2)]
    for repo in (a, b):
        admin.execute("INSERT INTO auth.users VALUES (%s)", (repo.owner,))
        profile(db, repo.owner, initial="Demo", notice=True, choices={SAVE: True})
        check.assertRaises(PermissionError, repo.create)
        repo.decide(SAVE, True)
    cid = a.create()
    a.rename(cid, "Research 100%")
    check.assertEqual(len(a.page("%")), 1)
    check.assertFalse(b.page())
    check.assertRaises(LookupError, b.restore, cid)
    check.assertRaises(LookupError, b.rename, cid, "Other")
    check.assertRaises(LookupError, b.delete, cid)
    with app.test_request_context("/"):
        for i, msg in enumerate(["I have a cough", "for three days", "My father has chest pain",
                                 "Back to my cough"]):
            revision, state = a.restore(cid)
            check.assertEqual(i, revision)
            reply = respond(state, msg)
            state.last_input = msg
            rid = str(uuid4())
            a.append(cid, revision, rid, state, reply)
            check.assertRaises(ValueError, a.append, cid, revision, rid, state, reply)
            check.assertEqual(a.restore(cid)[1].last_input, msg)
    check.assertGreaterEqual(len(state.archived), 1)
    check.assertEqual(len(a.timeline(None, cid, 0)), 4)
    check.assertFalse(b.timeline(None, cid, 0))
    check.assertNotIn(str(cid), str(list(b.export())))
    check.assertIn(str(cid), str(list(a.export())))
    a.decide(SAVE, False)
    check.assertRaises(PermissionError, a.restore, cid)
    a.decide(SAVE, True)
    check.assertFalse(a.page())
    for _ in range(12):
        a.create()
    check.assertEqual(len(a.page()), 11)
    check.assertEqual(len(a.page(offset=10)), 2)
    a.clear()
    check.assertFalse(a.page())
    print("PASS workspace chat, versioned consent, isolation, revision, withdrawal")
    check.assertRaises(PermissionError, a.health)
    for repo in (a, b):
        repo.decide(MEM, True)
    a.change("allergies", dict(name="Sample", status="Uncertain"))
    key = a.health().allergies[0]["id"]
    check.assertIsNone(b.health())
    check.assertRaises(LookupError, b.change, "allergies", {}, key, True)
    a.change("allergies", dict(name="Corrected"), key)
    check.assertEqual(a.health().allergies[0]["name"], "Corrected")
    a.change("allergies", {}, key, True)
    check.assertFalse(a.health().allergies)
    a.decide(MEM, False)
    check.assertRaises(PermissionError, a.health)
    print("PASS independent memory, isolation, edit, delete and purge")
    from tests.phase5_routes import routes
    routes(app, db, a, b)
    db.dispose()


if __name__ == "__main__":
    with patch("tests.postgres_cases.verify", verify):
        run()
