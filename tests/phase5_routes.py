from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4
from tests.test_accounts import Fixture
from local_demo import Window
from database.workspace import MEM
from database.connection import DatabaseUnavailable

check = TestCase()


def routes(app, db, a, b):
    auth = Fixture()
    with patch.dict(app.extensions, auth=auth, account_db=db, synthetic_db=db, ai=None,
                    drugs=None, requests=Window(500), auth_limit=Window(100)), patch.dict(app.config, TESTING=True):
        client = app.test_client()
        check.assertEqual(client.get("/library").status_code, 403)

        def login(repo):
            auth.uid = repo.owner
            client = app.test_client()
            client.get("/sign-in")
            with client.session_transaction() as session:
                token = session["csrf"]
            r = client.post("/sign-in", data=dict(csrf_token=token, email="demo@example.org",
                                                  password="synthetic fixture"))
            check.assertEqual(r.status_code, 302)
            with client.session_transaction() as session:
                return client, {"X-CSRF-Token": session["csrf"]}

        client, headers = login(a)
        check.assertEqual(client.post("/api/saved/new").status_code, 403)
        with patch.dict(app.config, TESTING=False):
            check.assertEqual(client.get("/library").status_code, 403)
        key = client.post("/api/saved/new", headers=headers).json["id"]
        data = dict(conversation=key, id=str(uuid4()), message="I have a cough", turn=0)

        def send(**changes):
            return client.post("/api/saved/chat", headers=headers, json=dict(data, **changes))

        check.assertEqual(send(user_id=str(b.owner)).status_code, 400)
        a.decide(MEM, True)
        a.change("conditions", dict(name="cough", status="Uncertain"))
        first = send()
        check.assertEqual(first.status_code, 200)
        def compare():
            return client.post("/api/saved/review", headers=headers, json=dict(conversation=key, turn=1))
        check.assertEqual(compare().json["matches"][0]["name"], "cough")
        a.forget()
        check.assertFalse(compare().json["matches"])
        a.decide(MEM, False)
        check.assertEqual(compare().status_code, 409)
        check.assertEqual(send().json, first.json)
        check.assertEqual(send(id=str(uuid4())).status_code, 409)
        check.assertEqual(send(turn=1, id=str(uuid4()), message="My father has chest pain").status_code, 200)
        check.assertEqual(client.get("/api/saved/restore", headers={"X-Conversation":key}).json["turn"], 2)
        with patch("workspace.Workspace.restore", side_effect=DatabaseUnavailable()):
            check.assertEqual(send().status_code, 503)
        a.decide(MEM, True)
        a.change("conditions", dict(name="SyntheticUnique", status="Uncertain"))
        for path in ("/library", "/dashboard", "/settings", "/health", "/timeline", "/reports", "/"):
            r = client.get(path)
            check.assertEqual(r.status_code, 200, path)
            check.assertIn("no-store", r.headers["Cache-Control"])
        with patch("workspace.respond") as model:
            check.assertEqual(send(turn=2).status_code, 409)
            model.assert_not_called()
        r = client.post("/manage", headers=headers, data=dict(action="rename", id=key, title="<script>x</script>"))
        check.assertEqual(r.status_code, 302)
        check.assertIn(b"&lt;script&gt;", client.get("/library").data)
        check.assertEqual(client.post("/library", headers=headers, data=dict(offset="-5")).status_code, 409)
        check.assertEqual(client.post("/timeline", headers=headers, data=dict(day="2000-01-01")).data.count(b"<article"), 0)
        client, headers = login(b)
        check.assertEqual(send().status_code, 409)
        check.assertEqual(client.get("/api/saved/restore", headers={"X-Conversation":key}).status_code, 409)
        for action in ("delete", "rename"):
            check.assertEqual(client.post("/manage", headers=headers, data=dict(
                action=action, confirm="yes", id=key, title="Stolen")).status_code, 409)
        export = client.post("/manage", headers=headers, data=dict(action="export", confirm="yes"))
        check.assertEqual(export.status_code, 200)
        check.assertNotIn(key.encode(), export.data)
        check.assertNotIn(b"SyntheticUnique", export.data)
        auth.failure = 400
        with client.session_transaction() as session:
            session["identity"]["exp"] = 0
            session.modified = True
        check.assertEqual(send().status_code, 401)
        auth.failure = None
        print("PASS synthetic routes, CSRF, stale tab, retries, failure, expiry, two-user isolation")
        a.purge()
        auth.uid = a.owner
        import sys
        if "--browser" in sys.argv:
            from tests.phase5_browser import inspect
            inspect(app)
