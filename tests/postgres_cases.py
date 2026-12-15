"""Real database checks invoked only by the disposable cluster launcher."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from uuid import UUID, uuid4

import psycopg
from sqlalchemy import text
from database.connection import engine, transaction, DatabaseUnavailable
from database.history import History, memory

check = TestCase()


def snapshot(repo, cid):
    revision, state = repo.restore(cid)
    return json.dumps([revision, state.title, state.created.isoformat(), state.updated.isoformat(),
                       memory(state), state.turns, state.messages, state.floor, state.reasons,
                       state.last_id, state.last_input, state.last_reply], sort_keys=True)


def verify(admin):
    os.environ.update(MEDINSIGHT_AI="off", MEDINSIGHT_MEDLINE="0", MEDINSIGHT_DRUGS="0")
    from app import app
    from chat import respond
    from database.verify import main
    main()
    a, b = uuid4(), uuid4()
    for uid in (a, b):
        admin.execute("INSERT INTO auth.users VALUES (%s)", (uid,))
    check.assertEqual(admin.execute("SELECT count(*) FROM pg_class WHERE relnamespace="
                                    "'medinsight'::regnamespace AND relkind='r' AND relrowsecurity "
                                    "AND relforcerowsecurity").fetchone()[0], 14)
    admin.execute("SET ROLE anon")
    with check.assertRaises(psycopg.errors.InsufficientPrivilege):
        admin.execute("SELECT * FROM medinsight.conversations")
    admin.execute("RESET ROLE")
    db = engine()
    from database.accounts import profile
    for uid in (a, b):
        profile(db, uid, initial="Synthetic", notice=True)
        saved = profile(db, uid, initial="Ignored", choices={"external_ai": True})
        check.assertEqual(saved["name"], "Synthetic")
        check.assertTrue(saved["choices"]["privacy_notice"])
        check.assertTrue(saved["choices"]["external_ai"])
        check.assertFalse(profile(db, uid, choices={})["choices"]["external_ai"])
    profile(db, a, name="First")
    with transaction(db, b) as s:
        check.assertEqual(s.scalar(text("SELECT count(*) FROM medinsight.profiles")), 1)
        check.assertEqual(s.execute(text("UPDATE medinsight.profiles SET display_name='bad' WHERE id=:a"),
                                    {"a": a}).rowcount, 0)
        check.assertEqual(s.scalar(text("SELECT count(*) FROM medinsight.consents WHERE user_id=:a"),
                                   {"a": a}), 0)
    for q in ("INSERT INTO medinsight.profiles(id) VALUES (:a)",
              "DELETE FROM medinsight.profiles", "UPDATE medinsight.consents SET granted=true",
              "INSERT INTO medinsight.consents(user_id,purpose,policy_version,granted) VALUES (:a,'external_ai','v',true)"):
        with check.assertRaises(DatabaseUnavailable), transaction(db, b) as s:
            s.execute(text(q), {"a": a})
    check.assertEqual(profile(db, a)["name"], "First")
    print("PASS owner-only profile, editing, notice, consent withdrawal and cross-user denial")
    verify_consent(app, db, admin, a, b)
    first, other = History(db, a), History(db, b)
    cid = first.create()
    first.rename(cid, "Synthetic")
    check.assertEqual(first.list_owned()[0].title, "Synthetic")
    check.assertEqual(other.list_owned(), [])
    with check.assertRaises(LookupError):
        other.restore(cid)
    with db.connect() as c:
        check.assertFalse(c.scalar(text("SELECT current_setting('medinsight.owner',true)")))
        check.assertEqual(c.scalar(text("SELECT count(*) FROM medinsight.conversations")), 0)
    with transaction(db, b) as s:
        for sql in ("UPDATE medinsight.conversations SET title='wrong'", "DELETE FROM medinsight.conversations"):
            check.assertEqual(s.execute(text(sql)).rowcount, 0)
    for query in ("INSERT INTO medinsight.conversations(user_id,title) VALUES (:a,'wrong')",
                  "UPDATE medinsight.conversations SET user_id=:a", "DELETE FROM medinsight.messages",
                  "SELECT * FROM medinsight.health_profiles", "CREATE TABLE medinsight.extra(id int)",
                  "INSERT INTO medinsight.messages(user_id,conversation_id,role,content,source_references,"
                  "sequence_number,request_id) VALUES (:b,:cid,'user','test','[]',1,'test')"):
        with check.assertRaises(DatabaseUnavailable), transaction(db, b) as s:
            s.execute(text(query), dict(a=a, b=b, cid=cid))
    with check.assertRaises(psycopg.errors.ForeignKeyViolation):
        admin.execute("INSERT INTO medinsight.feedback(user_id,conversation_id,category) VALUES (%s,%s,'test')", (b,cid))
    with check.assertRaises(DatabaseUnavailable), transaction(db, a) as s:
        s.execute(text("DELETE FROM medinsight.conversations"))
        s.execute(text("SELECT 1/0"))
    print("PASS restricted login, RLS, anonymous denial, grants, ownership, pool reuse, rollback")
    _, state = first.restore(cid)
    with app.app_context():
        reply = respond(state, "I have a cough and fever")
    check.assertTrue(state.pending)
    check.assertTrue(state.topics)
    reply["sources"] = [{"url": "https://example.org/synthetic", "title": "Synthetic fixture"}]
    second_db = engine()
    def submit(repo):
        try:
            return repo.append(cid, 0, "one", state, reply)
        except ValueError:
            return 0
    with ThreadPoolExecutor(2) as pool:
        check.assertEqual(sorted(pool.map(submit, (first, History(second_db, a)))), [0, 1])
    second_db.dispose()
    with check.assertRaises(psycopg.errors.UniqueViolation):
        admin.execute("INSERT INTO medinsight.messages(user_id,conversation_id,role,content,source_references,"
                      "sequence_number,request_id) VALUES (%s,%s,'user','test','[]',1,'another')", (a,cid))
    for n, message in enumerate(("two days", "I have chest pain", "hello"), 1):
        _, state = first.restore(cid)
        with app.app_context():
            reply = respond(state, message)
        if n == 1:
            with check.assertRaises(ValueError):
                first.append(cid, n, "one", state, reply)
        else:
            check.assertEqual(reply["level"], "emergency")
        first.append(cid, n, str(n), state, reply)
    with check.assertRaises(DatabaseUnavailable), transaction(db, a) as s:
        s.execute(text("UPDATE medinsight.conversation_context SET urgency_floor='undetermined'"))
    before = snapshot(first, cid)
    db.dispose()
    env = os.environ.copy()
    env.pop("MIGRATION_DATABASE_URL")
    subprocess.run([sys.executable, "-B", "-m", "tests.postgres_cases", str(a), str(cid)],
                   input=before, text=True, check=True, env=env)
    first.delete(cid)
    for table in ("conversations", "messages", "conversation_context"):
        check.assertEqual(admin.execute("SELECT count(*) FROM medinsight." + table).fetchone()[0], 0)
    db.dispose()
    print("PASS concurrent update, ordered messages, duplicate rejection, emergency, restart and cascade")


def verify_consent(app, db, admin, a, b):
    """Flask + disposable PostgreSQL. Only identity and external providers are simulated."""
    from unittest.mock import Mock, patch
    from database.accounts import OPTIONS, profile
    from local_demo import Window
    from tests.test_accounts import Fixture
    from chat import Chats
    from groq_ai import Groq

    auth = Fixture()
    auth.uid = a
    ai = Mock(spec=Groq)
    ai.compose.return_value = ({"passages": [0], "question": ""}, "")
    other = profile(db, b)["choices"]

    def login():
        client = app.test_client()
        client.get("/sign-in")
        response = post(client, "/sign-in", email="demo@example.org", password="synthetic fixture")
        check.assertEqual(response.location, "/")
        return client

    def post(client, path, **form):
        with client.session_transaction() as store:
            form["csrf_token"] = store["csrf"]
        return client.post(path, data=form)

    def message(client, prompt):
        with client.session_transaction() as store:
            headers = {"X-CSRF-Token": store["csrf"]}
        result = client.post("/api/chat", headers=headers, json={
            "conversation": str(uuid4()), "id": str(uuid4()), "turn": 0, "message": prompt})
        check.assertEqual(result.status_code, 200)
        return result.json

    def verify_page(client, enabled):
        page = client.get("/account")
        check.assertEqual(page.status_code, 200)
        for option in OPTIONS:
            check.assertEqual(f'name="{option}" value="yes" checked' in " ".join(page.text.split()), option in enabled)
            check.assertIn(f'name="{option}"', page.text)

    with patch.dict(app.extensions, auth=auth, account_db=db, ai=ai, references=None,
                    drugs=None, chats=Chats(), auth_limit=Window(60), requests=Window(100)):
        client = login()
        check.assertEqual(post(client, "/account", action="consent", external_ai="yes").status_code, 400)
        # Each transition toggles one permission. Visit every combination and finish withdrawn.
        for mask in (0, 1, 3, 2, 6, 7, 5, 4, 0):
            enabled = {key for i, key in enumerate(OPTIONS) if mask & (1 << i)}
            response = post(client, "/account", action="consent", notice="yes",
                            **{key: "yes" for key in enabled})
            check.assertEqual(response.status_code, 200)
            check.assertIn("Changes saved.", response.text)
            verify_page(client, enabled)
            check.assertEqual(profile(db, b)["choices"], other)
            check.assertEqual(post(client, "/logout").location, "/sign-in")
            client = login()
            verify_page(client, enabled)
            ai.reset_mock()
            message(client, "Explain migraine")
            check.assertEqual(ai.compose.call_count, int("external_ai" in enabled))
            if "external_ai" not in enabled:
                check.assertFalse(ai.method_calls)
            ai.reset_mock()
            check.assertEqual(message(client, "I have chest pain")["level"], "emergency")
            check.assertFalse(ai.method_calls)
            check.assertIn("Get immediate help", client.get("/emergency").text)
        for table in ("conversations", "messages", "conversation_context", "health_profiles", "assessments"):
            check.assertEqual(admin.execute(f"SELECT count(*) FROM medinsight.{table}").fetchone()[0], 0)
    print("PASS eight consent combinations, refresh, fresh login, account isolation, simulated AI gate, emergency and no durable health records")


if __name__ == "__main__":
    from app import app
    db = engine()
    with app.app_context():
        if snapshot(History(db, UUID(sys.argv[1])), UUID(sys.argv[2])) != sys.stdin.read():
            raise AssertionError("Restart state mismatch")
    db.dispose()
